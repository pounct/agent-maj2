"""
Phoenix Cognitive Layer - Generic Object System
==============================================

The Generic Object System is the DATA BRAIN of Phoenix.

This is NOT just a memory system.
This is a DYNAMIC STRUCTURED DATA SYSTEM.

Core Concepts:
- GenericType: Defines the structure/logic of objects
- GenericObject: Dynamic instances with fields
- Field: Dynamic attributes with types and constraints
- Evolution: Objects can change state over time

Key Difference from Traditional Memory:
- Memory = documents stored and retrieved
- Generic System = entities with structure, relations, states, evolution

Example:
    # Define a type
    concept_type = GenericType(
        name="Concept",
        fields=[
            Field(name="title", type=FieldType.STRING, required=True),
            Field(name="understanding_level", type=FieldType.ENUM, 
                  options=["unknown", "learning", "understood", "mastered"]),
            Field(name="related_concepts", type=FieldType.RELATION, 
                  relation_type="concept")
        ]
    )
    
    # Create an instance
    python_concept = GenericObject(
        type=concept_type,
        fields={
            "title": "Python Decorators",
            "understanding_level": "learning"
        }
    )
"""

from enum import Enum
from typing import Optional, Dict, Any, List, Set, Callable, TypeVar, Generic
from pydantic import BaseModel, Field as PydanticField
from datetime import datetime
import uuid
import json


# =============================================================================
# FIELD TYPES
# =============================================================================

class FieldType(str, Enum):
    """Types of fields in Generic Objects."""
    
    # Primitive types
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    
    # Complex types
    JSON = "json"              # Arbitrary JSON data
    ENUM = "enum"              # One of predefined options
    LIST = "list"              # List of values
    REFERENCE = "reference"    # Reference to another GenericObject
    
    # Cognitive types
    RELATION = "relation"      # Relation to other objects
    EMBEDDING = "embedding"    # Vector embedding
    STATE = "state"            # State machine value
    
    # Temporal types
    TIMESTAMP = "timestamp"
    DURATION = "duration"
    
    # Special types
    COMPUTED = "computed"      # Computed from other fields
    VALIDATOR = "validator"    # Validation rule


# =============================================================================
# FIELD DEFINITION
# =============================================================================

class Field(BaseModel):
    """
    Field definition for Generic Types.
    
    A Field defines:
    - Name and type
    - Constraints (required, default, options)
    - Validation rules
    - Computation rules (for computed fields)
    """
    
    name: str = PydanticField(..., description="Field name")
    type: FieldType = PydanticField(..., description="Field type")
    
    # Constraints
    required: bool = PydanticField(default=False, description="Is field required")
    default: Optional[Any] = PydanticField(default=None, description="Default value")
    options: Optional[List[str]] = PydanticField(default=None, description="Options for ENUM type")
    
    # Validation
    min_value: Optional[float] = PydanticField(default=None, description="Minimum value for numeric")
    max_value: Optional[float] = PydanticField(default=None, description="Maximum value for numeric")
    min_length: Optional[int] = PydanticField(default=None, description="Min length for string/list")
    max_length: Optional[int] = PydanticField(default=None, description="Max length for string/list")
    pattern: Optional[str] = PydanticField(default=None, description="Regex pattern for string")
    
    # Relations
    relation_type: Optional[str] = PydanticField(default=None, description="Type of related objects")
    relation_cardinality: Optional[str] = PydanticField(default="many", description="one or many")
    
    # Computed fields
    computation: Optional[str] = PydanticField(default=None, description="Computation expression")
    depends_on: Optional[List[str]] = PydanticField(default=None, description="Fields this depends on")
    
    # Metadata
    description: Optional[str] = PydanticField(default=None, description="Field description")
    semantic_meaning: Optional[str] = PydanticField(default=None, description="Semantic meaning for reasoning")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "understanding_level",
                "type": "enum",
                "options": ["unknown", "learning", "understood", "mastered"],
                "default": "unknown",
                "semantic_meaning": "Current level of understanding for this concept"
            }
        }
    
    def validate_value(self, value: Any) -> tuple[bool, Optional[str]]:
        """
        Validate a value against this field definition.
        
        Returns:
            (is_valid, error_message)
        """
        # Check required
        if self.required and value is None:
            return False, f"Field '{self.name}' is required"
        
        if value is None:
            return True, None
        
        # Type-specific validation
        if self.type == FieldType.STRING:
            if not isinstance(value, str):
                return False, f"Field '{self.name}' must be a string"
            if self.min_length and len(value) < self.min_length:
                return False, f"Field '{self.name}' must be at least {self.min_length} characters"
            if self.max_length and len(value) > self.max_length:
                return False, f"Field '{self.name}' must be at most {self.max_length} characters"
            if self.pattern:
                import re
                if not re.match(self.pattern, value):
                    return False, f"Field '{self.name}' does not match pattern {self.pattern}"
        
        elif self.type == FieldType.INTEGER:
            if not isinstance(value, int):
                return False, f"Field '{self.name}' must be an integer"
            if self.min_value is not None and value < self.min_value:
                return False, f"Field '{self.name}' must be at least {self.min_value}"
            if self.max_value is not None and value > self.max_value:
                return False, f"Field '{self.name}' must be at most {self.max_value}"
        
        elif self.type == FieldType.FLOAT:
            if not isinstance(value, (int, float)):
                return False, f"Field '{self.name}' must be a number"
            if self.min_value is not None and value < self.min_value:
                return False, f"Field '{self.name}' must be at least {self.min_value}"
            if self.max_value is not None and value > self.max_value:
                return False, f"Field '{self.name}' must be at most {self.max_value}"
        
        elif self.type == FieldType.BOOLEAN:
            if not isinstance(value, bool):
                return False, f"Field '{self.name}' must be a boolean"
        
        elif self.type == FieldType.ENUM:
            if value not in (self.options or []):
                return False, f"Field '{self.name}' must be one of {self.options}"
        
        elif self.type == FieldType.LIST:
            if not isinstance(value, list):
                return False, f"Field '{self.name}' must be a list"
            if self.min_length and len(value) < self.min_length:
                return False, f"Field '{self.name}' must have at least {self.min_length} items"
            if self.max_length and len(value) > self.max_length:
                return False, f"Field '{self.name}' must have at most {self.max_length} items"
        
        elif self.type == FieldType.JSON:
            if not isinstance(value, (dict, list)):
                return False, f"Field '{self.name}' must be JSON (dict or list)"
        
        return True, None


