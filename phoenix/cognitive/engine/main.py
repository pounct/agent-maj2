"""
Phoenix Cognitive Layer - Main Cognitive Engine
==============================================

The Main Cognitive Engine - THE COGNITIVE OPERATING SYSTEM.

This is NOT just an orchestrator.
This is a COGNITIVE SYSTEM that:

1. UNDERSTANDS before planning
2. REASONS before acting
3. STRUCTURES data before execution
4. VERIFIES before completing
5. LEARNS after execution

Architecture:
┌─────────────────────────────────────────────────────────────────┐
│                    COGNITIVE ENGINE                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Input ──> UNDERSTAND ──> REASON ──> STRUCTURE ──>              │
│                                                                  │
│           ──> EXECUTE ──> VERIFY ──> LEARN ──> Output           │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Generic   │  │  Relation   │  │   State     │              │
│  │   Engine    │  │   Engine    │  │  Machine    │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐                               │
│  │  Reasoning  │  │  Learning   │                               │
│  │   Engine    │  │   Engine    │                               │
│  └─────────────┘  └─────────────┘                               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

Usage:
    engine = CognitiveEngine()
    
    context = CognitiveContext(
        goal="Build a REST API for user management"
    )
    
    result = await engine.process(context)
"""

from typing import Optional, Dict, Any, List
import asyncio
from datetime import datetime
import uuid

from pydantic import BaseModel, Field as PydanticField

from .generic import GenericEngine, GenericObject, GenericType, Field, FieldType
from .relations import RelationEngine, CognitiveGraph, Relation, RelationType
from .state import (
    CognitiveState,
    CognitiveStateMachine,
    CognitiveContextData,
    StateTransition
)
from .reasoning import ReasoningEngine, ReasoningType, ReasoningContext, ReasoningResult
from .learning import LearningEngine, LearningType, LearningResult, FeedbackLoop


# =============================================================================
# COGNITIVE CONTEXT
# =============================================================================

