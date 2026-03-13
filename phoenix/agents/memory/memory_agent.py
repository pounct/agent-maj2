"""
Phoenix Agentic System - Memory Agent
====================================

Responsible for:
- GSTMFS (Generic Structured Memory System) integration
- Context storage and retrieval
- Semantic search
- Memory lifecycle management
"""

from typing import Optional, Dict, Any, List
import time
import json
import hashlib
from datetime import datetime, timedelta
from enum import Enum

from ..core.base import BaseAgent
from ..core.types import AgentType, AgentResponse, Task


class MemoryType(str, Enum):
    """Types of memory entries."""
    CONVERSATION = "conversation"
    FACT = "fact"
    PROCEDURE = "procedure"
    CONTEXT = "context"
    RESULT = "result"
    ENTITY = "entity"


class MemoryEntry:
    """
    A single memory entry in GSTMFS.
    
    GSTMFS = Generic Structured Memory System
    Features:
    - Semantic embedding support
    - Temporal decay
    - Relation tracking
    - Access frequency
    """
    
    def __init__(
        self,
        key: str,
        content: str,
        memory_type: MemoryType = MemoryType.CONTEXT,
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ttl_hours: int = 24
    ):
        self.key = key
        self.content = content
        self.memory_type = memory_type
        self.embedding = embedding
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.expires_at = self.created_at + timedelta(hours=ttl_hours)
        self.access_count = 0
        self.last_accessed = self.created_at
        self.relations: List[str] = []
    
    def access(self) -> str:
        """Mark this entry as accessed and return content."""
        self.access_count += 1
        self.last_accessed = datetime.utcnow()
        return self.content
    
    def is_expired(self) -> bool:
        """Check if this entry has expired."""
        return datetime.utcnow() > self.expires_at
    
    def add_relation(self, other_key: str) -> None:
        """Add a relation to another memory entry."""
        if other_key not in self.relations:
            self.relations.append(other_key)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "key": self.key,
            "content": self.content,
            "memory_type": self.memory_type.value,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "access_count": self.access_count,
            "last_accessed": self.last_accessed.isoformat(),
            "relations": self.relations
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryEntry":
        """Create from dictionary."""
        entry = cls(
            key=data["key"],
            content=data["content"],
            memory_type=MemoryType(data["memory_type"]),
            metadata=data.get("metadata", {})
        )
        entry.created_at = datetime.fromisoformat(data["created_at"])
        entry.expires_at = datetime.fromisoformat(data["expires_at"])
        entry.access_count = data.get("access_count", 0)
        entry.last_accessed = datetime.fromisoformat(data["last_accessed"])
        entry.relations = data.get("relations", [])
        return entry


