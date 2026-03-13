"""
Phoenix Agentic System - Core Types
===================================

Defines all core data structures for the agent system.

Key Concepts:
- Task: Atomic unit of work
- TaskPlan: Ordered list of tasks with dependencies
- AgentResponse: Standardized agent output
- WorkflowState: Complete workflow execution state
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime
import uuid


class AgentType(str, Enum):
    """Types of agents in the Phoenix system."""
    
    PLANNING = "planning"      # Task decomposition
    EXECUTION = "execution"    # LLM execution via Gateway
    TOOL = "tool"              # External tool integration
    MEMORY = "memory"          # GSTMFS memory management
    ORCHESTRATOR = "orchestrator"  # Workflow coordination


class TaskStatus(str, Enum):
    """Status of a task in the system."""
    
    PENDING = "pending"        # Not yet started
    QUEUED = "queued"          # In execution queue
    RUNNING = "running"        # Currently executing
    COMPLETED = "completed"    # Successfully finished
    FAILED = "failed"          # Execution failed
    SKIPPED = "skipped"        # Skipped due to conditions
    RETRYING = "retrying"      # Retrying after failure


class TaskPriority(str, Enum):
    """Priority levels for tasks."""
    
    CRITICAL = "critical"      # Must complete, blocks all others
    HIGH = "high"              # Important, should complete first
    NORMAL = "normal"          # Standard priority
    LOW = "low"                # Can be delayed


class Task(BaseModel):
    """
    Atomic unit of work in the agent system.
    
    A task represents a single, focused action that an agent can perform.
    Tasks are created by the PlanningAgent and executed by ExecutionAgent
    or ToolAgent.
    """
    
    # Identity
    id: str = Field(default_factory=lambda: f"task_{uuid.uuid4().hex[:8]}")
    parent_id: Optional[str] = Field(default=None, description="Parent task if this is a subtask")
    
    # Core
    description: str = Field(..., description="Human-readable task description")
    agent_type: AgentType = Field(..., description="Which agent should handle this task")
    
    # Status
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    priority: TaskPriority = Field(default=TaskPriority.NORMAL)
    
    # Execution
    input_data: Dict[str, Any] = Field(default_factory=dict, description="Input parameters")
    output_data: Optional[Dict[str, Any]] = Field(default=None, description="Execution results")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    
    # Dependencies
    dependencies: List[str] = Field(default_factory=list, description="Task IDs that must complete first")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    
    # Retry configuration
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_count: int = Field(default=0, description="Current retry count")
    
    # Budget tracking
    estimated_cost: float = Field(default=0.0, description="Estimated cost in USD")
    actual_cost: float = Field(default=0.0, description="Actual cost incurred")
    
    # Model preferences
    preferred_model: Optional[str] = Field(default=None, description="Preferred LLM model")
    fallback_models: List[str] = Field(default_factory=list, description="Fallback models")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "task_a1b2c3d4",
                "description": "Generate Python code for data processing",
                "agent_type": "execution",
                "status": "pending",
                "priority": "normal",
                "input_data": {
                    "prompt": "Write a function to process CSV files",
                    "language": "python"
                },
                "dependencies": [],
                "max_retries": 3
            }
        }
    
    def can_execute(self, completed_tasks: List[str]) -> bool:
        """Check if all dependencies are satisfied."""
        return all(dep_id in completed_tasks for dep_id in self.dependencies)
    
    def mark_started(self) -> None:
        """Mark task as started."""
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.utcnow()
    
    def mark_completed(self, output: Dict[str, Any], cost: float = 0.0) -> None:
        """Mark task as completed with results."""
        self.status = TaskStatus.COMPLETED
        self.output_data = output
        self.actual_cost = cost
        self.completed_at = datetime.utcnow()
    
    def mark_failed(self, error: str) -> None:
        """Mark task as failed with error."""
        self.status = TaskStatus.FAILED
        self.error = error
        self.completed_at = datetime.utcnow()
    
    def can_retry(self) -> bool:
        """Check if task can be retried."""
        return self.retry_count < self.max_retries
    
    def increment_retry(self) -> None:
        """Increment retry counter."""
        self.retry_count += 1
        self.status = TaskStatus.RETRYING


class TaskPlan(BaseModel):
    """
    Ordered plan of tasks with dependency graph.
    
    Created by PlanningAgent, represents a complete execution plan
    for achieving a user goal.
    """
    
    # Identity
    id: str = Field(default_factory=lambda: f"plan_{uuid.uuid4().hex[:8]}")
    
    # Core
    goal: str = Field(..., description="Original user goal")
    tasks: List[Task] = Field(default_factory=list, description="Ordered list of tasks")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    estimated_total_cost: float = Field(default=0.0, description="Total estimated cost")
    estimated_duration_seconds: int = Field(default=0, description="Estimated duration")
    
    # Execution tracking
    current_task_index: int = Field(default=0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "plan_a1b2c3d4",
                "goal": "Build a REST API for user management",
                "tasks": [],
                "estimated_total_cost": 0.05
            }
        }
    
    def add_task(self, task: Task) -> None:
        """Add a task to the plan."""
        self.tasks.append(task)
        self.estimated_total_cost += task.estimated_cost
    
    def get_pending_tasks(self) -> List[Task]:
        """Get all pending tasks."""
        return [t for t in self.tasks if t.status == TaskStatus.PENDING]
    
    def get_executable_tasks(self, completed_task_ids: List[str]) -> List[Task]:
        """Get tasks that can be executed (pending + dependencies satisfied)."""
        return [
            t for t in self.tasks
            if t.status == TaskStatus.PENDING and t.can_execute(completed_task_ids)
        ]
    
    def get_completed_task_ids(self) -> List[str]:
        """Get IDs of all completed tasks."""
        return [t.id for t in self.tasks if t.status == TaskStatus.COMPLETED]
    
    def get_progress(self) -> Dict[str, Any]:
        """Get plan execution progress."""
        total = len(self.tasks)
        completed = len([t for t in self.tasks if t.status == TaskStatus.COMPLETED])
        failed = len([t for t in self.tasks if t.status == TaskStatus.FAILED])
        running = len([t for t in self.tasks if t.status == TaskStatus.RUNNING])
        
        return {
            "total_tasks": total,
            "completed": completed,
            "failed": failed,
            "running": running,
            "pending": total - completed - failed - running,
            "progress_percent": (completed / total * 100) if total > 0 else 0,
            "total_cost": sum(t.actual_cost for t in self.tasks),
            "estimated_cost": self.estimated_total_cost
        }
    
    def is_complete(self) -> bool:
        """Check if all tasks are completed (success or failure)."""
        return all(
            t.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.SKIPPED]
            for t in self.tasks
        )
    
    def is_successful(self) -> bool:
        """Check if all tasks completed successfully."""
        return all(t.status == TaskStatus.COMPLETED for t in self.tasks)


class AgentResponse(BaseModel):
    """
    Standardized response from any agent.
    
    All agents return this format for consistency.
    """
    
    # Identity
    agent_type: AgentType = Field(..., description="Type of agent that produced this response")
    task_id: Optional[str] = Field(default=None, description="Task ID if associated with a task")
    request_id: str = Field(default_factory=lambda: f"resp_{uuid.uuid4().hex[:8]}")
    
    # Status
    success: bool = Field(..., description="Whether the operation succeeded")
    
    # Content
    content: Optional[str] = Field(default=None, description="Primary output content")
    data: Dict[str, Any] = Field(default_factory=dict, description="Structured output data")
    
    # Execution info
    model_used: Optional[str] = Field(default=None, description="LLM model used")
    provider: Optional[str] = Field(default=None, description="Provider used")
    latency_ms: float = Field(default=0.0, description="Execution latency")
    
    # Cost
    cost: float = Field(default=0.0, description="Cost in USD")
    tokens_used: Dict[str, int] = Field(default_factory=dict)
    
    # Error handling
    error: Optional[str] = Field(default=None, description="Error message if not successful")
    should_retry: bool = Field(default=False, description="Whether to retry the operation")
    
    # Memory references
    memory_keys: List[str] = Field(default_factory=list, description="Memory keys referenced/created")
    
    class Config:
        json_schema_extra = {
            "example": {
                "agent_type": "execution",
                "task_id": "task_a1b2c3d4",
                "success": True,
                "content": "def process_csv(file_path): ...",
                "data": {"language": "python", "lines": 25},
                "model_used": "llama3.2:latest",
                "provider": "ollama_free",
                "latency_ms": 1234.56,
                "cost": 0.0001,
                "tokens_used": {"input": 50, "output": 200}
            }
        }


class WorkflowState(BaseModel):
    """
    Complete state of a workflow execution.
    
    Tracks the entire lifecycle of a user request from goal
    to final output.
    """
    
    # Identity
    id: str = Field(default_factory=lambda: f"wf_{uuid.uuid4().hex[:8]}")
    session_id: Optional[str] = Field(default=None, description="Session ID for continuity")
    
    # Input
    original_goal: str = Field(..., description="Original user goal/request")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    
    # Plan
    plan: Optional[TaskPlan] = Field(default=None, description="Generated execution plan")
    
    # Execution
    responses: List[AgentResponse] = Field(default_factory=list, description="All agent responses")
    current_phase: str = Field(default="initialized", description="Current workflow phase")
    
    # Memory
    memory_context: Dict[str, Any] = Field(default_factory=dict, description="Retrieved memory context")
    memory_updates: List[Dict[str, Any]] = Field(default_factory=list, description="Memory updates to save")
    
    # Status
    status: str = Field(default="running", description="Workflow status")
    error: Optional[str] = Field(default=None, description="Workflow error if failed")
    
    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    
    # Budget
    total_cost: float = Field(default=0.0, description="Total cost incurred")
    budget_limit: float = Field(default=1.0, description="Budget limit for this workflow")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "wf_a1b2c3d4",
                "original_goal": "Build a REST API for user management",
                "current_phase": "planning",
                "status": "running",
                "total_cost": 0.02
            }
        }
    
    def add_response(self, response: AgentResponse) -> None:
        """Add an agent response and update total cost."""
        self.responses.append(response)
        self.total_cost += response.cost
    
    def get_progress(self) -> Dict[str, Any]:
        """Get workflow progress summary."""
        plan_progress = self.plan.get_progress() if self.plan else {}
        
        return {
            "workflow_id": self.id,
            "status": self.status,
            "phase": self.current_phase,
            "total_cost": self.total_cost,
            "budget_remaining": self.budget_limit - self.total_cost,
            "plan_progress": plan_progress,
            "responses_count": len(self.responses)
        }
    
    def is_budget_exceeded(self) -> bool:
        """Check if budget is exceeded."""
        return self.total_cost > self.budget_limit
    
    def mark_completed(self, success: bool = True) -> None:
        """Mark workflow as completed."""
        self.status = "completed" if success else "failed"
        self.completed_at = datetime.utcnow()
