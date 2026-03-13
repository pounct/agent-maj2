"""
Phoenix Agentic System - Planning Agent
======================================

Responsible for:
- Analyzing user goals
- Decomposing complex tasks into atomic units
- Creating execution plans with dependencies
- Estimating costs and duration
"""

from typing import Optional, Dict, Any, List
import json
import re

from ..core.base import BaseAgent
from ..core.types import (
    AgentType,
    AgentResponse,
    Task,
    TaskPlan,
    TaskPriority,
    TaskStatus
)


# Planning prompt templates
PLANNING_SYSTEM_PROMPT = """You are a task planning AI. Your job is to break down complex goals into atomic, executable tasks.

OUTPUT FORMAT (strict JSON):
{
    "analysis": "Brief analysis of the goal",
    "tasks": [
        {
            "description": "Clear description of the task",
            "agent_type": "execution|tool|memory",
            "priority": "critical|high|normal|low",
            "dependencies": ["task_id_1", "task_id_2"],
            "input_data": {"key": "value"},
            "estimated_cost": 0.01
        }
    ],
    "estimated_duration_seconds": 30,
    "strategy_notes": "Optional notes about the strategy"
}

AGENT TYPES:
- execution: LLM generation via Gateway (code, text, analysis)
- tool: External tool execution (API calls, file operations)
- memory: Memory operations (store, retrieve, search)

RULES:
1. Each task should be atomic and focused
2. Use dependencies for ordering
3. Estimate costs conservatively
4. Consider parallel execution where possible
5. Always output valid JSON
"""

TOOL_DETECTION_PROMPT = """Analyze if this task requires external tools.

Task: {task}

External tools include:
- API calls (HTTP requests)
- File operations (read, write)
- Database queries
- Web scraping
- Code execution
- Calculator/math operations

Answer with JSON:
{
    "requires_tool": true/false,
    "tool_type": "api|file|database|web|code|calculator|none",
    "reasoning": "Brief explanation"
}
"""


