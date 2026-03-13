"""
Phoenix Agentic System - API Endpoints
=====================================

FastAPI endpoints for the Agentic System.

Endpoints:
- POST /v1/agents/execute - Execute a goal through the agent system
- POST /v1/agents/chat - Simple chat interface
- POST /v1/agents/code - Code generation
- GET /v1/agents/workflow/{id} - Get workflow status
- GET /v1/agents/memory/search - Search memory
- GET /v1/agents/stats - Get system statistics
"""

import time
from typing import Optional, Dict, Any, List
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..agents import (
    WorkflowOrchestrator,
    AgentType,
    TaskStatus,
    Task,
    TaskPlan,
    AgentResponse,
    WorkflowState
)


# =============================================================================
# Request/Response Models
# =============================================================================

class ExecuteRequest(BaseModel):
    """Request for full agent execution."""
    
    goal: str = Field(..., min_length=1, max_length=10000, description="User goal to execute")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    budget: Optional[float] = Field(default=None, description="Budget limit in USD")
    session_id: Optional[str] = Field(default=None, description="Session ID for continuity")
    
    class Config:
        json_schema_extra = {
            "example": {
                "goal": "Build a REST API for user management with authentication",
                "context": {"language": "python", "framework": "fastapi"},
                "budget": 0.5,
                "session_id": "sess_123"
            }
        }


class ChatRequest(BaseModel):
    """Request for simple chat."""
    
    message: str = Field(..., min_length=1, description="User message")
    session_id: Optional[str] = Field(default=None, description="Session ID")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What are the best practices for API design?",
                "session_id": "sess_123"
            }
        }


class CodeRequest(BaseModel):
    """Request for code generation."""
    
    description: str = Field(..., min_length=1, description="What the code should do")
    language: str = Field(default="python", description="Programming language")
    
    class Config:
        json_schema_extra = {
            "example": {
                "description": "Create a function that validates email addresses",
                "language": "python"
            }
        }


class MemorySearchRequest(BaseModel):
    """Request for memory search."""
    
    query: str = Field(..., min_length=1, description="Search query")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum results")


class WorkflowResponse(BaseModel):
    """Response for workflow status."""
    
    id: str
    status: str
    phase: str
    goal: str
    total_cost: float
    budget_limit: float
    progress: Dict[str, Any]
    responses: List[Dict[str, Any]]
    error: Optional[str] = None


# =============================================================================
# Router Factory
# =============================================================================

def create_agents_router(
    orchestrator: WorkflowOrchestrator,
    require_auth: bool = True
) -> APIRouter:
    """
    Create the agents API router.
    
    Args:
        orchestrator: The WorkflowOrchestrator instance
        require_auth: Whether to require authentication
        
    Returns:
        FastAPI router
    """
    router = APIRouter(prefix="/v1/agents", tags=["Agents"])
    
    @router.post("/execute", response_model=WorkflowResponse)
    async def execute_goal(request: ExecuteRequest, http_request: Request):
        """
        Execute a goal through the full agent system.
        
        This endpoint:
        1. Creates a plan via PlanningAgent
        2. Retrieves context via MemoryAgent
        3. Executes tasks via ExecutionAgent/ToolAgent
        4. Stores results in memory
        """
        start_time = time.time()
        
        # Get tenant info if authenticated
        tenant = getattr(http_request.state, 'tenant', None)
        
        # Determine budget
        budget = request.budget
        if budget is None and tenant:
            # Use remaining tenant budget
            budget = tenant.budget_limit - tenant.current_spend
        
        # Execute via orchestrator
        workflow = await orchestrator.execute(
            goal=request.goal,
            context=request.context,
            budget=budget,
            session_id=request.session_id
        )
        
        # Build response
        progress = workflow.get_progress()
        
        return WorkflowResponse(
            id=workflow.id,
            status=workflow.status,
            phase=workflow.current_phase,
            goal=workflow.original_goal,
            total_cost=workflow.total_cost,
            budget_limit=workflow.budget_limit,
            progress=progress.get("plan_progress", {}),
            responses=[r.model_dump() for r in workflow.responses],
            error=workflow.error
        )
    
    @router.post("/chat")
    async def chat(request: ChatRequest, http_request: Request):
        """
        Simple chat interface.
        
        Bypasses full planning for simple queries.
        Maintains session context for continuity.
        """
        result = await orchestrator.chat(
            message=request.message,
            session_id=request.session_id,
            context=request.context
        )
        
        return {
            "response": result["response"],
            "model": result.get("model"),
            "provider": result.get("provider"),
            "cost": result.get("cost", 0.0),
            "latency_ms": result.get("latency_ms", 0),
            "session_id": result.get("session_id")
        }
    
    @router.post("/code")
    async def generate_code(request: CodeRequest, http_request: Request):
        """
        Code generation endpoint.
        
        Generates code for a given description.
        """
        result = await orchestrator.generate_code(
            description=request.description,
            language=request.language
        )
        
        return {
            "code": result["code"],
            "language": result["language"],
            "model": result.get("model"),
            "cost": result.get("cost", 0.0)
        }
    
    @router.get("/workflow/{workflow_id}", response_model=WorkflowResponse)
    async def get_workflow(workflow_id: str, http_request: Request):
        """
        Get workflow status by ID.
        
        Returns the current state of a workflow execution.
        """
        workflow = orchestrator.get_workflow(workflow_id)
        
        if not workflow:
            raise HTTPException(404, f"Workflow not found: {workflow_id}")
        
        progress = workflow.get_progress()
        
        return WorkflowResponse(
            id=workflow.id,
            status=workflow.status,
            phase=workflow.current_phase,
            goal=workflow.original_goal,
            total_cost=workflow.total_cost,
            budget_limit=workflow.budget_limit,
            progress=progress.get("plan_progress", {}),
            responses=[r.model_dump() for r in workflow.responses],
            error=workflow.error
        )
    
    @router.post("/memory/search")
    async def search_memory(request: MemorySearchRequest, http_request: Request):
        """
        Search the GSTMFS memory system.
        
        Performs semantic search over stored memories.
        """
        from ..agents.memory import MemoryAgent
        
        # Create temporary memory agent for search
        memory_agent = orchestrator.memory_agent
        
        response = await memory_agent.search_memory(
            query=request.query,
            limit=request.limit
        )
        
        return {
            "query": request.query,
            "results": response.data.get("results", []),
            "count": response.data.get("count", 0)
        }
    
    @router.get("/memory/stats")
    async def memory_stats(http_request: Request):
        """Get memory system statistics."""
        return orchestrator.gstmfs.get_stats()
    
    @router.get("/stats")
    async def system_stats(http_request: Request):
        """Get full system statistics."""
        return orchestrator.get_stats()
    
    @router.get("/health")
    async def agents_health():
        """Health check for agent system."""
        stats = orchestrator.get_stats()
        
        return {
            "status": "ok",
            "active_workflows": stats["active_workflows"],
            "memory_entries": stats["gstmfs"]["total_entries"],
            "timestamp": datetime.utcnow().isoformat()
        }
    
    return router