# =============================================================================
# GENERIC TYPE
# =============================================================================

class GenericType(BaseModel):
    """
    Generic Type Definition.
    
    A GenericType defines the STRUCTURE and LOGIC of GenericObjects.
    It's like a class definition, but dynamic and cognitive.
    
    Key Features:
    - Dynamic fields
    - Inheritance from parent types
    - State machine definition
    - Semantic meaning
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"type_{uuid.uuid4().hex[:8]}")
    name: str = PydanticField(..., description="Type name")
    parent_type: Optional[str] = PydanticField(default=None, description="Parent type for inheritance")
    
    # Fields
    fields: List[Field] = PydanticField(default_factory=list, description="Field definitions")
    
    # State Machine (optional)
    states: Optional[List[str]] = PydanticField(default=None, description="Possible states")
    initial_state: Optional[str] = PydanticField(default=None, description="Initial state")
    state_transitions: Optional[Dict[str, List[str]]] = PydanticField(
        default=None, 
        description="Allowed state transitions"
    )
    
    # Semantic
    semantic_meaning: Optional[str] = PydanticField(default=None, description="What this type represents")
    cognitive_role: Optional[str] = PydanticField(
        default=None, 
        description="Role in cognitive processing (entity, concept, process, relation)"
    )
    
    # Metadata
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    version: int = PydanticField(default=1, description="Type version for evolution")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Concept",
                "fields": [
                    {"name": "title", "type": "string", "required": True},
                    {"name": "understanding_level", "type": "enum", 
                     "options": ["unknown", "learning", "understood", "mastered"],
                     "default": "unknown"}
                ],
                "states": ["unknown", "learning", "understood", "mastered"],
                "initial_state": "unknown",
                "semantic_meaning": "A concept that can be learned and understood",
                "cognitive_role": "concept"
            }
        }
    
    def get_field(self, name: str) -> Optional[Field]:
        """Get a field by name."""
        for field in self.fields:
            if field.name == name:
                return field
        return None
    
    def get_required_fields(self) -> List[Field]:
        """Get all required fields."""
        return [f for f in self.fields if f.required]
    
    def validate_data(self, data: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        Validate data against this type definition.
        
        Returns:
            (is_valid, list of errors)
        """
        errors = []
        
        # Check required fields
        for field in self.get_required_fields():
            if field.name not in data or data[field.name] is None:
                errors.append(f"Required field '{field.name}' is missing")
        
        # Validate each field
        for field in self.fields:
            if field.name in data:
                is_valid, error = field.validate_value(data[field.name])
                if not is_valid:
                    errors.append(error)
        
        return len(errors) == 0, errors
    
    def can_transition(self, from_state: str, to_state: str) -> bool:
        """Check if state transition is allowed."""
        if not self.states or not self.state_transitions:
            return True  # No state machine defined
        
        allowed = self.state_transitions.get(from_state, [])
        return to_state in allowed


