"""
Phoenix Agentic System
======================

Multi-agent orchestration system built on Phoenix LLM Gateway.

Components:
- BaseAgent: Abstract base class for all agents
- PlanningAgent: Task decomposition and plan creation
- ExecutionAgent: Task execution via LLM Gateway
- ToolAgent: External tool integration
- MemoryAgent: GSTMFS-backed memory management
- WorkflowOrchestrator: Agent coordination and workflow management
"""

from .core.types import (
    AgentType,
    TaskStatus,
    TaskPriority,
    Task,
    TaskPlan,
    AgentResponse,
    WorkflowState
)

from .core.base import BaseAgent
from .planning.planning_agent import PlanningAgent
from .execution.execution_agent import ExecutionAgent
from .tool.tool_agent import ToolAgent, ToolType, ToolResult
from .memory.memory_agent import MemoryAgent, GSTMFS, MemoryType, MemoryEntry
from .orchestration.workflow_orchestrator import WorkflowOrchestrator

from .api import create_agents_router

__all__ = [
    # Core Types
    "AgentType",
    "TaskStatus",
    "TaskPriority",
    "Task",
    "TaskPlan",
    "AgentResponse",
    "WorkflowState",
    # Base
    "BaseAgent",
    # Agents
    "PlanningAgent",
    "ExecutionAgent",
    "ToolAgent",
    "ToolType",
    "ToolResult",
    "MemoryAgent",
    "GSTMFS",
    "MemoryType",
    "MemoryEntry",
    # Orchestrator
    "WorkflowOrchestrator",
    # API
    "create_agents_router",
]
