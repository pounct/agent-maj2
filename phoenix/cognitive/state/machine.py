"""
Phoenix Cognitive Layer - Cognitive State Machine
================================================

The Cognitive State Machine defines the EXECUTION FLOW.

This is NOT just a workflow engine.
This is a COGNITIVE FLOW with states:

UNDERSTAND → PLAN → STRUCTURE → EXECUTE → VERIFY → LEARN

Each state has:
- Entry conditions
- Actions
- Exit conditions
- Failure handling
- Learning hooks

Key Difference from Traditional Workflows:
- Traditional: START → STEP1 → STEP2 → END
- Cognitive: UNDERSTAND (learn context) → PLAN (reason) → STRUCTURE (map to objects) 
             → EXECUTE (act) → VERIFY (check) → LEARN (improve) → (loop)
"""

from enum import Enum
from typing import Optional, Dict, Any, List, Callable, Awaitable
from pydantic import BaseModel, Field as PydanticField
from datetime import datetime
import uuid
import asyncio


# =============================================================================
# COGNITIVE STATES
# =============================================================================

class CognitiveState(str, Enum):
    """
    States in the Cognitive State Machine.
    
    The cognitive flow:
    
    UNDERSTAND: Analyze and comprehend the goal/context
        - What is being asked?
        - What context is relevant?
        - What memory is available?
    
    PLAN: Create an execution plan
        - Decompose into sub-goals
        - Identify dependencies
        - Estimate resources
    
    STRUCTURE: Map to Generic Objects
        - Create/update objects
        - Establish relations
        - Prepare data structures
    
    EXECUTE: Perform the actual work
        - Call agents
        - Use tools
        - Generate outputs
    
    VERIFY: Validate the results
        - Check correctness
        - Validate constraints
        - Ensure quality
    
    LEARN: Update knowledge
        - Store new information
        - Update relations
        - Improve models
    
    COMPLETE: Successfully finished
    FAILED: Failed with error
    """
    
    # Processing states
    INITIALIZED = "initialized"
    UNDERSTAND = "understand"
    PLAN = "plan"
    STRUCTURE = "structure"
    EXECUTE = "execute"
    VERIFY = "verify"
    LEARN = "learn"
    
    # Terminal states
    COMPLETE = "complete"
    FAILED = "failed"
    
    # Recovery states
    RETRY = "retry"
    ROLLBACK = "rollback"


# =============================================================================
# STATE TRANSITION
# =============================================================================

class StateTransition(BaseModel):
    """
    A transition between cognitive states.
    
    Records:
    - From and to states
    - Trigger (what caused the transition)
    - Actions taken
    - Results
    """
    
    id: str = PydanticField(default_factory=lambda: f"trans_{uuid.uuid4().hex[:8]}")
    from_state: CognitiveState = PydanticField(..., description="Source state")
    to_state: CognitiveState = PydanticField(..., description="Target state")
    
    # Trigger
    trigger: str = PydanticField(..., description="What triggered this transition")
    trigger_data: Dict[str, Any] = PydanticField(default_factory=dict)
    
    # Actions
    actions_taken: List[str] = PydanticField(default_factory=list, description="Actions performed")
    
    # Results
    success: bool = PydanticField(default=True, description="Was transition successful")
    result_data: Dict[str, Any] = PydanticField(default_factory=dict)
    error: Optional[str] = PydanticField(default=None, description="Error if failed")
    
    # Timing
    timestamp: datetime = PydanticField(default_factory=datetime.utcnow)
    duration_ms: float = PydanticField(default=0.0, description="Transition duration")
    
    # Metadata
    confidence: float = PydanticField(default=1.0, description="Confidence in this transition")
    learned: bool = PydanticField(default=False, description="Was learning applied")


# =============================================================================
# STATE HANDLER
# =============================================================================

