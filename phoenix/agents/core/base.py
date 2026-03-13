"""
Phoenix Agentic System - Base Agent
===================================

Abstract base class for all Phoenix agents.

All specialized agents inherit from this class and implement
the execute() method.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import time
import asyncio

from .types import AgentType, AgentResponse, Task, TaskStatus


class BaseAgent(ABC):
    """
    Abstract base class for all Phoenix agents.
    
    Provides:
    - Common initialization
    - Gateway connection
    - Budget tracking
    - Error handling
    - Logging
    """
    
    def __init__(
        self,
        agent_type: AgentType,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        default_model: str = "llama3.2:latest",
        default_budget: float = 1.0
    ):
        """
        Initialize the base agent.
        
        Args:
            agent_type: Type of this agent
            gateway_url: URL of the Phoenix LLM Gateway
            api_key: API key for authentication
            default_model: Default model to use
            default_budget: Default budget limit per task
        """
        self.agent_type = agent_type
        self.gateway_url = gateway_url.rstrip("/")
        self.api_key = api_key
        self.default_model = default_model
        self.default_budget = default_budget
        
        # Statistics
        self._total_requests = 0
        self._total_cost = 0.0
        self._total_errors = 0
    
    @abstractmethod
    async def execute(self, task: Task, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        Execute a task. Must be implemented by subclasses.
        
        Args:
            task: The task to execute
            context: Additional context for execution
            
        Returns:
            AgentResponse with results
        """
        pass
    
    async def call_gateway(
        self,
        prompt: str,
        model: Optional[str] = None,
        timeout: float = 30.0
    ) -> Dict[str, Any]:
        """
        Call the Phoenix LLM Gateway.
        
        Args:
            prompt: The prompt to send
            model: Model to use (defaults to self.default_model)
            timeout: Request timeout in seconds
            
        Returns:
            Gateway response dict
        """
        import aiohttp
        
        model = model or self.default_model
        url = f"{self.gateway_url}/v1/generate"
        
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        
        payload = {
            "prompt": prompt,
            "model": model,
            "use_cache": True
        }
        
        start_time = time.time()
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=timeout)
                ) as response:
                    data = await response.json()
                    
                    if response.status != 200:
                        error_msg = data.get("error", {}).get("message", "Unknown error")
                        return {
                            "success": False,
                            "error": error_msg,
                            "status_code": response.status
                        }
                    
                    latency = (time.time() - start_time) * 1000
                    
                    self._total_requests += 1
                    self._total_cost += data.get("cost", 0.0)
                    
                    return {
                        "success": True,
                        "content": data.get("response"),
                        "model": data.get("model"),
                        "provider": data.get("provider"),
                        "latency_ms": latency,
                        "cached": data.get("cached", False),
                        "request_id": data.get("request_id")
                    }
                    
        except asyncio.TimeoutError:
            self._total_errors += 1
            return {
                "success": False,
                "error": "Request timeout",
                "should_retry": True
            }
        except aiohttp.ClientError as e:
            self._total_errors += 1
            return {
                "success": False,
                "error": f"Connection error: {str(e)}",
                "should_retry": True
            }
        except Exception as e:
            self._total_errors += 1
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}",
                "should_retry": False
            }
    
    async def execute_with_retry(
        self,
        task: Task,
        context: Optional[Dict[str, Any]] = None,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ) -> AgentResponse:
        """
        Execute a task with automatic retry on failure.
        
        Args:
            task: The task to execute
            context: Additional context
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            AgentResponse
        """
        last_response = None
        
        for attempt in range(max_retries + 1):
            response = await self.execute(task, context)
            
            if response.success:
                return response
            
            last_response = response
            
            # Don't retry if not recommended
            if not response.should_retry:
                break
            
            # Wait before retry
            if attempt < max_retries:
                await asyncio.sleep(retry_delay * (attempt + 1))
                task.increment_retry()
        
        return last_response or AgentResponse(
            agent_type=self.agent_type,
            task_id=task.id,
            success=False,
            error="Max retries exceeded"
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            "agent_type": self.agent_type.value,
            "total_requests": self._total_requests,
            "total_cost": self._total_cost,
            "total_errors": self._total_errors,
            "error_rate": self._total_errors / max(1, self._total_requests)
        }
    
    def _create_response(
        self,
        task: Task,
        success: bool,
        content: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        model_used: Optional[str] = None,
        provider: Optional[str] = None,
        latency_ms: float = 0.0,
        cost: float = 0.0,
        tokens_used: Optional[Dict[str, int]] = None,
        should_retry: bool = False,
        memory_keys: Optional[List[str]] = None
    ) -> AgentResponse:
        """
        Helper to create standardized AgentResponse.
        """
        return AgentResponse(
            agent_type=self.agent_type,
            task_id=task.id,
            success=success,
            content=content,
            data=data or {},
            model_used=model_used,
            provider=provider,
            latency_ms=latency_ms,
            cost=cost,
            tokens_used=tokens_used or {},
            error=error,
            should_retry=should_retry,
            memory_keys=memory_keys or []
        )
