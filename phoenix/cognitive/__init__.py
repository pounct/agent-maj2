"""
Phoenix Cognitive Layer
======================

The TRUE cognitive architecture for Phoenix.

This is NOT just another agent framework.
This is a COGNITIVE OPERATING SYSTEM for LLMs.
"""

# Import from submodules
from .generic import (
    FieldType,
    Field,
    GenericType,
    GenericObject,
    GenericEngine
)

from .relations import (
    RelationKind,
    RelationType,
    Relation,
    CognitiveGraph,
    RelationEngine
)

from .state import (
    CognitiveState,
    StateTransition,
    StateHandler,
    CognitiveContextData,
    CognitiveStateMachine
)

from .reasoning import (
    ReasoningType,
    ReasoningContext,
    ReasoningResult,
    ReasoningEngine
)

from .learning import (
    LearningType,
    LearningResult,
    FeedbackLoop,
    LearningEngine
)

from .engine import (
    CognitiveEngine,
    CognitiveContext,
    CognitiveResult
)

__all__ = [
    # Generic System
    "FieldType",
    "Field",
    "GenericType",
    "GenericObject",
    "GenericEngine",
    # Relations
    "RelationKind",
    "RelationType",
    "Relation",
    "CognitiveGraph",
    "RelationEngine",
    # State Machine
    "CognitiveState",
    "StateTransition",
    "StateHandler",
    "CognitiveContextData",
    "CognitiveStateMachine",
    # Reasoning
    "ReasoningType",
    "ReasoningContext",
    "ReasoningResult",
    "ReasoningEngine",
    # Learning
    "LearningType",
    "LearningResult",
    "FeedbackLoop",
    "LearningEngine",
    # Main Engine
    "CognitiveEngine",
    "CognitiveContext",
    "CognitiveResult",
]