class StateHandler(BaseModel):
    """
    Handler for a cognitive state.
    
    Defines:
    - Entry condition (can we enter this state?)
    - Execute function (what to do in this state)
    - Exit condition (are we done?)
    - Failure handling (what if something goes wrong?)
    """
    
    state: CognitiveState = PydanticField(..., description="The state this handler is for")
    
    # Conditions
    entry_condition: Optional[str] = PydanticField(
        default=None, 
        description="Condition to enter this state (Python expression)"
    )
    exit_condition: Optional[str] = PydanticField(
        default=None, 
        description="Condition to exit this state (Python expression)"
    )
    
    # Transitions
    on_success: CognitiveState = PydanticField(
        default=CognitiveState.COMPLETE,
        description="State to transition to on success"
    )
    on_failure: CognitiveState = PydanticField(
        default=CognitiveState.FAILED,
        description="State to transition to on failure"
    )
    on_retry: Optional[CognitiveState] = PydanticField(
        default=None,
        description="State to transition to for retry"
    )
    
    # Retry configuration
    max_retries: int = PydanticField(default=3, description="Maximum retry attempts")
    retry_delay_ms: int = PydanticField(default=1000, description="Delay between retries")
    
    # Learning
    learning_enabled: bool = PydanticField(default=True, description="Enable learning for this state")
    
    class Config:
        arbitrary_types_allowed = True


# =============================================================================
# COGNITIVE CONTEXT
# =============================================================================

class CognitiveContextData(BaseModel):
    """
    Data carried through the cognitive flow.
    
    This is the "working memory" of the state machine.
    """
    
    # Identity
    id: str = PydanticField(default_factory=lambda: f"ctx_{uuid.uuid4().hex[:8]}")
    
    # Input
    goal: str = PydanticField(..., description="The original goal")
    input_data: Dict[str, Any] = PydanticField(default_factory=dict, description="Input data")
    
    # Understanding phase
    understood_context: Dict[str, Any] = PydanticField(default_factory=dict)
    relevant_memories: List[str] = PydanticField(default_factory=list)
    
    # Planning phase
    plan: Optional[Dict[str, Any]] = PydanticField(default=None)
    sub_goals: List[str] = PydanticField(default_factory=list)
    
    # Structuring phase
    generic_objects: List[str] = PydanticField(default_factory=list)
    relations_created: List[str] = PydanticField(default_factory=list)
    
    # Execution phase
    execution_results: List[Dict[str, Any]] = PydanticField(default_factory=list)
    current_task: Optional[str] = PydanticField(default=None)
    
    # Verification phase
    verification_results: Dict[str, Any] = PydanticField(default_factory=dict)
    quality_score: Optional[float] = PydanticField(default=None)
    
    # Learning phase
    learning_data: Dict[str, Any] = PydanticField(default_factory=dict)
    objects_updated: List[str] = PydanticField(default_factory=list)
    
    # Output
    final_result: Optional[Dict[str, Any]] = PydanticField(default=None)
    
    # State machine state
    current_state: CognitiveState = PydanticField(default=CognitiveState.INITIALIZED)
    transition_history: List[StateTransition] = PydanticField(default_factory=list)
    retry_count: int = PydanticField(default=0)
    
    # Metadata
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    updated_at: datetime = PydanticField(default_factory=datetime.utcnow)
    
    # Budget
    budget_limit: float = PydanticField(default=1.0)
    budget_used: float = PydanticField(default=0.0)
    
    def add_transition(self, transition: StateTransition) -> None:
        """Add a transition to history."""
        self.transition_history.append(transition)
        self.current_state = transition.to_state
        self.updated_at = datetime.utcnow()
    
    def get_progress(self) -> Dict[str, Any]:
        """Get progress summary."""
        state_order = [
            CognitiveState.INITIALIZED,
            CognitiveState.UNDERSTAND,
            CognitiveState.PLAN,
            CognitiveState.STRUCTURE,
            CognitiveState.EXECUTE,
            CognitiveState.VERIFY,
            CognitiveState.LEARN,
            CognitiveState.COMPLETE
        ]
        
        try:
            current_idx = state_order.index(self.current_state)
        except ValueError:
            current_idx = -1
        
        return {
            "context_id": self.id,
            "current_state": self.current_state.value,
            "progress_percent": (current_idx / (len(state_order) - 1)) * 100 if current_idx >= 0 else 0,
            "transitions": len(self.transition_history),
            "budget_used": self.budget_used,
            "budget_remaining": self.budget_limit - self.budget_used
        }
    
    def is_terminal(self) -> bool:
        """Check if in terminal state."""
        return self.current_state in [CognitiveState.COMPLETE, CognitiveState.FAILED]