# =============================================================================
# GENERIC OBJECT
# =============================================================================

class GenericObject(BaseModel):
    """
    Generic Object - The core data entity.
    
    A GenericObject is a DYNAMIC, STRUCTURED entity that:
    - Has a type (GenericType) defining its structure
    - Has field values that can change
    - Can have relations to other objects
    - Has temporal evolution (state history)
    - Has cognitive metadata (confidence, learning state)
    
    This is NOT just a data record.
    This is a COGNITIVE ENTITY.
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"obj_{uuid.uuid4().hex[:8]}")
    type_id: str = PydanticField(..., description="ID of the GenericType")
    type_name: str = PydanticField(..., description="Name of the GenericType")
    
    # Core Data
    fields: Dict[str, Any] = PydanticField(default_factory=dict, description="Field values")
    
    # State
    current_state: Optional[str] = PydanticField(default=None, description="Current state in state machine")
    
    # Temporal Evolution
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    updated_at: datetime = PydanticField(default_factory=datetime.utcnow)
    state_history: List[Dict[str, Any]] = PydanticField(
        default_factory=list,
        description="History of state changes"
    )
    field_history: Dict[str, List[Dict[str, Any]]] = PydanticField(
        default_factory=dict,
        description="History of field changes"
    )
    
    # Relations
    relations: List[str] = PydanticField(default_factory=list, description="IDs of related objects")
    
    # Cognitive Metadata
    confidence: float = PydanticField(default=1.0, ge=0.0, le=1.0, description="Confidence in this object")
    learning_state: str = PydanticField(
        default="stable",
        description="Learning state: new, learning, stable, obsolete"
    )
    importance: float = PydanticField(default=0.5, ge=0.0, le=1.0, description="Importance score")
    access_count: int = PydanticField(default=0, description="Number of times accessed")
    
    # Semantic
    embedding: Optional[List[float]] = PydanticField(default=None, description="Vector embedding")
    tags: List[str] = PydanticField(default_factory=list, description="Semantic tags")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "obj_abc123",
                "type_id": "type_xyz",
                "type_name": "Concept",
                "fields": {
                    "title": "Python Decorators",
                    "understanding_level": "learning",
                    "examples": ["@property", "@staticmethod"]
                },
                "current_state": "learning",
                "confidence": 0.8,
                "importance": 0.7,
                "tags": ["python", "programming", "intermediate"]
            }
        }
    
    def get_field(self, name: str, default: Any = None) -> Any:
        """Get a field value."""
        self.access_count += 1
        return self.fields.get(name, default)
    
    def set_field(
        self, 
        name: str, 
        value: Any,
        field_def: Optional[Field] = None,
        track_history: bool = True
    ) -> tuple[bool, Optional[str]]:
        """
        Set a field value with optional validation.
        
        Returns:
            (success, error_message)
        """
        # Validate if field definition provided
        if field_def:
            is_valid, error = field_def.validate_value(value)
            if not is_valid:
                return False, error
        
        # Track history
        if track_history and name in self.fields:
            if name not in self.field_history:
                self.field_history[name] = []
            self.field_history[name].append({
                "old_value": self.fields[name],
                "new_value": value,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Set value
        self.fields[name] = value
        self.updated_at = datetime.utcnow()
        
        return True, None
    
    def transition_state(
        self,
        new_state: str,
        type_def: Optional[GenericType] = None
    ) -> tuple[bool, Optional[str]]:
        """
        Transition to a new state.
        
        Returns:
            (success, error_message)
        """
        # Check if transition is allowed
        if type_def and self.current_state:
            if not type_def.can_transition(self.current_state, new_state):
                return False, f"Cannot transition from {self.current_state} to {new_state}"
        
        # Track history
        if self.current_state:
            self.state_history.append({
                "from_state": self.current_state,
                "to_state": new_state,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        self.current_state = new_state
        self.updated_at = datetime.utcnow()
        
        return True, None
    
    def evolve(self, changes: Dict[str, Any]) -> "GenericObject":
        """
        Create a new version of this object with changes.
        
        This is IMMUTABLE evolution - the original object is preserved.
        """
        new_obj = GenericObject(
            id=f"{self.id}_v{len(self.state_history) + 1}",
            type_id=self.type_id,
            type_name=self.type_name,
            fields={**self.fields, **changes},
            current_state=self.current_state,
            state_history=self.state_history.copy(),
            field_history={k: v.copy() for k, v in self.field_history.items()},
            relations=self.relations.copy(),
            confidence=self.confidence,
            tags=self.tags.copy()
        )
        new_obj.updated_at = datetime.utcnow()
        return new_obj
    
    def to_search_text(self) -> str:
        """Convert to searchable text for semantic search."""
        parts = [f"type:{self.type_name}"]
        
        for name, value in self.fields.items():
            if isinstance(value, str):
                parts.append(f"{name}:{value}")
            elif isinstance(value, (list, dict)):
                parts.append(f"{name}:{json.dumps(value)}")
            else:
                parts.append(f"{name}:{str(value)}")
        
        if self.tags:
            parts.append(f"tags:{','.join(self.tags)}")
        
        return " ".join(parts)
    
    def get_cognitive_summary(self) -> Dict[str, Any]:
        """Get a cognitive summary for reasoning."""
        return {
            "id": self.id,
            "type": self.type_name,
            "state": self.current_state,
            "confidence": self.confidence,
            "importance": self.importance,
            "learning_state": self.learning_state,
            "key_fields": {
                k: v for k, v in self.fields.items()
                if k in ["title", "name", "description"]
            },
            "relations_count": len(self.relations),
            "age_hours": (datetime.utcnow() - self.created_at).total_seconds() / 3600
        }


# =============================================================================
# GENERIC ENGINE
# =============================================================================

class GenericEngine:
    """
    Engine for managing Generic Types and Objects.
    
    This is the DATA BRAIN of the Cognitive System.
    
    Capabilities:
    - Type registry and validation
    - Object CRUD operations
    - Search and query
    - Relation traversal
    - Evolution tracking
    """
    
    def __init__(self):
        """Initialize the Generic Engine."""
        # Type registry
        self._types: Dict[str, GenericType] = {}
        
        # Object storage
        self._objects: Dict[str, GenericObject] = {}
        
        # Indexes for fast lookup
        self._type_index: Dict[str, Set[str]] = {}  # type_name -> set of object IDs
        self._tag_index: Dict[str, Set[str]] = {}   # tag -> set of object IDs
        self._state_index: Dict[str, Set[str]] = {} # state -> set of object IDs
    
    # =========================================================================
    # TYPE MANAGEMENT
    # =========================================================================
    
    def register_type(self, type_def: GenericType) -> str:
        """Register a Generic Type."""
        self._types[type_def.id] = type_def
        self._types[type_def.name] = type_def  # Also index by name
        self._type_index[type_def.name] = set()
        return type_def.id
    
    def get_type(self, type_id_or_name: str) -> Optional[GenericType]:
        """Get a type by ID or name."""
        return self._types.get(type_id_or_name)
    
    def list_types(self) -> List[GenericType]:
        """List all registered types."""
        return list(set(self._types.values()))
    
    # =========================================================================
    # OBJECT MANAGEMENT
    # =========================================================================
    
    def create_object(
        self,
        type_name: str,
        fields: Dict[str, Any],
        initial_state: Optional[str] = None,
        tags: Optional[List[str]] = None,
        confidence: float = 1.0
    ) -> tuple[Optional[GenericObject], List[str]]:
        """
        Create a new Generic Object.
        
        Returns:
            (object, list of errors)
        """
        type_def = self.get_type(type_name)
        if not type_def:
            return None, [f"Type '{type_name}' not found"]
        
        # Validate
        is_valid, errors = type_def.validate_data(fields)
        if not is_valid:
            return None, errors
        
        # Create object
        obj = GenericObject(
            type_id=type_def.id,
            type_name=type_def.name,
            fields=fields,
            current_state=initial_state or type_def.initial_state,
            tags=tags or [],
            confidence=confidence
        )
        
        # Store
        self._objects[obj.id] = obj
        
        # Update indexes
        self._type_index.setdefault(type_def.name, set()).add(obj.id)
        for tag in (tags or []):
            self._tag_index.setdefault(tag, set()).add(obj.id)
        if obj.current_state:
            self._state_index.setdefault(obj.current_state, set()).add(obj.id)
        
        return obj, []
    
    def get_object(self, object_id: str) -> Optional[GenericObject]:
        """Get an object by ID."""
        obj = self._objects.get(object_id)
        if obj:
            obj.access_count += 1
        return obj
    
    def update_object(
        self,
        object_id: str,
        changes: Dict[str, Any]
    ) -> tuple[Optional[GenericObject], List[str]]:
        """Update an object's fields."""
        obj = self._objects.get(object_id)
        if not obj:
            return None, ["Object not found"]
        
        type_def = self.get_type(obj.type_id)
        errors = []
        
        for name, value in changes.items():
            field_def = type_def.get_field(name) if type_def else None
            success, error = obj.set_field(name, value, field_def)
            if not success:
                errors.append(error)
        
        if errors:
            return None, errors
        
        return obj, []
    
    def delete_object(self, object_id: str) -> bool:
        """Delete an object."""
        obj = self._objects.pop(object_id, None)
        if not obj:
            return False
        
        # Update indexes
        self._type_index.get(obj.type_name, set()).discard(object_id)
        for tag in obj.tags:
            self._tag_index.get(tag, set()).discard(object_id)
        if obj.current_state:
            self._state_index.get(obj.current_state, set()).discard(object_id)
        
        return True
    
    # =========================================================================
    # QUERY OPERATIONS
    # =========================================================================
    
    def find_by_type(self, type_name: str) -> List[GenericObject]:
        """Find all objects of a type."""
        ids = self._type_index.get(type_name, set())
        return [self._objects[i] for i in ids if i in self._objects]
    
    def find_by_tag(self, tag: str) -> List[GenericObject]:
        """Find all objects with a tag."""
        ids = self._tag_index.get(tag, set())
        return [self._objects[i] for i in ids if i in self._objects]
    
    def find_by_state(self, state: str) -> List[GenericObject]:
        """Find all objects in a state."""
        ids = self._state_index.get(state, set())
        return [self._objects[i] for i in ids if i in self._objects]
    
    def find_by_field(
        self,
        type_name: str,
        field_name: str,
        field_value: Any
    ) -> List[GenericObject]:
        """Find objects by field value."""
        results = []
        for obj in self.find_by_type(type_name):
            if obj.fields.get(field_name) == field_value:
                results.append(obj)
        return results
    
    def query(
        self,
        type_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        state: Optional[str] = None,
        field_filters: Optional[Dict[str, Any]] = None,
        min_confidence: Optional[float] = None,
        limit: int = 100
    ) -> List[GenericObject]:
        """
        Complex query with multiple filters.
        """
        # Start with all objects or type-filtered
        if type_name:
            candidates = self.find_by_type(type_name)
        else:
            candidates = list(self._objects.values())
        
        results = []
        for obj in candidates:
            # Check tags
            if tags and not all(t in obj.tags for t in tags):
                continue
            
            # Check state
            if state and obj.current_state != state:
                continue
            
            # Check field filters
            if field_filters:
                match = all(
                    obj.fields.get(k) == v 
                    for k, v in field_filters.items()
                )
                if not match:
                    continue
            
            # Check confidence
            if min_confidence and obj.confidence < min_confidence:
                continue
            
            results.append(obj)
            
            if len(results) >= limit:
                break
        
        return results
    
    # =========================================================================
    # COGNITIVE OPERATIONS
    # =========================================================================
    
    def get_cognitive_context(
        self,
        object_ids: List[str],
        include_relations: bool = True,
        depth: int = 1
    ) -> Dict[str, Any]:
        """
        Get cognitive context for a set of objects.
        
        This is used for REASONING - providing context about
        related objects for LLM processing.
        """
        context = {
            "objects": [],
            "relations": [],
            "summary": {}
        }
        
        visited = set()
        
        def collect_related(obj_id: str, current_depth: int):
            if current_depth > depth or obj_id in visited:
                return
            
            visited.add(obj_id)
            obj = self.get_object(obj_id)
            if not obj:
                return
            
            context["objects"].append(obj.get_cognitive_summary())
            
            if include_relations:
                for rel_id in obj.relations:
                    rel_obj = self.get_object(rel_id)
                    if rel_obj:
                        context["relations"].append({
                            "from": obj_id,
                            "to": rel_id,
                            "to_type": rel_obj.type_name
                        })
                        collect_related(rel_id, current_depth + 1)
        
        for obj_id in object_ids:
            collect_related(obj_id, 0)
        
        # Create summary
        types = {}
        for obj_sum in context["objects"]:
            t = obj_sum["type"]
            types[t] = types.get(t, 0) + 1
        
        context["summary"] = {
            "total_objects": len(context["objects"]),
            "total_relations": len(context["relations"]),
            "types": types
        }
        
        return context
    
    def get_stats(self) -> Dict[str, Any]:
        """Get engine statistics."""
        return {
            "total_types": len(set(self._types.values())),
            "total_objects": len(self._objects),
            "types_indexed": list(self._type_index.keys()),
            "tags_indexed": list(self._tag_index.keys()),
            "states_indexed": list(self._state_index.keys())
        }
