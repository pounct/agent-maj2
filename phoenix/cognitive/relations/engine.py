"""
Phoenix Cognitive Layer - Relation Engine
========================================

The Relation Engine manages the COGNITIVE GRAPH.

This is NOT just a relationship database.
This is a DYNAMIC COGNITIVE GRAPH with:
- Typed relations
- Weights and confidence
- Temporal evolution
- Semantic meaning

Key Concepts:
- Relation: A typed connection between GenericObjects
- RelationType: Defines the semantics of a relation
- CognitiveGraph: The full graph structure with reasoning

Example Relation Types:
- "depends_on": Task dependency
- "causes": Causal relationship
- "relates_to": General association
- "evolved_from": Evolution lineage
- "contradicts": Conflict relationship
- "supports": Evidence relationship
"""

from enum import Enum
from typing import Optional, Dict, Any, List, Set, Tuple
from pydantic import BaseModel, Field as PydanticField
from datetime import datetime
import uuid
from collections import defaultdict


# =============================================================================
# RELATION TYPES
# =============================================================================

class RelationKind(str, Enum):
    """Kinds of relations in the cognitive graph."""
    
    # Structural relations
    PARENT_OF = "parent_of"
    CHILD_OF = "child_of"
    PART_OF = "part_of"
    CONTAINS = "contains"
    
    # Dependency relations
    DEPENDS_ON = "depends_on"
    REQUIRES = "requires"
    BLOCKS = "blocks"
    
    # Causal relations
    CAUSES = "causes"
    ENABLES = "enables"
    PREVENTS = "prevents"
    
    # Semantic relations
    RELATES_TO = "relates_to"
    SIMILAR_TO = "similar_to"
    OPPOSITE_OF = "opposite_of"
    INSTANCE_OF = "instance_of"
    
    # Evolution relations
    EVOLVED_FROM = "evolved_from"
    DERIVED_FROM = "derived_from"
    SUPERSEDES = "supersedes"
    
    # Cognitive relations
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    EXPLAINS = "explains"
    EXAMPLE_OF = "example_of"
    
    # Custom relations
    CUSTOM = "custom"


class RelationType(BaseModel):
    """
    Definition of a relation type.
    
    A RelationType defines:
    - The semantic meaning of the relation
    - Allowed source/target types
    - Cardinality constraints
    - Inference rules
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"reltype_{uuid.uuid4().hex[:8]}")
    name: str = PydanticField(..., description="Relation type name")
    kind: RelationKind = PydanticField(default=RelationKind.CUSTOM, description="Kind of relation")
    
    # Constraints
    source_types: Optional[List[str]] = PydanticField(
        default=None, 
        description="Allowed source object types (None = any)"
    )
    target_types: Optional[List[str]] = PydanticField(
        default=None, 
        description="Allowed target object types (None = any)"
    )
    cardinality: str = PydanticField(
        default="many-to-many",
        description="one-to-one, one-to-many, many-to-one, many-to-many"
    )
    
    # Semantic
    inverse: Optional[str] = PydanticField(
        default=None, 
        description="Name of inverse relation type"
    )
    transitive: bool = PydanticField(
        default=False, 
        description="Is this relation transitive (A→B and B→C implies A→C)"
    )
    symmetric: bool = PydanticField(
        default=False, 
        description="Is this relation symmetric (A→B implies B→A)"
    )
    
    # Cognitive
    semantic_weight: float = PydanticField(
        default=1.0, 
        description="Weight for reasoning importance"
    )
    inference_rules: Optional[List[str]] = PydanticField(
        default=None, 
        description="Rules for inferring new relations"
    )
    
    # Metadata
    description: Optional[str] = PydanticField(default=None)
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "depends_on",
                "kind": "depends_on",
                "cardinality": "many-to-many",
                "inverse": "depended_by",
                "transitive": True,
                "semantic_weight": 0.8
            }
        }


# =============================================================================
# RELATION
# =============================================================================

class Relation(BaseModel):
    """
    A typed relation between two GenericObjects.
    
    A Relation is NOT just a link.
    It has:
    - Type (semantic meaning)
    - Weight (strength/confidence)
    - Temporal aspects (when created, last used)
    - Context (metadata about why this relation exists)
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"rel_{uuid.uuid4().hex[:8]}")
    
    # Endpoints
    source_id: str = PydanticField(..., description="Source object ID")
    target_id: str = PydanticField(..., description="Target object ID")
    
    # Type
    relation_type: str = PydanticField(..., description="Relation type name")
    
    # Strength
    weight: float = PydanticField(default=1.0, ge=0.0, le=1.0, description="Relation strength")
    confidence: float = PydanticField(default=1.0, ge=0.0, le=1.0, description="Confidence in this relation")
    
    # Temporal
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    last_accessed: datetime = PydanticField(default_factory=datetime.utcnow)
    access_count: int = PydanticField(default=0)
    
    # Context
    context: Dict[str, Any] = PydanticField(
        default_factory=dict,
        description="Context about why this relation exists"
    )
    source_description: Optional[str] = PydanticField(
        default=None,
        description="Human-readable description of the relation"
    )
    
    # Evidence
    evidence: List[str] = PydanticField(
        default_factory=list,
        description="IDs of objects that provide evidence for this relation"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "rel_abc123",
                "source_id": "obj_task_1",
                "target_id": "obj_task_2",
                "relation_type": "depends_on",
                "weight": 0.9,
                "confidence": 0.85,
                "context": {"reason": "Task 1 output is input for Task 2"}
            }
        }
    
    def access(self) -> None:
        """Mark this relation as accessed."""
        self.last_accessed = datetime.utcnow()
        self.access_count += 1
    
    def get_effective_weight(self) -> float:
        """Get effective weight considering confidence and decay."""
        # Simple decay based on age (could be more sophisticated)
        age_hours = (datetime.utcnow() - self.last_accessed).total_seconds() / 3600
        decay_factor = max(0.5, 1.0 - (age_hours / 720))  # Decay over 30 days
        
        return self.weight * self.confidence * decay_factor