class PlanningAgent(BaseAgent):
    """
    Agent responsible for task decomposition and plan creation.
    
    Capabilities:
    - Goal analysis
    - Task decomposition
    - Dependency resolution
    - Cost estimation
    - Strategy optimization
    """
    
    # Task type patterns for classification
    TASK_PATTERNS = {
        "code": [
            r"write\s+(code|function|script|program)",
            r"implement\s+",
            r"create\s+(a|an)\s+\w+\s+(function|class|module)",
            r"debug\s+",
            r"fix\s+(the\s+)?(code|bug|error)",
            r"refactor\s+"
        ],
        "analysis": [
            r"analyze\s+",
            r"explain\s+",
            r"compare\s+",
            r"evaluate\s+",
            r"review\s+",
            r"summarize\s+"
        ],
        "creative": [
            r"write\s+(a|an)\s+(story|poem|article|blog)",
            r"create\s+(content|copy)",
            r"generate\s+(ideas|names|titles)"
        ],
        "tool": [
            r"fetch\s+",
            r"download\s+",
            r"search\s+(the\s+)?web",
            r"call\s+(api|endpoint)",
            r"read\s+(file|document)",
            r"save\s+",
            r"execute\s+"
        ],
        "memory": [
            r"remember\s+",
            r"recall\s+",
            r"store\s+",
            r"what\s+did\s+(we|i)\s+(discuss|talk|say)",
            r"previous\s+(conversation|context)"
        ]
    }
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        default_model: str = "llama3.2:latest",
        planning_model: Optional[str] = None,
        max_tasks_per_plan: int = 20
    ):
        super().__init__(
            agent_type=AgentType.PLANNING,
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        self.planning_model = planning_model or default_model
        self.max_tasks_per_plan = max_tasks_per_plan
    
    async def execute(self, task: Task, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        Execute planning task.
        
        Input data should contain:
        - goal: The user's goal to decompose
        - context: Additional context (optional)
        """
        context = context or {}
        goal = task.input_data.get("goal", task.description)
        
        # Create planning prompt
        planning_prompt = self._build_planning_prompt(goal, context)
        
        # Call gateway
        start_time = self._get_time()
        result = await self.call_gateway(
            prompt=planning_prompt,
            model=self.planning_model,
            timeout=60.0  # Planning may take longer
        )
        latency = (self._get_time() - start_time) * 1000
        
        if not result.get("success"):
            return self._create_response(
                task=task,
                success=False,
                error=result.get("error", "Planning failed"),
                latency_ms=latency,
                should_retry=result.get("should_retry", False)
            )
        
        # Parse plan from response
        content = result.get("content", "")
        plan_data = self._parse_plan_response(content, goal)
        
        if plan_data is None:
            # Fallback: Create simple single-task plan
            plan_data = self._create_fallback_plan(goal)
        
        # Create TaskPlan object
        plan = TaskPlan(
            goal=goal,
            estimated_total_cost=plan_data.get("total_estimated_cost", 0.0),
            estimated_duration_seconds=plan_data.get("estimated_duration_seconds", 30)
        )
        
        # Add tasks from plan
        for task_data in plan_data.get("tasks", []):
            new_task = Task(
                description=task_data.get("description", "Unnamed task"),
                agent_type=AgentType(task_data.get("agent_type", "execution")),
                priority=TaskPriority(task_data.get("priority", "normal")),
                input_data=task_data.get("input_data", {}),
                estimated_cost=task_data.get("estimated_cost", 0.01),
                dependencies=task_data.get("dependencies", [])
            )
            plan.add_task(new_task)
        
        return self._create_response(
            task=task,
            success=True,
            content=content,
            data={
                "plan": plan.model_dump(),
                "analysis": plan_data.get("analysis", ""),
                "strategy_notes": plan_data.get("strategy_notes", "")
            },
            model_used=result.get("model"),
            provider=result.get("provider"),
            latency_ms=latency,
            cost=result.get("cost", 0.0)
        )
    
    async def create_plan(self, goal: str, context: Optional[Dict[str, Any]] = None) -> TaskPlan:
        """
        Create an execution plan for a goal.
        
        This is the main entry point for planning.
        
        Args:
            goal: The user's goal
            context: Additional context
            
        Returns:
            TaskPlan with decomposed tasks
        """
        task = Task(
            description=f"Create plan for: {goal[:100]}",
            agent_type=AgentType.PLANNING,
            input_data={"goal": goal, "context": context or {}}
        )
        
        response = await self.execute(task, context)
        
        if response.success and "plan" in response.data:
            plan_dict = response.data["plan"]
            return TaskPlan(**plan_dict)
        
        # Return minimal fallback plan
        return self._create_minimal_plan(goal)
    
    def _build_planning_prompt(self, goal: str, context: Dict[str, Any]) -> str:
        """Build the planning prompt."""
        context_str = ""
        if context:
            context_str = "\n\nCONTEXT:\n" + json.dumps(context, indent=2)
        
        return f"""{PLANNING_SYSTEM_PROMPT}

GOAL TO DECOMPOSE:
{goal}
{context_str}

Create a task plan for this goal. Output only valid JSON:"""
    
    def _parse_plan_response(self, content: str, goal: str) -> Optional[Dict[str, Any]]:
        """Parse the LLM response into a plan dictionary."""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                plan_data = json.loads(json_match.group())
                return self._validate_and_fix_plan(plan_data, goal)
        except json.JSONDecodeError:
            pass
        
        return None
    
    def _validate_and_fix_plan(self, plan_data: Dict[str, Any], goal: str) -> Dict[str, Any]:
        """Validate and fix common issues in the plan."""
        tasks = plan_data.get("tasks", [])
        
        # Limit tasks
        if len(tasks) > self.max_tasks_per_plan:
            tasks = tasks[:self.max_tasks_per_plan]
        
        # Assign IDs and fix dependencies
        task_ids = {}
        for i, task in enumerate(tasks):
            task_id = f"task_{i+1:02d}"
            task_ids[i] = task_id
            task["id"] = task_id
            
            # Validate agent_type
            if task.get("agent_type") not in ["execution", "tool", "memory"]:
                task["agent_type"] = "execution"
            
            # Validate priority
            if task.get("priority") not in ["critical", "high", "normal", "low"]:
                task["priority"] = "normal"
        
        # Fix dependencies to use correct IDs
        for i, task in enumerate(tasks):
            fixed_deps = []
            for dep_idx in task.get("dependencies", []):
                if isinstance(dep_idx, int) and dep_idx in task_ids:
                    fixed_deps.append(task_ids[dep_idx])
                elif isinstance(dep_idx, str):
                    fixed_deps.append(dep_idx)
            task["dependencies"] = fixed_deps
        
        plan_data["tasks"] = tasks
        plan_data["total_estimated_cost"] = sum(
            t.get("estimated_cost", 0.01) for t in tasks
        )
        
        return plan_data
    
    def _create_fallback_plan(self, goal: str) -> Dict[str, Any]:
        """Create a simple single-task plan as fallback."""
        return {
            "analysis": "Simple task - single execution step",
            "tasks": [{
                "id": "task_01",
                "description": goal,
                "agent_type": "execution",
                "priority": "normal",
                "dependencies": [],
                "input_data": {"prompt": goal},
                "estimated_cost": 0.01
            }],
            "estimated_duration_seconds": 30,
            "strategy_notes": "Fallback plan - single task",
            "total_estimated_cost": 0.01
        }
    
    def _create_minimal_plan(self, goal: str) -> TaskPlan:
        """Create a minimal plan with one task."""
        plan = TaskPlan(goal=goal)
        plan.add_task(Task(
            description=goal,
            agent_type=AgentType.EXECUTION,
            input_data={"prompt": goal}
        ))
        return plan
    
    def classify_task(self, description: str) -> str:
        """
        Classify a task description into a type.
        
        Returns: "code", "analysis", "creative", "tool", "memory", or "general"
        """
        desc_lower = description.lower()
        
        for task_type, patterns in self.TASK_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, desc_lower):
                    return task_type
        
        return "general"
    
    def _get_time(self) -> float:
        """Get current time in seconds."""
        import time
        return time.time()