class CognitiveContext(BaseModel):
    """
    High-level context for cognitive processing.
    
    This is the user-facing context that wraps the internal
    CognitiveContextData.
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"ctx_{uuid.uuid4().hex[:8]}")
    session_id: Optional[str] = PydanticField(default=None)
    
    # Input
    goal: str = PydanticField(..., description="The user's goal")
    input_data: Dict[str, Any] = PydanticField(default_factory=dict)
    constraints: Dict[str, Any] = PydanticField(default_factory=dict)
    
    # Configuration
    budget_limit: float = PydanticField(default=1.0, description="Budget limit in USD")
    timeout_seconds: float = PydanticField(default=60.0)
    
    # Context
    memory_context: Dict[str, Any] = PydanticField(default_factory=dict)
    previous_results: List[Dict[str, Any]] = PydanticField(default_factory=list)
    
    # Metadata
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "goal": "Build a REST API for user management",
                "input_data": {"language": "python", "framework": "fastapi"},
                "constraints": {"max_lines": 200},
                "budget_limit": 0.5
            }
        }


class CognitiveResult(BaseModel):
    """
    Result of cognitive processing.
    
    Contains:
    - The final output
    - Objects created/updated
    - Relations established
    - Learning insights
    - Statistics
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"result_{uuid.uuid4().hex[:8]}")
    context_id: str = PydanticField(..., description="ID of the context")
    
    # Output
    success: bool = PydanticField(default=False)
    output: Dict[str, Any] = PydanticField(default_factory=dict)
    error: Optional[str] = PydanticField(default=None)
    
    # Cognitive Data
    objects_created: List[str] = PydanticField(default_factory=list)
    relations_created: List[str] = PydanticField(default_factory=list)
    
    # Reasoning
    reasoning_chain: List[str] = PydanticField(default_factory=list)
    
    # Learning
    lessons_learned: List[str] = PydanticField(default_factory=list)
    
    # Statistics
    states_visited: List[str] = PydanticField(default_factory=list)
    total_cost: float = PydanticField(default=0.0)
    total_time_ms: float = PydanticField(default=0.0)
    
    # Metadata
    completed_at: datetime = PydanticField(default_factory=datetime.utcnow)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get result summary."""
        return {
            "id": self.id,
            "success": self.success,
            "objects_count": len(self.objects_created),
            "relations_count": len(self.relations_created),
            "cost": self.total_cost,
            "time_ms": self.total_time_ms,
            "states": self.states_visited
        }


# =============================================================================
# COGNITIVE ENGINE
# =============================================================================

class CognitiveEngine:
    """
    The Cognitive Engine - THE BRAIN.
    
    This is the main entry point for cognitive processing.
    It integrates:
    - Generic Engine (data structures)
    - Relation Engine (cognitive graph)
    - State Machine (execution flow)
    - Reasoning Engine (pre-LLM reasoning)
    - Learning Engine (post-execution learning)
    
    The cognitive flow:
    
    1. UNDERSTAND: Analyze goal, retrieve context
    2. REASON: Decompose, plan, structure
    3. EXECUTE: Perform actions via agents
    4. VERIFY: Validate results
    5. LEARN: Extract knowledge, improve
    
    Usage:
        engine = CognitiveEngine()
        
        context = CognitiveContext(
            goal="Build a REST API for user management"
        )
        
        result = await engine.process(context)
    """
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None
    ):
        """
        Initialize the Cognitive Engine.
        
        Args:
            gateway_url: URL of the Phoenix LLM Gateway
            api_key: API key for authentication
        """
        self.gateway_url = gateway_url
        self.api_key = api_key
        
        # Initialize sub-engines
        self.generic_engine = GenericEngine()
        self.relation_engine = RelationEngine()
        self.reasoning_engine = ReasoningEngine(
            generic_engine=self.generic_engine,
            relation_engine=self.relation_engine
        )
        self.learning_engine = LearningEngine(
            generic_engine=self.generic_engine,
            relation_engine=self.relation_engine
        )
        self.state_machine = CognitiveStateMachine()
        
        # Register built-in types
        self._register_builtin_types()
        
        # Register state functions
        self._register_state_functions()
    
    def _register_builtin_types(self) -> None:
        """Register built-in Generic Types."""
        types = [
            GenericType(
                name="Goal",
                fields=[
                    Field(name="description", type=FieldType.STRING, required=True),
                    Field(name="goal_type", type=FieldType.STRING),
                    Field(name="status", type=FieldType.ENUM, 
                          options=["pending", "in_progress", "completed", "failed"]),
                ],
                states=["pending", "in_progress", "completed", "failed"],
                initial_state="pending",
                semantic_meaning="A user goal to be achieved",
                cognitive_role="goal"
            ),
            GenericType(
                name="SubGoal",
                fields=[
                    Field(name="description", type=FieldType.STRING, required=True),
                    Field(name="order", type=FieldType.INTEGER),
                    Field(name="status", type=FieldType.ENUM,
                          options=["pending", "running", "completed", "failed"]),
                    Field(name="dependencies", type=FieldType.LIST),
                ],
                states=["pending", "running", "completed", "failed"],
                initial_state="pending",
                semantic_meaning="A sub-task of a larger goal",
                cognitive_role="task"
            ),
            GenericType(
                name="Concept",
                fields=[
                    Field(name="title", type=FieldType.STRING, required=True),
                    Field(name="description", type=FieldType.STRING),
                    Field(name="understanding_level", type=FieldType.ENUM,
                          options=["unknown", "learning", "understood", "mastered"],
                          default="unknown"),
                    Field(name="examples", type=FieldType.LIST),
                ],
                states=["unknown", "learning", "understood", "mastered"],
                initial_state="unknown",
                semantic_meaning="A concept that can be learned",
                cognitive_role="concept"
            ),
            GenericType(
                name="SuccessRecord",
                fields=[
                    Field(name="goal", type=FieldType.STRING),
                    Field(name="goal_type", type=FieldType.STRING),
                    Field(name="strategy", type=FieldType.STRING),
                    Field(name="result_summary", type=FieldType.STRING),
                ],
                semantic_meaning="Record of a successful execution",
                cognitive_role="memory"
            ),
            GenericType(
                name="FailureRecord",
                fields=[
                    Field(name="goal", type=FieldType.STRING),
                    Field(name="error", type=FieldType.STRING),
                    Field(name="failure_type", type=FieldType.STRING),
                    Field(name="suggested_fix", type=FieldType.STRING),
                ],
                semantic_meaning="Record of a failed execution",
                cognitive_role="memory"
            ),
            GenericType(
                name="Pattern",
                fields=[
                    Field(name="name", type=FieldType.STRING, required=True),
                    Field(name="data", type=FieldType.JSON),
                    Field(name="occurrences", type=FieldType.INTEGER, default=1),
                ],
                semantic_meaning="A recurring pattern",
                cognitive_role="knowledge"
            ),
        ]
        
        for t in types:
            self.generic_engine.register_type(t)
    
    def _register_state_functions(self) -> None:
        """Register state execution functions."""
        self.state_machine.register_state_function(
            CognitiveState.UNDERSTAND,
            self._execute_understand
        )
        self.state_machine.register_state_function(
            CognitiveState.PLAN,
            self._execute_plan
        )
        self.state_machine.register_state_function(
            CognitiveState.STRUCTURE,
            self._execute_structure
        )
        self.state_machine.register_state_function(
            CognitiveState.EXECUTE,
            self._execute_exec
        )
        self.state_machine.register_state_function(
            CognitiveState.VERIFY,
            self._execute_verify
        )
        self.state_machine.register_state_function(
            CognitiveState.LEARN,
            self._execute_learn
        )
    
    # =========================================================================
    # MAIN PROCESSING
    # =========================================================================
    
    async def process(self, context: CognitiveContext) -> CognitiveResult:
        """
        Process a cognitive context.
        
        This is the main entry point.
        
        Args:
            context: The cognitive context to process
            
        Returns:
            CognitiveResult with the output
        """
        start_time = datetime.utcnow()
        
        # Create internal context
        internal_context = CognitiveContextData(
            goal=context.goal,
            input_data=context.input_data,
            budget_limit=context.budget_limit
        )
        
        # Update memory context
        internal_context.memory_context = context.memory_context
        
        # Run state machine
        final_context = await self.state_machine.run(internal_context)
        
        # Build result
        result = CognitiveResult(
            context_id=internal_context.id,
            success=final_context.current_state == CognitiveState.COMPLETE,
            output=final_context.final_result or {},
            error=final_context.transition_history[-1].error if final_context.current_state == CognitiveState.FAILED else None,
            objects_created=final_context.generic_objects,
            relations_created=final_context.relations_created,
            reasoning_chain=[t.trigger for t in final_context.transition_history],
            lessons_learned=list(final_context.learning_data.keys()),
            states_visited=[t.from_state.value for t in final_context.transition_history],
            total_cost=final_context.budget_used,
            total_time_ms=(datetime.utcnow() - start_time).total_seconds() * 1000
        )
        
        return result
    
    # =========================================================================
    # STATE EXECUTION FUNCTIONS
    # =========================================================================
    
    async def _execute_understand(self, context: CognitiveContextData) -> Dict[str, Any]:
        """Execute UNDERSTAND state."""
        # Create reasoning context
        reasoning_ctx = ReasoningContext(
            goal=context.goal,
            input_data=context.input_data,
            memory_context=context.memory_context
        )
        
        # Analyze goal
        goal_analysis = await self.reasoning_engine.reason(
            ReasoningType.ANALYZE_GOAL,
            reasoning_ctx
        )
        
        # Analyze context
        context_analysis = await self.reasoning_engine.reason(
            ReasoningType.ANALYZE_CONTEXT,
            reasoning_ctx
        )
        
        # Store results
        context.understood_context = {
            "goal_type": goal_analysis.details.get("goal_type"),
            "complexity": goal_analysis.details.get("complexity"),
            "entities": goal_analysis.details.get("entities"),
            "relevant_context": context_analysis.details.get("relevant")
        }
        
        context.relevant_memories = context_analysis.details.get("relevant_objects", [])
        
        return {
            "success": True,
            "actions": ["analyzed_goal", "analyzed_context"],
            "context": context.understood_context,
            "memories": context.relevant_memories
        }
    
    async def _execute_plan(self, context: CognitiveContextData) -> Dict[str, Any]:
        """Execute PLAN state."""
        # Create reasoning context
        reasoning_ctx = ReasoningContext(
            goal=context.goal,
            input_data=context.input_data,
            memory_context=context.understood_context,
            previous_results={"analyze_goal": {"details": context.understood_context}}
        )
        
        # Decompose goal
        decomposition = await self.reasoning_engine.reason(
            ReasoningType.DECOMPOSE,
            reasoning_ctx
        )
        
        # Create plan
        plan_result = await self.reasoning_engine.reason(
            ReasoningType.CREATE_PLAN,
            reasoning_ctx
        )
        
        # Store results
        context.plan = plan_result.details
        context.sub_goals = decomposition.details.get("sub_goals", [])
        
        return {
            "success": True,
            "actions": ["decomposed_goal", "created_plan"],
            "plan": context.plan,
            "sub_goals": context.sub_goals
        }
    
    async def _execute_structure(self, context: CognitiveContextData) -> Dict[str, Any]:
        """Execute STRUCTURE state."""
        # Create reasoning context
        reasoning_ctx = ReasoningContext(
            goal=context.goal,
            input_data=context.input_data,
            memory_context=context.understood_context,
            previous_results={
                "analyze_goal": {"details": context.understood_context},
                "decompose": {"details": {"sub_goals": context.sub_goals}},
                "map_to_objects": {"derived_objects": []}
            }
        )
        
        # Map to objects
        objects_result = await self.reasoning_engine.reason(
            ReasoningType.MAP_TO_OBJECTS,
            reasoning_ctx
        )
        
        # Map to relations
        relations_result = await self.reasoning_engine.reason(
            ReasoningType.MAP_TO_RELATIONS,
            reasoning_ctx
        )
        
        # Create objects
        object_ids = []
        for obj_def in objects_result.derived_objects:
            obj, errors = self.generic_engine.create_object(
                type_name=obj_def.get("type", "Entity"),
                fields=obj_def.get("fields", {})
            )
            if obj:
                object_ids.append(obj.id)
        
        context.generic_objects = object_ids
        
        return {
            "success": True,
            "actions": ["mapped_objects", "mapped_relations"],
            "objects": object_ids,
            "relations": [r.get("relation_type") for r in relations_result.derived_relations]
        }
    
    async def _execute_exec(self, context: CognitiveContextData) -> Dict[str, Any]:
        """Execute EXECUTE state."""
        # This is where agents would be called
        # For now, we simulate execution
        
        execution_results = []
        
        # Simulate execution of sub-goals
        for i, sub_goal in enumerate(context.sub_goals):
            result = {
                "sub_goal": i,
                "description": sub_goal.get("description", ""),
                "status": "completed",
                "output": f"Executed: {sub_goal.get('description', '')[:50]}"
            }
            execution_results.append(result)
            
            # Update budget (simulated)
            context.budget_used += 0.01
        
        context.execution_results = execution_results
        
        return {
            "success": True,
            "actions": [f"executed_subgoal_{i}" for i in range(len(context.sub_goals))],
            "result": {
                "output": "\n".join(r["output"] for r in execution_results),
                "sub_results": execution_results
            },
            "cost": context.budget_used
        }
    
    async def _execute_verify(self, context: CognitiveContextData) -> Dict[str, Any]:
        """Execute VERIFY state."""
        # Create reasoning context for validation
        reasoning_ctx = ReasoningContext(
            goal=context.goal,
            input_data={
                "result": context.execution_results[-1] if context.execution_results else {}
            },
            constraints={"quality_threshold": 0.6}
        )
        
        # Validate result
        validation = await self.reasoning_engine.reason(
            ReasoningType.VALIDATE_RESULT,
            reasoning_ctx
        )
        
        context.verification_results = validation.details
        context.quality_score = validation.details.get("quality_score", 0.0)
        
        return {
            "success": validation.details.get("passed", False),
            "actions": ["validated_result"],
            "verification": context.verification_results,
            "quality_score": context.quality_score
        }
    
    async def _execute_learn(self, context: CognitiveContextData) -> Dict[str, Any]:
        """Execute LEARN state."""
        # Determine learning type
        learning_type = LearningType.SUCCESS if context.quality_score and context.quality_score > 0.6 else LearningType.FAILURE
        
        # Create feedback loop
        feedback = FeedbackLoop(
            goal=context.goal,
            context=context.understood_context,
            plan=context.plan or {},
            result={"output": context.execution_results},
            success=learning_type == LearningType.SUCCESS
        )
        
        # Learn
        learning_result = await self.learning_engine.learn(
            learning_type,
            feedback.to_learning_input()
        )
        
        # Store learning data
        context.learning_data = {
            "insight": learning_result.insight,
            "improvement": learning_result.improvement_score
        }
        
        # Create objects from learning
        for obj_def in learning_result.objects_to_create:
            obj, _ = self.generic_engine.create_object(
                type_name=obj_def.get("type", "Entity"),
                fields=obj_def.get("fields", {})
            )
            if obj:
                context.objects_updated.append(obj.id)
        
        # Set final result
        context.final_result = {
            "output": context.execution_results[-1].get("output", "") if context.execution_results else "",
            "quality_score": context.quality_score,
            "objects": context.generic_objects,
            "relations": context.relations_created
        }
        
        return {
            "success": True,
            "actions": ["learned"],
            "learning": context.learning_data,
            "updated_objects": context.objects_updated
        }
    
    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================
    
    async def understand(self, goal: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Quick understanding interface.
        
        Analyzes a goal without full execution.
        """
        reasoning_ctx = ReasoningContext(
            goal=goal,
            input_data=context or {}
        )
        
        analysis = await self.reasoning_engine.reason(
            ReasoningType.ANALYZE_GOAL,
            reasoning_ctx
        )
        
        return {
            "goal_type": analysis.details.get("goal_type"),
            "complexity": analysis.details.get("complexity"),
            "entities": analysis.details.get("entities"),
            "recommended_approach": analysis.details.get("pattern")
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cognitive engine statistics."""
        return {
            "generic_engine": self.generic_engine.get_stats(),
            "relation_engine": self.relation_engine.graph.get_stats(),
            "learning_engine": self.learning_engine.get_learning_stats()
        }