# =============================================================================
# COGNITIVE GRAPH
# =============================================================================

class CognitiveGraph:
    """
    The Cognitive Graph - the full graph structure.
    
    This is NOT just a graph database.
    This is a COGNITIVE STRUCTURE with:
    - Typed relations with semantic meaning
    - Weighted edges for reasoning
    - Inference capabilities
    - Path finding with semantic awareness
    """
    
    def __init__(self):
        """Initialize the Cognitive Graph."""
        # Relations indexed by ID
        self._relations: Dict[str, Relation] = {}
        
        # Relation types
        self._relation_types: Dict[str, RelationType] = {}
        
        # Indexes for fast lookup
        self._outgoing: Dict[str, Set[str]] = defaultdict(set)  # source_id -> relation_ids
        self._incoming: Dict[str, Set[str]] = defaultdict(set)  # target_id -> relation_ids
        self._by_type: Dict[str, Set[str]] = defaultdict(set)   # relation_type -> relation_ids
    
    # =========================================================================
    # RELATION TYPE MANAGEMENT
    # =========================================================================
    
    def register_relation_type(self, rel_type: RelationType) -> str:
        """Register a relation type."""
        self._relation_types[rel_type.id] = rel_type
        self._relation_types[rel_type.name] = rel_type  # Also by name
        return rel_type.id
    
    def get_relation_type(self, name_or_id: str) -> Optional[RelationType]:
        """Get a relation type by name or ID."""
        return self._relation_types.get(name_or_id)
    
    # =========================================================================
    # RELATION MANAGEMENT
    # =========================================================================
    
    def create_relation(
        self,
        source_id: str,
        target_id: str,
        relation_type: str,
        weight: float = 1.0,
        confidence: float = 1.0,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Relation]:
        """Create a new relation."""
        # Validate relation type
        rel_type = self.get_relation_type(relation_type)
        
        # Create relation
        relation = Relation(
            source_id=source_id,
            target_id=target_id,
            relation_type=relation_type,
            weight=weight,
            confidence=confidence,
            context=context or {}
        )
        
        # Store
        self._relations[relation.id] = relation
        self._outgoing[source_id].add(relation.id)
        self._incoming[target_id].add(relation.id)
        self._by_type[relation_type].add(relation.id)
        
        # Create inverse if defined
        if rel_type and rel_type.inverse:
            inverse = Relation(
                source_id=target_id,
                target_id=source_id,
                relation_type=rel_type.inverse,
                weight=weight,
                confidence=confidence,
                context={**context, "inverse_of": relation.id} if context else {"inverse_of": relation.id}
            )
            self._relations[inverse.id] = inverse
            self._outgoing[target_id].add(inverse.id)
            self._incoming[source_id].add(inverse.id)
            self._by_type[rel_type.inverse].add(inverse.id)
        
        return relation
    
    def get_relation(self, relation_id: str) -> Optional[Relation]:
        """Get a relation by ID."""
        rel = self._relations.get(relation_id)
        if rel:
            rel.access()
        return rel
    
    def delete_relation(self, relation_id: str) -> bool:
        """Delete a relation."""
        rel = self._relations.pop(relation_id, None)
        if not rel:
            return False
        
        # Update indexes
        self._outgoing[rel.source_id].discard(relation_id)
        self._incoming[rel.target_id].discard(relation_id)
        self._by_type[rel.relation_type].discard(relation_id)
        
        return True
    
    # =========================================================================
    # QUERY OPERATIONS
    # =========================================================================
    
    def get_outgoing(
        self,
        object_id: str,
        relation_type: Optional[str] = None
    ) -> List[Relation]:
        """Get all outgoing relations from an object."""
        rel_ids = self._outgoing.get(object_id, set())
        relations = [self._relations[rid] for rid in rel_ids if rid in self._relations]
        
        if relation_type:
            relations = [r for r in relations if r.relation_type == relation_type]
        
        for r in relations:
            r.access()
        
        return relations
    
    def get_incoming(
        self,
        object_id: str,
        relation_type: Optional[str] = None
    ) -> List[Relation]:
        """Get all incoming relations to an object."""
        rel_ids = self._incoming.get(object_id, set())
        relations = [self._relations[rid] for rid in rel_ids if rid in self._relations]
        
        if relation_type:
            relations = [r for r in relations if r.relation_type == relation_type]
        
        for r in relations:
            r.access()
        
        return relations
    
    def get_neighbors(
        self,
        object_id: str,
        relation_type: Optional[str] = None,
        direction: str = "both"
    ) -> List[Tuple[Relation, str]]:
        """
        Get neighbors of an object.
        
        Returns:
            List of (relation, neighbor_id) tuples
        """
        neighbors = []
        
        if direction in ("out", "both"):
            for rel in self.get_outgoing(object_id, relation_type):
                neighbors.append((rel, rel.target_id))
        
        if direction in ("in", "both"):
            for rel in self.get_incoming(object_id, relation_type):
                neighbors.append((rel, rel.source_id))
        
        return neighbors
    
    def find_path(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 5,
        relation_types: Optional[List[str]] = None
    ) -> Optional[List[Tuple[Relation, str]]]:
        """
        Find a path between two objects.
        
        Uses BFS with relation type filtering.
        
        Returns:
            List of (relation, object_id) tuples representing the path, or None
        """
        from collections import deque
        
        visited = {source_id}
        queue = deque([(source_id, [])])
        
        while queue:
            current_id, path = queue.popleft()
            
            if current_id == target_id:
                return path
            
            if len(path) >= max_depth:
                continue
            
            for rel, neighbor_id in self.get_neighbors(current_id):
                # Filter by relation type
                if relation_types and rel.relation_type not in relation_types:
                    continue
                
                if neighbor_id not in visited:
                    visited.add(neighbor_id)
                    new_path = path + [(rel, neighbor_id)]
                    queue.append((neighbor_id, new_path))
        
        return None
    
    def find_all_paths(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 4,
        limit: int = 10
    ) -> List[List[Tuple[Relation, str]]]:
        """
        Find all paths between two objects.
        
        Returns:
            List of paths (each path is a list of (relation, object_id) tuples)
        """
        paths = []
        
        def dfs(current_id: str, path: List, visited: Set):
            if len(paths) >= limit:
                return
            
            if current_id == target_id:
                paths.append(path.copy())
                return
            
            if len(path) >= max_depth:
                return
            
            for rel, neighbor_id in self.get_neighbors(current_id):
                if neighbor_id not in visited:
                    visited.add(neighbor_id)
                    path.append((rel, neighbor_id))
                    dfs(neighbor_id, path, visited)
                    path.pop()
                    visited.remove(neighbor_id)
        
        dfs(source_id, [], {source_id})
        return paths
    
    # =========================================================================
    # COGNITIVE OPERATIONS
    # =========================================================================
    
    def infer_relations(
        self,
        object_id: str,
        transitive_types: Optional[List[str]] = None
    ) -> List[Relation]:
        """
        Infer new relations based on transitive relations.
        
        For transitive relation types (A→B and B→C implies A→C).
        """
        inferred = []
        transitive_types = transitive_types or []
        
        for rel_type_name in transitive_types:
            rel_type = self.get_relation_type(rel_type_name)
            if not rel_type or not rel_type.transitive:
                continue
            
            # Get outgoing relations of this type
            outgoing = self.get_outgoing(object_id, rel_type_name)
            
            for rel1 in outgoing:
                # Get relations from the target
                next_outgoing = self.get_outgoing(rel1.target_id, rel_type_name)
                
                for rel2 in next_outgoing:
                    # Infer A → C from A → B and B → C
                    if rel2.target_id != object_id:  # Avoid self-loops
                        # Check if relation already exists
                        existing = [
                            r for r in self.get_outgoing(object_id, rel_type_name)
                            if r.target_id == rel2.target_id
                        ]
                        
                        if not existing:
                            # Create inferred relation with reduced confidence
                            inferred_rel = Relation(
                                source_id=object_id,
                                target_id=rel2.target_id,
                                relation_type=rel_type_name,
                                weight=min(rel1.weight, rel2.weight),
                                confidence=min(rel1.confidence, rel2.confidence) * 0.9,
                                context={"inferred": True, "path": [rel1.id, rel2.id]}
                            )
                            inferred.append(inferred_rel)
        
        return inferred
    
    def get_cognitive_subgraph(
        self,
        center_id: str,
        depth: int = 2,
        max_nodes: int = 50
    ) -> Dict[str, Any]:
        """
        Extract a cognitive subgraph centered on an object.
        
        This is used for REASONING - providing context about
        the neighborhood of an object.
        """
        nodes = {}
        edges = []
        visited = set()
        
        def collect(node_id: str, current_depth: int):
            if current_depth > depth or len(nodes) >= max_nodes:
                return
            
            if node_id in visited:
                return
            
            visited.add(node_id)
            nodes[node_id] = {
                "id": node_id,
                "depth": current_depth
            }
            
            for rel, neighbor_id in self.get_neighbors(node_id):
                edges.append({
                    "id": rel.id,
                    "source": rel.source_id,
                    "target": rel.target_id,
                    "type": rel.relation_type,
                    "weight": rel.get_effective_weight()
                })
                
                if neighbor_id not in visited:
                    collect(neighbor_id, current_depth + 1)
        
        collect(center_id, 0)
        
        return {
            "center": center_id,
            "depth": depth,
            "nodes": list(nodes.values()),
            "edges": edges,
            "stats": {
                "total_nodes": len(nodes),
                "total_edges": len(edges)
            }
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get graph statistics."""
        return {
            "total_relations": len(self._relations),
            "total_relation_types": len(set(self._relation_types.values())),
            "nodes_with_outgoing": len(self._outgoing),
            "nodes_with_incoming": len(self._incoming),
            "relation_type_counts": {
                k: len(v) for k, v in self._by_type.items()
            }
        }


# =============================================================================
# RELATION ENGINE
# =============================================================================

class RelationEngine:
    """
    High-level interface for relation operations.
    
    Combines the Cognitive Graph with reasoning capabilities.
    """
    
    def __init__(self, graph: Optional[CognitiveGraph] = None):
        """Initialize with optional existing graph."""
        self.graph = graph or CognitiveGraph()
        
        # Register built-in relation types
        self._register_builtin_types()
    
    def _register_builtin_types(self) -> None:
        """Register built-in relation types."""
        builtin = [
            RelationType(
                name="depends_on",
                kind=RelationKind.DEPENDS_ON,
                inverse="depended_by",
                transitive=True,
                semantic_weight=0.9
            ),
            RelationType(
                name="causes",
                kind=RelationKind.CAUSES,
                inverse="caused_by",
                transitive=True,
                semantic_weight=0.95
            ),
            RelationType(
                name="relates_to",
                kind=RelationKind.RELATES_TO,
                symmetric=True,
                semantic_weight=0.5
            ),
            RelationType(
                name="supports",
                kind=RelationKind.SUPPORTS,
                inverse="supported_by",
                semantic_weight=0.7
            ),
            RelationType(
                name="contradicts",
                kind=RelationKind.CONTRADICTS,
                symmetric=True,
                semantic_weight=0.8
            ),
            RelationType(
                name="evolved_from",
                kind=RelationKind.EVOLVED_FROM,
                inverse="evolved_to",
                transitive=True,
                semantic_weight=0.6
            ),
        ]
        
        for rt in builtin:
            self.graph.register_relation_type(rt)
    
    def relate(
        self,
        source_id: str,
        target_id: str,
        relation_type: str,
        **kwargs
    ) -> Optional[Relation]:
        """Create a relation between two objects."""
        return self.graph.create_relation(
            source_id=source_id,
            target_id=target_id,
            relation_type=relation_type,
            **kwargs
        )
    
    def find_related(
        self,
        object_id: str,
        relation_type: Optional[str] = None,
        direction: str = "both",
        min_weight: float = 0.0
    ) -> List[Tuple[Relation, str]]:
        """Find related objects."""
        neighbors = self.graph.get_neighbors(object_id, relation_type, direction)
        
        return [
            (rel, obj_id) for rel, obj_id in neighbors
            if rel.get_effective_weight() >= min_weight
        ]
    
    def find_chain(
        self,
        start_id: str,
        relation_type: str,
        max_length: int = 10
    ) -> List[str]:
        """Follow a chain of relations."""
        chain = [start_id]
        current = start_id
        visited = {start_id}
        
        while len(chain) < max_length:
            outgoing = self.graph.get_outgoing(current, relation_type)
            
            if not outgoing:
                break
            
            # Take the strongest relation
            best = max(outgoing, key=lambda r: r.get_effective_weight())
            
            if best.target_id in visited:
                break
            
            visited.add(best.target_id)
            chain.append(best.target_id)
            current = best.target_id
        
        return chain
    
    def find_conflicts(
        self,
        object_id: str
    ) -> List[Tuple[Relation, Relation]]:
        """
        Find conflicting relations.
        
        Returns pairs of relations that contradict each other.
        """
        conflicts = []
        
        supports = self.graph.get_outgoing(object_id, "supports")
        contradicts = self.graph.get_outgoing(object_id, "contradicts")
        
        for s_rel in supports:
            for c_rel in contradicts:
                # If A supports B and A contradicts C, and B and C are related
                b_neighbors = set(n[1] for n in self.graph.get_neighbors(s_rel.target_id))
                if c_rel.target_id in b_neighbors:
                    conflicts.append((s_rel, c_rel))
        
        return conflicts
    
    def get_reasoning_context(
        self,
        object_ids: List[str],
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        Get reasoning context for a set of objects.
        
        This provides the graph context needed for LLM reasoning.
        """
        context = {
            "objects": {},
            "relations": [],
            "paths": {},
            "inferred": []
        }
        
        # Get subgraph for each object
        for obj_id in object_ids:
            subgraph = self.graph.get_cognitive_subgraph(obj_id, depth=depth)
            context["objects"][obj_id] = subgraph
        
        # Find paths between objects
        for i, src in enumerate(object_ids):
            for tgt in object_ids[i+1:]:
                path = self.graph.find_path(src, tgt, max_depth=depth)
                if path:
                    context["paths"][f"{src}->{tgt}"] = [
                        {"relation": r.relation_type, "target": t}
                        for r, t in path
                    ]
        
        # Get inferred relations
        for obj_id in object_ids:
            inferred = self.graph.infer_relations(obj_id, ["depends_on", "causes"])
            context["inferred"].extend([
                {
                    "source": r.source_id,
                    "target": r.target_id,
                    "type": r.relation_type,
                    "confidence": r.confidence
                }
                for r in inferred
            ])
        
        return context
