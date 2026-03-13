"""
Phoenix Agentic System - Workflow Orchestrator
=============================================

Main orchestrator that coordinates all agents to execute
complex workflows from user goals.

Flow:
1. Receive user goal
2. PlanningAgent creates execution plan
3. MemoryAgent retrieves relevant context
4. Execute tasks via ExecutionAgent/ToolAgent
5. Update memory with results
6. Return final output
"""

from typing import Optional, Dict, Any, List
import time
import asyncio
from datetime import datetime

from ..core.types import (
    AgentType,
    Task,
    TaskPlan,
    TaskStatus,
    AgentResponse,
    WorkflowState
)
from ..planning.planning_agent import PlanningAgent
from ..execution.execution_agent import ExecutionAgent
from ..tool.tool_agent import ToolAgent
from ..memory.memory_agent import MemoryAgent, GSTMFS


class WorkflowOrchestrator:
    """
    Main orchestrator for Phoenix Agentic System.
    
    Coordinates all agents to execute complex workflows:
    - Planning: Decompose goals into tasks
    - Memory: Context retrieval and storage
    - Execution: LLM-based task execution
    - Tools: External tool integration
    
    Features:
    - Budget tracking
    - Parallel task execution
    - Error recovery
    - Progress monitoring
    """
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        default_model: str = "llama3.2:latest",
        default_budget: float = 1.0,
        max_parallel_tasks: int = 3
    ):
        """
        Initialize the orchestrator.
        
        Args:
            gateway_url: URL of the Phoenix LLM Gateway
            api_key: API key for authentication
            default_model: Default model to use
            default_budget: Default budget limit per workflow
            max_parallel_tasks: Maximum parallel task executions
        """
        self.gateway_url = gateway_url
        self.api_key = api_key
        self.default_model = default_model
        self.default_budget = default_budget
        self.max_parallel_tasks = max_parallel_tasks
        
        # Initialize GSTMFS (shared memory system)
        self.gstmfs = GSTMFS(gateway_url=gateway_url)
        
        # Initialize agents
        self.planning_agent = PlanningAgent(
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        
        self.execution_agent = ExecutionAgent(
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        
        self.tool_agent = ToolAgent(
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        
        self.memory_agent = MemoryAgent(
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model,
            gstmfs=self.gstmfs
        )
        
        # Active workflows
        self._active_workflows: Dict[str, WorkflowState] = {}
    
    async def execute(
        self,
        goal: str,
        context: Optional[Dict[str, Any]] = None,
        budget: Optional[float] = None,
        session_id: Optional[str] = None
    ) -> WorkflowState:
        """
        Execute a user goal through the agent system.
        
        This is the main entry point for the Agentic System.
        
        Args:
            goal: The user's goal/request
            context: Additional context
            budget: Budget limit for this workflow
            session_id: Session ID for continuity
            
        Returns:
            WorkflowState with all results
        """
        # Create workflow state
        workflow = WorkflowState(
            original_goal=goal,
            context=context or {},
            budget_limit=budget or self.default_budget,
            session_id=session_id
        )
        workflow.started_at = datetime.utcnow()
        workflow.current_phase = "initializing"
        self._active_workflows[workflow.id] = workflow
        
        try:
            # Phase 1: Memory retrieval
            workflow.current_phase = "memory_retrieval"
            memory_context = await self._retrieve_memory_context(goal, session_id)
            workflow.memory_context = memory_context
            
            # Check budget after memory retrieval
            if workflow.is_budget_exceeded():
                workflow.mark_completed(success=False)
                workflow.error = "Budget exceeded during initialization"
                return workflow
            
            # Phase 2: Planning
            workflow.current_phase = "planning"
            plan = await self._create_plan(goal, context, memory_context)
            workflow.plan = plan
            
            # Phase 3: Execution
            workflow.current_phase = "execution"
            await self._execute_plan(workflow)
            
            # Phase 4: Memory storage
            workflow.current_phase = "memory_storage"
            await self._store_results(workflow)
            
            # Mark complete
            workflow.current_phase = "completed"
            workflow.mark_completed(success=True)
            
        except Exception as e:
            workflow.current_phase = "error"
            workflow.error = str(e)
            workflow.mark_completed(success=False)
        
        return workflow
    
    async def _retrieve_memory_context(
        self,
        goal: str,
        session_id: Optional[str]
    ) -> Dict[str, Any]:
        """Retrieve relevant memory context."""
        context = {}
        
        # Search for relevant memories
        search_response = await self.memory_agent.search_memory(
            query=goal,
            limit=5
        )
        
        if search_response.success and search_response.data.get("results"):
            context["relevant_memories"] = search_response.data["results"]
        
        # Retrieve session context if available
        if session_id:
            session_response = await self.memory_agent.recall(f"session_{session_id}")
            if session_response.success:
                context["session_context"] = session_response.data
        
        return context
    
    async def _create_plan(
        self,
        goal: str,
        context: Dict[str, Any],
        memory_context: Dict[str, Any]
    ) -> TaskPlan:
        """Create execution plan."""
        # Combine context
        full_context = {**context, "memory": memory_context}
        
        # Use planning agent to create plan
        plan = await self.planning_agent.create_plan(goal, full_context)
        
        return plan
    
    async def _execute_plan(self, workflow: WorkflowState) -> None:
        """Execute the plan's tasks."""
        if not workflow.plan:
            return
        
        completed_task_ids: List[str] = []
        failed_tasks: List[str] = []
        
        while not workflow.plan.is_complete():
            # Check budget
            if workflow.is_budget_exceeded():
                # Mark remaining tasks as skipped
                for task in workflow.plan.tasks:
                    if task.status == TaskStatus.PENDING:
                        task.status = TaskStatus.SKIPPED
                        task.error = "Budget exceeded"
                break
            
            # Get executable tasks
            executable = workflow.plan.get_executable_tasks(completed_task_ids)
            
            if not executable:
                # Check for deadlocked tasks
                pending = workflow.plan.get_pending_tasks()
                if pending:
                    # Some tasks have unsatisfied dependencies
                    for task in pending:
                        task.mark_failed("Dependencies cannot be satisfied")
                break
            
            # Execute tasks (with parallelism limit)
            batch = executable[:self.max_parallel_tasks]
            
            results = await asyncio.gather(
                *[self._execute_task(task, workflow) for task in batch],
                return_exceptions=True
            )
            
            # Process results
            for task, result in zip(batch, results):
                if isinstance(result, Exception):
                    task.mark_failed(str(result))
                    failed_tasks.append(task.id)
                elif isinstance(result, AgentResponse):
                    workflow.add_response(result)
                    
                    if result.success:
                        task.mark_completed(
                            result.data or {},
                            result.cost
                        )
                        completed_task_ids.append(task.id)
                    else:
                        if task.can_retry():
                            task.increment_retry()
                            # Will be retried in next iteration
                        else:
                            task.mark_failed(result.error or "Unknown error")
                            failed_tasks.append(task.id)
    
    async def _execute_task(
        self,
        task: Task,
        workflow: WorkflowState
    ) -> AgentResponse:
        """Execute a single task with the appropriate agent."""
        # Build context for task
        context = {
            "workflow_id": workflow.id,
            "memory": workflow.memory_context,
            "previous_outputs": self._get_previous_outputs(workflow, task.dependencies)
        }
        
        # Select agent based on task type
        if task.agent_type == AgentType.EXECUTION:
            return await self.execution_agent.execute_with_retry(task, context)
        elif task.agent_type == AgentType.TOOL:
            return await self.tool_agent.execute_with_retry(task, context)
        elif task.agent_type == AgentType.MEMORY:
            return await self.memory_agent.execute_with_retry(task, context)
        else:
            return AgentResponse(
                agent_type=task.agent_type,
                task_id=task.id,
                success=False,
                error=f"Unknown agent type: {task.agent_type}"
            )
    
    def _get_previous_outputs(
        self,
        workflow: WorkflowState,
        dependencies: List[str]
    ) -> Dict[str, Any]:
        """Get outputs from dependency tasks."""
        outputs = {}
        
        if not workflow.plan:
            return outputs
        
        for task in workflow.plan.tasks:
            if task.id in dependencies and task.output_data:
                outputs[task.id] = task.output_data
        
        return outputs
    
    async def _store_results(self, workflow: WorkflowState) -> None:
        """Store workflow results in memory."""
        # Store final result
        final_result = self._compile_final_result(workflow)
        
        await self.memory_agent.remember(
            content=final_result,
            key=f"workflow_{workflow.id}",
            memory_type="result",
            metadata={
                "goal": workflow.original_goal,
                "session_id": workflow.session_id,
                "total_cost": workflow.total_cost
            }
        )
        
        # Update session context if available
        if workflow.session_id:
            await self.memory_agent.remember(
                content=str({
                    "last_workflow": workflow.id,
                    "last_goal": workflow.original_goal,
                    "timestamp": datetime.utcnow().isoformat()
                }),
                key=f"session_{workflow.session_id}",
                memory_type="context"
            )
    
    def _compile_final_result(self, workflow: WorkflowState) -> str:
        """Compile the final result from all responses."""
        if not workflow.responses:
            return "No results generated"
        
        # Get the last successful response as primary result
        successful = [r for r in workflow.responses if r.success]
        
        if successful:
            last = successful[-1]
            return last.content or "Task completed successfully"
        
        # All failed
        errors = [r.error for r in workflow.responses if r.error]
        return f"Workflow completed with errors: {'; '.join(errors[:3])}"
    
    # =========================================================================
    # Convenience Methods
    # =========================================================================
    
    async def chat(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Simple chat interface.
        
        For simple queries, bypasses full planning.
        
        Args:
            message: User message
            session_id: Session for continuity
            context: Additional context
            
        Returns:
            Dict with response and metadata
        """
        # Try memory retrieval for context
        memory_context = await self._retrieve_memory_context(message, session_id)
        
        # Simple execution (no planning)
        response = await self.execution_agent.generate(
            prompt=message,
            context={**memory_context, **(context or {})}
        )
        
        # Store in memory
        if session_id:
            await self.memory_agent.remember(
                content=f"User: {message}\nAssistant: {response.content}",
                key=f"session_{session_id}",
                memory_type="conversation"
            )
        
        return {
            "response": response.content,
            "model": response.model_used,
            "provider": response.provider,
            "cost": response.cost,
            "latency_ms": response.latency_ms,
            "session_id": session_id
        }
    
    async def generate_code(
        self,
        description: str,
        language: str = "python"
    ) -> Dict[str, Any]:
        """
        Code generation interface.
        
        Args:
            description: What the code should do
            language: Programming language
            
        Returns:
            Dict with generated code
        """
        response = await self.execution_agent.generate_code(
            description=description,
            language=language
        )
        
        return {
            "code": response.data.get("code", response.content),
            "language": language,
            "model": response.model_used,
            "cost": response.cost
        }
    
    def get_workflow(self, workflow_id: str) -> Optional[WorkflowState]:
        """Get a workflow by ID."""
        return self._active_workflows.get(workflow_id)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get orchestrator statistics."""
        return {
            "active_workflows": len(self._active_workflows),
            "planning_agent": self.planning_agent.get_stats(),
            "execution_agent": self.execution_agent.get_stats(),
            "tool_agent": self.tool_agent.get_stats(),
            "memory_agent": self.memory_agent.get_stats(),
            "gstmfs": self.gstmfs.get_stats()
        }
