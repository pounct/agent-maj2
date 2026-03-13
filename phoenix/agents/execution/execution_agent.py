"""
Phoenix Agentic System - Execution Agent
=======================================

Responsible for:
- LLM text generation via Gateway
- Code generation
- Analysis and reasoning tasks
- Response formatting
"""

from typing import Optional, Dict, Any, List
import time

from ..core.base import BaseAgent
from ..core.types import AgentType, AgentResponse, Task


# Execution templates
CODE_GENERATION_TEMPLATE = """You are an expert programmer. Generate clean, efficient, and well-documented code.

Task: {task}

Requirements:
- Write production-ready code
- Include error handling
- Add docstrings and comments
- Follow best practices

Output the code and brief explanation:"""

ANALYSIS_TEMPLATE = """You are an expert analyst. Provide thorough, structured analysis.

Task: {task}

Analysis format:
1. Key Findings
2. Implications
3. Recommendations

Provide your analysis:"""

GENERAL_EXECUTION_TEMPLATE = """Task: {task}

Complete this task effectively. Be thorough and accurate in your response."""


class ExecutionAgent(BaseAgent):
    """
    Agent responsible for LLM-based execution tasks.
    
    Capabilities:
    - Text generation
    - Code generation
    - Analysis and reasoning
    - Question answering
    - Content creation
    """
    
    # Task type to model mapping
    TASK_MODEL_MAP = {
        "code": "codellama:7b",      # Code tasks prefer code models
        "analysis": "llama3.2:latest",  # Analysis uses capable model
        "creative": "llama3.2:latest",  # Creative uses capable model
        "general": "llama3.2:latest"   # General purpose
    }
    
    # Fallback models if preferred not available
    FALLBACK_MODELS = [
        "llama3.2:latest",
        "llama3.1:8b",
        "mistral:7b",
        "gemma2:9b"
    ]
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        default_model: str = "llama3.2:latest",
        code_model: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ):
        super().__init__(
            agent_type=AgentType.EXECUTION,
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        self.code_model = code_model or "codellama:7b"
        self.max_tokens = max_tokens
        self.temperature = temperature
    
    async def execute(self, task: Task, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        Execute an execution task via the LLM Gateway.
        
        Input data should contain:
        - prompt: The prompt to send to the LLM
        - task_type: Type of task (code, analysis, creative, general)
        - model: Preferred model (optional)
        """
        context = context or {}
        
        # Get prompt from input_data
        prompt = task.input_data.get("prompt", task.description)
        task_type = task.input_data.get("task_type", "general")
        preferred_model = task.input_data.get("model") or task.preferred_model
        
        # Build the full prompt with template
        full_prompt = self._build_prompt(prompt, task_type, context)
        
        # Select model based on task type
        model = preferred_model or self._select_model(task_type)
        
        # Execute via gateway
        start_time = time.time()
        result = await self.call_gateway(
            prompt=full_prompt,
            model=model,
            timeout=60.0
        )
        latency = (time.time() - start_time) * 1000
        
        if not result.get("success"):
            return self._create_response(
                task=task,
                success=False,
                error=result.get("error", "Execution failed"),
                latency_ms=latency,
                model_used=model,
                should_retry=result.get("should_retry", True)
            )
        
        # Process the response
        content = result.get("content", "")
        processed_output = self._process_output(content, task_type)
        
        return self._create_response(
            task=task,
            success=True,
            content=content,
            data={
                "task_type": task_type,
                "processed": processed_output,
                "cached": result.get("cached", False)
            },
            model_used=result.get("model", model),
            provider=result.get("provider"),
            latency_ms=latency,
            cost=result.get("cost", 0.0)
        )
    
    async def generate(
        self,
        prompt: str,
        task_type: str = "general",
        model: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Simple generation interface.
        
        Args:
            prompt: The prompt to process
            task_type: Type of task (code, analysis, creative, general)
            model: Preferred model
            context: Additional context
            
        Returns:
            AgentResponse with generated content
        """
        task = Task(
            description=prompt[:100],
            agent_type=AgentType.EXECUTION,
            input_data={
                "prompt": prompt,
                "task_type": task_type,
                "model": model
            }
        )
        
        return await self.execute(task, context)
    
    async def generate_code(
        self,
        description: str,
        language: str = "python",
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Generate code for a description.
        
        Args:
            description: What the code should do
            language: Programming language
            context: Additional context
            
        Returns:
            AgentResponse with generated code
        """
        prompt = f"Generate {language} code for: {description}"
        
        task = Task(
            description=f"Generate {language} code",
            agent_type=AgentType.EXECUTION,
            input_data={
                "prompt": prompt,
                "task_type": "code",
                "language": language
            }
        )
        
        response = await self.execute(task, context)
        
        if response.success:
            # Extract code from response
            code = self._extract_code(response.content, language)
            response.data["code"] = code
            response.data["language"] = language
        
        return response
    
    async def analyze(
        self,
        content: str,
        analysis_type: str = "general",
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Analyze content.
        
        Args:
            content: Content to analyze
            analysis_type: Type of analysis
            context: Additional context
            
        Returns:
            AgentResponse with analysis
        """
        prompt = f"Perform {analysis_type} analysis on:\n\n{content}"
        
        task = Task(
            description=f"Analyze content ({analysis_type})",
            agent_type=AgentType.EXECUTION,
            input_data={
                "prompt": prompt,
                "task_type": "analysis"
            }
        )
        
        return await self.execute(task, context)
    
    def _build_prompt(
        self,
        prompt: str,
        task_type: str,
        context: Dict[str, Any]
    ) -> str:
        """Build the full prompt with appropriate template."""
        # Add context if available
        context_str = ""
        if context:
            if "memory" in context:
                context_str += f"\n\nRelevant context from memory:\n{context['memory']}"
            if "previous_outputs" in context:
                context_str += f"\n\nPrevious outputs:\n{context['previous_outputs']}"
        
        # Select template based on task type
        if task_type == "code":
            template = CODE_GENERATION_TEMPLATE
        elif task_type == "analysis":
            template = ANALYSIS_TEMPLATE
        else:
            template = GENERAL_EXECUTION_TEMPLATE
        
        return template.format(task=prompt) + context_str
    
    def _select_model(self, task_type: str) -> str:
        """Select appropriate model for task type."""
        return self.TASK_MODEL_MAP.get(task_type, self.default_model)
    
    def _process_output(self, content: str, task_type: str) -> Dict[str, Any]:
        """Process and structure the output."""
        result = {
            "raw_length": len(content),
            "word_count": len(content.split()),
            "task_type": task_type
        }
        
        if task_type == "code":
            result["has_code_blocks"] = "```" in content
            result["code_blocks_count"] = content.count("```") // 2
        
        return result
    
    def _extract_code(self, content: str, language: str) -> str:
        """Extract code from response."""
        import re
        
        # Try to find code blocks
        pattern = rf"```(?:{language})?\s*\n(.*?)\n```"
        matches = re.findall(pattern, content, re.DOTALL)
        
        if matches:
            return "\n\n".join(matches)
        
        # If no code blocks, return the whole content
        return content.strip()