class GSTMFS:
    """
    Generic Structured Memory System.
    
    A dynamic knowledge storage system that supports:
    - Semantic search with embeddings
    - Temporal decay (memories expire)
    - Relations between entries
    - Access-based prioritization
    """
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        embedding_dimension: int = 384,
        similarity_threshold: float = 0.7
    ):
        self.gateway_url = gateway_url
        self.embedding_dimension = embedding_dimension
        self.similarity_threshold = similarity_threshold
        
        # In-memory storage (could be replaced with DB)
        self._memories: Dict[str, MemoryEntry] = {}
        self._embeddings_cache: Dict[str, List[float]] = {}
    
    async def store(
        self,
        key: str,
        content: str,
        memory_type: MemoryType = MemoryType.CONTEXT,
        metadata: Optional[Dict[str, Any]] = None,
        ttl_hours: int = 24,
        generate_embedding: bool = True
    ) -> MemoryEntry:
        """
        Store a memory entry.
        
        Args:
            key: Unique key for the entry
            content: The content to store
            memory_type: Type of memory
            metadata: Additional metadata
            ttl_hours: Time to live in hours
            generate_embedding: Whether to generate embedding
            
        Returns:
            The created MemoryEntry
        """
        # Generate embedding if needed
        embedding = None
        if generate_embedding:
            embedding = await self._generate_embedding(content)
        
        # Create entry
        entry = MemoryEntry(
            key=key,
            content=content,
            memory_type=memory_type,
            embedding=embedding,
            metadata=metadata,
            ttl_hours=ttl_hours
        )
        
        # Store
        self._memories[key] = entry
        if embedding:
            self._embeddings_cache[key] = embedding
        
        return entry
    
    async def retrieve(
        self,
        key: str,
        update_access: bool = True
    ) -> Optional[MemoryEntry]:
        """
        Retrieve a memory entry by key.
        
        Args:
            key: The key to retrieve
            update_access: Whether to update access stats
            
        Returns:
            MemoryEntry or None if not found/expired
        """
        entry = self._memories.get(key)
        
        if entry is None:
            return None
        
        if entry.is_expired():
            await self.delete(key)
            return None
        
        if update_access:
            entry.access()
        
        return entry
    
    async def search(
        self,
        query: str,
        memory_type: Optional[MemoryType] = None,
        limit: int = 10,
        min_similarity: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Semantic search for memories.
        
        Args:
            query: Search query
            memory_type: Filter by type (optional)
            limit: Maximum results
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of matching entries with similarity scores
        """
        min_similarity = min_similarity or self.similarity_threshold
        
        # Generate query embedding
        query_embedding = await self._generate_embedding(query)
        
        # Search
        results = []
        for key, entry in self._memories.items():
            # Skip expired
            if entry.is_expired():
                continue
            
            # Filter by type
            if memory_type and entry.memory_type != memory_type:
                continue
            
            # Calculate similarity
            if entry.embedding:
                similarity = self._cosine_similarity(query_embedding, entry.embedding)
                
                if similarity >= min_similarity:
                    results.append({
                        "key": key,
                        "content": entry.content,
                        "memory_type": entry.memory_type.value,
                        "similarity": similarity,
                        "access_count": entry.access_count,
                        "metadata": entry.metadata
                    })
        
        # Sort by similarity (and boost by access count)
        results.sort(
            key=lambda x: x["similarity"] * (1 + 0.1 * min(x["access_count"], 10)),
            reverse=True
        )
        
        return results[:limit]
    
    async def delete(self, key: str) -> bool:
        """Delete a memory entry."""
        if key in self._memories:
            del self._memories[key]
            self._embeddings_cache.pop(key, None)
            return True
        return False
    
    async def relate(self, key1: str, key2: str) -> bool:
        """Create a relation between two entries."""
        entry1 = self._memories.get(key1)
        entry2 = self._memories.get(key2)
        
        if entry1 and entry2:
            entry1.add_relation(key2)
            entry2.add_relation(key1)
            return True
        return False
    
    async def get_related(self, key: str, depth: int = 1) -> List[MemoryEntry]:
        """Get related memories up to a depth."""
        entry = self._memories.get(key)
        if not entry:
            return []
        
        related = []
        visited = {key}
        current_level = entry.relations
        
        for _ in range(depth):
            next_level = []
            for rel_key in current_level:
                if rel_key not in visited:
                    rel_entry = self._memories.get(rel_key)
                    if rel_entry and not rel_entry.is_expired():
                        related.append(rel_entry)
                        visited.add(rel_key)
                        next_level.extend(rel_entry.relations)
            current_level = next_level
        
        return related
    
    async def cleanup_expired(self) -> int:
        """Remove all expired entries. Returns count of removed."""
        expired_keys = [
            k for k, v in self._memories.items()
            if v.is_expired()
        ]
        
        for key in expired_keys:
            await self.delete(key)
        
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory system statistics."""
        by_type = {}
        for entry in self._memories.values():
            t = entry.memory_type.value
            by_type[t] = by_type.get(t, 0) + 1
        
        return {
            "total_entries": len(self._memories),
            "by_type": by_type,
            "embeddings_cached": len(self._embeddings_cache)
        }
    
    # =========================================================================
    # Private Methods
    # =========================================================================
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using the Gateway."""
        import aiohttp
        import numpy as np
        
        # Use local embedding (sentence-transformers) or Gateway
        # For now, we'll use a simple hash-based embedding
        # In production, this would call an embedding model
        
        try:
            # Try to call the gateway's embedding endpoint
            async with aiohttp.ClientSession() as session:
                # Use semantic cache's embedder if available
                # For now, generate a simple deterministic embedding
                return self._simple_embedding(text)
        except:
            return self._simple_embedding(text)
    
    def _simple_embedding(self, text: str) -> List[float]:
        """Generate a simple hash-based embedding for testing."""
        import struct
        
        # Create deterministic embedding from text hash
        text_hash = hashlib.sha256(text.encode()).digest()
        
        # Generate embedding values
        embedding = []
        for i in range(0, min(len(text_hash) * 4, self.embedding_dimension)):
            byte_idx = i % len(text_hash)
            # Normalize to [-1, 1]
            val = (text_hash[byte_idx] / 128.0) - 1.0
            embedding.append(val)
        
        # Pad or truncate to dimension
        while len(embedding) < self.embedding_dimension:
            embedding.append(0.0)
        
        return embedding[:self.embedding_dimension]
    
    def _cosine_similarity(
        self,
        vec1: List[float],
        vec2: List[float]
    ) -> float:
        """Calculate cosine similarity between two vectors."""
        import math
        
        if len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)


class MemoryAgent(BaseAgent):
    """
    Agent responsible for memory operations.
    
    Capabilities:
    - Store memories
    - Retrieve memories
    - Search memories semantically
    - Manage relations
    - Lifecycle management
    """
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        default_model: str = "llama3.2:latest",
        gstmfs: Optional[GSTMFS] = None
    ):
        super().__init__(
            agent_type=AgentType.MEMORY,
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        
        # Use provided GSTMFS or create new one
        self.gstmfs = gstmfs or GSTMFS(gateway_url=gateway_url)
    
    async def execute(self, task: Task, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        Execute a memory task.
        
        Input data should contain:
        - operation: "store", "retrieve", "search", "delete", "relate"
        - Various params depending on operation
        """
        context = context or {}
        
        operation = task.input_data.get("operation", "store")
        
        start_time = time.time()
        
        try:
            if operation == "store":
                return await self._handle_store(task, start_time)
            elif operation == "retrieve":
                return await self._handle_retrieve(task, start_time)
            elif operation == "search":
                return await self._handle_search(task, start_time)
            elif operation == "delete":
                return await self._handle_delete(task, start_time)
            elif operation == "relate":
                return await self._handle_relate(task, start_time)
            else:
                return self._create_response(
                    task=task,
                    success=False,
                    error=f"Unknown operation: {operation}"
                )
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return self._create_response(
                task=task,
                success=False,
                error=f"Memory operation failed: {str(e)}",
                latency_ms=latency
            )
    
    async def _handle_store(self, task: Task, start_time: float) -> AgentResponse:
        """Handle store operation."""
        key = task.input_data.get("key")
        content = task.input_data.get("content")
        memory_type = MemoryType(task.input_data.get("memory_type", "context"))
        metadata = task.input_data.get("metadata", {})
        ttl_hours = task.input_data.get("ttl_hours", 24)
        
        if not content:
            return self._create_response(
                task=task,
                success=False,
                error="Content required for store operation"
            )
        
        # Generate key if not provided
        if not key:
            key = f"mem_{hashlib.md5(content.encode()).hexdigest()[:8]}"
        
        entry = await self.gstmfs.store(
            key=key,
            content=content,
            memory_type=memory_type,
            metadata=metadata,
            ttl_hours=ttl_hours
        )
        
        latency = (time.time() - start_time) * 1000
        
        return self._create_response(
            task=task,
            success=True,
            content=f"Stored memory: {key}",
            data={
                "key": key,
                "memory_type": memory_type.value,
                "stored_at": entry.created_at.isoformat()
            },
            memory_keys=[key],
            latency_ms=latency
        )
    
    async def _handle_retrieve(self, task: Task, start_time: float) -> AgentResponse:
        """Handle retrieve operation."""
        key = task.input_data.get("key")
        
        if not key:
            return self._create_response(
                task=task,
                success=False,
                error="Key required for retrieve operation"
            )
        
        entry = await self.gstmfs.retrieve(key)
        latency = (time.time() - start_time) * 1000
        
        if entry is None:
            return self._create_response(
                task=task,
                success=False,
                error=f"Memory not found: {key}",
                latency_ms=latency
            )
        
        return self._create_response(
            task=task,
            success=True,
            content=entry.content,
            data=entry.to_dict(),
            memory_keys=[key],
            latency_ms=latency
        )
    
    async def _handle_search(self, task: Task, start_time: float) -> AgentResponse:
        """Handle search operation."""
        query = task.input_data.get("query")
        memory_type = task.input_data.get("memory_type")
        limit = task.input_data.get("limit", 10)
        min_similarity = task.input_data.get("min_similarity", 0.7)
        
        if not query:
            return self._create_response(
                task=task,
                success=False,
                error="Query required for search operation"
            )
        
        m_type = MemoryType(memory_type) if memory_type else None
        
        results = await self.gstmfs.search(
            query=query,
            memory_type=m_type,
            limit=limit,
            min_similarity=min_similarity
        )
        
        latency = (time.time() - start_time) * 1000
        
        return self._create_response(
            task=task,
            success=True,
            content=f"Found {len(results)} matching memories",
            data={
                "query": query,
                "results": results,
                "count": len(results)
            },
            memory_keys=[r["key"] for r in results],
            latency_ms=latency
        )
    
    async def _handle_delete(self, task: Task, start_time: float) -> AgentResponse:
        """Handle delete operation."""
        key = task.input_data.get("key")
        
        if not key:
            return self._create_response(
                task=task,
                success=False,
                error="Key required for delete operation"
            )
        
        deleted = await self.gstmfs.delete(key)
        latency = (time.time() - start_time) * 1000
        
        return self._create_response(
            task=task,
            success=deleted,
            content=f"Deleted memory: {key}" if deleted else f"Memory not found: {key}",
            data={"key": key, "deleted": deleted},
            latency_ms=latency
        )
    
    async def _handle_relate(self, task: Task, start_time: float) -> AgentResponse:
        """Handle relate operation."""
        key1 = task.input_data.get("key1")
        key2 = task.input_data.get("key2")
        
        if not key1 or not key2:
            return self._create_response(
                task=task,
                success=False,
                error="Both key1 and key2 required for relate operation"
            )
        
        related = await self.gstmfs.relate(key1, key2)
        latency = (time.time() - start_time) * 1000
        
        return self._create_response(
            task=task,
            success=related,
            content=f"Created relation: {key1} <-> {key2}" if related else "Failed to create relation",
            data={"key1": key1, "key2": key2, "related": related},
            memory_keys=[key1, key2],
            latency_ms=latency
        )
    
    # =========================================================================
    # Convenience Methods
    # =========================================================================
    
    async def remember(
        self,
        content: str,
        key: Optional[str] = None,
        memory_type: str = "context",
        **kwargs
    ) -> AgentResponse:
        """Store something in memory."""
        task = Task(
            description=f"Store in memory: {content[:50]}",
            agent_type=AgentType.MEMORY,
            input_data={
                "operation": "store",
                "key": key,
                "content": content,
                "memory_type": memory_type,
                **kwargs
            }
        )
        return await self.execute(task)
    
    async def recall(
        self,
        key: str
    ) -> AgentResponse:
        """Retrieve from memory by key."""
        task = Task(
            description=f"Recall: {key}",
            agent_type=AgentType.MEMORY,
            input_data={
                "operation": "retrieve",
                "key": key
            }
        )
        return await self.execute(task)
    
    async def search_memory(
        self,
        query: str,
        limit: int = 5
    ) -> AgentResponse:
        """Search memory semantically."""
        task = Task(
            description=f"Search: {query}",
            agent_type=AgentType.MEMORY,
            input_data={
                "operation": "search",
                "query": query,
                "limit": limit
            }
        )
        return await self.execute(task)