# =============================================================================
# COGNITIVE STATE MACHINE
# =============================================================================

class CognitiveStateMachine:
    """
    The Cognitive State Machine.
    
    This is NOT just a state machine.
    This is a COGNITIVE FLOW ENGINE that:
    - Understands context before planning
    - Structures data before execution
    - Verifies results before completion
    - Learns from each execution
    
    Usage:
        machine = CognitiveStateMachine()
        context = CognitiveContextData(goal="Write a Python function")
        
        async for state, ctx in machine.run(context):
            print(f"State: {state}, Progress: {ctx.get_progress()}")
    """
    
    def __init__(self):
        """Initialize the state machine."""
        self._handlers: Dict[CognitiveState, StateHandler] = {}
        self._state_functions: Dict[CognitiveState, Callable] = {}
        
        # Register default handlers
        self._register_default_handlers()
    
    def _register_default_handlers(self) -> None:
        """Register default state handlers."""
        handlers = [
            StateHandler(
                state=CognitiveState.UNDERSTAND,
                on_success=CognitiveState.PLAN,
                on_failure=CognitiveState.FAILED,
                on_retry=CognitiveState.UNDERSTAND
            ),
            StateHandler(
                state=CognitiveState.PLAN,
                on_success=CognitiveState.STRUCTURE,
                on_failure=CognitiveState.FAILED,
                on_retry=CognitiveState.PLAN
            ),
            StateHandler(
                state=CognitiveState.STRUCTURE,
                on_success=CognitiveState.EXECUTE,
                on_failure=CognitiveState.PLAN,  # Re-plan if structure fails
                on_retry=CognitiveState.STRUCTURE
            ),
            StateHandler(
                state=CognitiveState.EXECUTE,
                on_success=CognitiveState.VERIFY,
                on_failure=CognitiveState.STRUCTURE,  # Re-structure if execution fails
                on_retry=CognitiveState.EXECUTE
            ),
            StateHandler(
                state=CognitiveState.VERIFY,
                on_success=CognitiveState.LEARN,
                on_failure=CognitiveState.EXECUTE,  # Re-execute if verification fails
                on_retry=CognitiveState.EXECUTE
            ),
            StateHandler(
                state=CognitiveState.LEARN,
                on_success=CognitiveState.COMPLETE,
                on_failure=CognitiveState.COMPLETE,  # Still complete even if learning fails
                on_retry=None
            ),
        ]
        
        for handler in handlers:
            self._handlers[handler.state] = handler
    
    def register_state_function(
        self,
        state: CognitiveState,
        func: Callable[[CognitiveContextData], Awaitable[Dict[str, Any]]]
    ) -> None:
        """Register an async function for a state."""
        self._state_functions[state] = func
    
    async def run(
        self,
        context: CognitiveContextData,
        max_iterations: int = 50
    ) -> CognitiveContextData:
        """
        Run the state machine to completion.
        
        Args:
            context: Initial context
            max_iterations: Maximum state transitions
            
        Returns:
            Final context
        """
        iterations = 0
        
        while not context.is_terminal() and iterations < max_iterations:
            iterations += 1
            
            # Get handler for current state
            handler = self._handlers.get(context.current_state)
            
            if not handler:
                context.current_state = CognitiveState.FAILED
                break
            
            # Execute state function
            start_time = datetime.utcnow()
            
            try:
                if context.current_state in self._state_functions:
                    result = await self._state_functions[context.current_state](context)
                else:
                    result = await self._default_state_execution(context)
                
                success = result.get("success", True)
                error = result.get("error")
                
            except Exception as e:
                success = False
                error = str(e)
                result = {}
            
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            # Determine next state
            if success:
                next_state = handler.on_success
            else:
                if handler.on_retry and context.retry_count < handler.max_retries:
                    next_state = handler.on_retry
                    context.retry_count += 1
                else:
                    next_state = handler.on_failure
            
            # Create transition record
            transition = StateTransition(
                from_state=context.current_state,
                to_state=next_state,
                trigger="execution",
                actions_taken=result.get("actions", []),
                success=success,
                result_data=result,
                error=error,
                duration_ms=duration_ms
            )
            
            context.add_transition(transition)
            
            # Update context with result data
            await self._update_context(context, result)
        
        return context
    
    async def _default_state_execution(
        self,
        context: CognitiveContextData
    ) -> Dict[str, Any]:
        """Default execution for states without registered functions."""
        state = context.current_state
        
        if state == CognitiveState.INITIALIZED:
            # Move to UNDERSTAND
            return {"success": True, "actions": ["initialized"]}
        
        elif state == CognitiveState.UNDERSTAND:
            # Default understanding - just acknowledge goal
            context.understood_context = {"goal_analyzed": True}
            return {"success": True, "actions": ["analyzed_goal"]}
        
        elif state == CognitiveState.PLAN:
            # Default planning - single step plan
            context.plan = {"steps": [context.goal]}
            return {"success": True, "actions": ["created_plan"]}
        
        elif state == CognitiveState.STRUCTURE:
            # Default structuring - no objects
            return {"success": True, "actions": ["no_structuring_needed"]}
        
        elif state == CognitiveState.EXECUTE:
            # Default execution - acknowledge
            context.execution_results = [{"result": "executed"}]
            return {"success": True, "actions": ["executed"]}
        
        elif state == CognitiveState.VERIFY:
            # Default verification - pass
            context.verification_results = {"passed": True}
            context.quality_score = 1.0
            return {"success": True, "actions": ["verified"]}
        
        elif state == CognitiveState.LEARN:
            # Default learning - no-op
            return {"success": True, "actions": ["learning_complete"]}
        
        return {"success": False, "error": f"Unknown state: {state}"}
    
    async def _update_context(
        self,
        context: CognitiveContextData,
        result: Dict[str, Any]
    ) -> None:
        """Update context with result data."""
        # Budget tracking
        if "cost" in result:
            context.budget_used += result["cost"]
        
        # State-specific updates
        state = context.transition_history[-1].from_state if context.transition_history else None
        
        if state == CognitiveState.UNDERSTAND:
            if "context" in result:
                context.understood_context.update(result["context"])
            if "memories" in result:
                context.relevant_memories.extend(result["memories"])
        
        elif state == CognitiveState.PLAN:
            if "plan" in result:
                context.plan = result["plan"]
            if "sub_goals" in result:
                context.sub_goals = result["sub_goals"]
        
        elif state == CognitiveState.STRUCTURE:
            if "objects" in result:
                context.generic_objects.extend(result["objects"])
            if "relations" in result:
                context.relations_created.extend(result["relations"])
        
        elif state == CognitiveState.EXECUTE:
            if "result" in result:
                context.execution_results.append(result["result"])
        
        elif state == CognitiveState.VERIFY:
            if "verification" in result:
                context.verification_results = result["verification"]
            if "quality_score" in result:
                context.quality_score = result["quality_score"]
        
        elif state == CognitiveState.LEARN:
            if "learning" in result:
                context.learning_data = result["learning"]
            if "updated_objects" in result:
                context.objects_updated = result["updated_objects"]
    
    def get_state_diagram(self) -> str:
        """Get a text diagram of the state machine."""
        return """
    ┌─────────────────────────────────────────────────────────────────────┐
    │                    COGNITIVE STATE MACHINE                          │
    ├─────────────────────────────────────────────────────────────────────┤
    │                                                                      │
    │   INITIALIZED ─────────────────────────────────────> UNDERSTAND     │
    │                                                        │             │
    │                                                        ▼             │
    │                                                     PLAN             │
    │                                                        │             │
    │                                                        ▼             │
    │                                                   STRUCTURE          │
    │                                                        │             │
    │                                                        ▼             │
    │                                                    EXECUTE           │
    │                                                        │             │
    │                                                        ▼             │
    │                                                    VERIFY            │
    │                                                        │             │
    │                                                        ▼             │
    │                                                     LEARN             │
    │                                                        │             │
    │                                                        ▼             │
    │                                                    COMPLETE           │
    │                                                                      │
    │   Recovery paths:                                                    │
    │   EXECUTE ─(fail)→ STRUCTURE ─(fail)→ PLAN                          │
    │   VERIFY ─(fail)→ EXECUTE                                           │
    │   Any ─(max retries)→ FAILED                                        │
    │                                                                      │
    └─────────────────────────────────────────────────────────────────────┘
        """
