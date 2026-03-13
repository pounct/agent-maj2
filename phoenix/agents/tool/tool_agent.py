"""
Phoenix Agentic System - Tool Agent
===================================

Responsible for:
- External tool execution
- API calls
- File operations
- Web requests
- Calculator operations
"""

from typing import Optional, Dict, Any, List, Callable
import time
import json
import asyncio
import aiohttp
from enum import Enum

from ..core.base import BaseAgent
from ..core.types import AgentType, AgentResponse, Task


class ToolType(str, Enum):
    """Types of tools available."""
    HTTP = "http"
    CALCULATOR = "calculator"
    FILE = "file"
    WEB_SCRAPER = "web_scraper"
    DATABASE = "database"
    CUSTOM = "custom"


class ToolResult:
    """Result from a tool execution."""
    
    def __init__(
        self,
        success: bool,
        data: Any = None,
        error: str = None,
        metadata: Dict[str, Any] = None
    ):
        self.success = success
        self.data = data
        self.error = error
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "metadata": self.metadata
        }


class ToolAgent(BaseAgent):
    """
    Agent responsible for external tool execution.
    
    Capabilities:
    - HTTP requests (GET, POST, PUT, DELETE)
    - Calculator operations
    - File operations
    - Web scraping
    - Custom tool integration
    """
    
    def __init__(
        self,
        gateway_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        default_model: str = "llama3.2:latest",
        allowed_domains: Optional[List[str]] = None,
        request_timeout: float = 30.0
    ):
        super().__init__(
            agent_type=AgentType.TOOL,
            gateway_url=gateway_url,
            api_key=api_key,
            default_model=default_model
        )
        self.allowed_domains = allowed_domains
        self.request_timeout = request_timeout
        
        # Register built-in tools
        self._tools: Dict[str, Callable] = {
            "http_get": self._http_get,
            "http_post": self._http_post,
            "calculator": self._calculator,
            "json_parse": self._json_parse,
            "text_extract": self._text_extract,
        }
    
    def register_tool(self, name: str, handler: Callable) -> None:
        """Register a custom tool."""
        self._tools[name] = handler
    
    async def execute(self, task: Task, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """
        Execute a tool task.
        
        Input data should contain:
        - tool: Name of the tool to use
        - params: Parameters for the tool
        """
        context = context or {}
        
        tool_name = task.input_data.get("tool")
        params = task.input_data.get("params", {})
        
        if not tool_name:
            return self._create_response(
                task=task,
                success=False,
                error="No tool specified"
            )
        
        # Check if tool exists
        if tool_name not in self._tools:
            # Try to find similar tool
            available = list(self._tools.keys())
            return self._create_response(
                task=task,
                success=False,
                error=f"Unknown tool: {tool_name}. Available: {available}"
            )
        
        # Execute tool
        start_time = time.time()
        try:
            result = await self._tools[tool_name](**params)
            latency = (time.time() - start_time) * 1000
            
            if result.success:
                return self._create_response(
                    task=task,
                    success=True,
                    content=str(result.data)[:1000],  # Truncate for readability
                    data={
                        "tool": tool_name,
                        "result": result.to_dict()
                    },
                    latency_ms=latency
                )
            else:
                return self._create_response(
                    task=task,
                    success=False,
                    error=result.error or "Tool execution failed",
                    data={"tool": tool_name},
                    latency_ms=latency,
                    should_retry=True
                )
                
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return self._create_response(
                task=task,
                success=False,
                error=f"Tool error: {str(e)}",
                latency_ms=latency
            )
    
    # =========================================================================
    # Built-in Tools
    # =========================================================================
    
    async def _http_get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, str]] = None
    ) -> ToolResult:
        """HTTP GET request."""
        if self.allowed_domains:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            if domain not in self.allowed_domains:
                return ToolResult(
                    success=False,
                    error=f"Domain {domain} not allowed"
                )
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    headers=headers or {},
                    params=params or {},
                    timeout=aiohttp.ClientTimeout(total=self.request_timeout)
                ) as response:
                    data = await response.text()
                    
                    return ToolResult(
                        success=response.status < 400,
                        data={
                            "status": response.status,
                            "headers": dict(response.headers),
                            "body": data[:10000]  # Limit body size
                        },
                        metadata={"url": url}
                    )
        except asyncio.TimeoutError:
            return ToolResult(success=False, error="Request timeout")
        except Exception as e:
            return ToolResult(success=False, error=str(e))
    
    async def _http_post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        form_data: Optional[Dict[str, str]] = None
    ) -> ToolResult:
        """HTTP POST request."""
        if self.allowed_domains:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            if domain not in self.allowed_domains:
                return ToolResult(
                    success=False,
                    error=f"Domain {domain} not allowed"
                )
        
        try:
            async with aiohttp.ClientSession() as session:
                kwargs = {
                    "headers": headers or {},
                    "timeout": aiohttp.ClientTimeout(total=self.request_timeout)
                }
                if json_data:
                    kwargs["json"] = json_data
                if form_data:
                    kwargs["data"] = form_data
                
                async with session.post(url, **kwargs) as response:
                    data = await response.text()
                    
                    return ToolResult(
                        success=response.status < 400,
                        data={
                            "status": response.status,
                            "headers": dict(response.headers),
                            "body": data[:10000]
                        },
                        metadata={"url": url}
                    )
        except asyncio.TimeoutError:
            return ToolResult(success=False, error="Request timeout")
        except Exception as e:
            return ToolResult(success=False, error=str(e))
    
    async def _calculator(
        self,
        expression: str
    ) -> ToolResult:
        """Safe calculator with basic math operations."""
        import ast
        import operator
        
        # Allowed operators
        operators = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.Pow: operator.pow,
            ast.Mod: operator.mod,
            ast.USub: operator.neg,
        }
        
        def safe_eval(node):
            if isinstance(node, ast.Num):
                return node.n
            elif isinstance(node, ast.Constant):
                if isinstance(node.value, (int, float)):
                    return node.value
            elif isinstance(node, ast.BinOp):
                left = safe_eval(node.left)
                right = safe_eval(node.right)
                op_type = type(node.op)
                if op_type in operators:
                    return operators[op_type](left, right)
            elif isinstance(node, ast.UnaryOp):
                operand = safe_eval(node.operand)
                op_type = type(node.op)
                if op_type in operators:
                    return operators[op_type](operand)
            
            raise ValueError(f"Unsupported operation: {type(node)}")
        
        try:
            tree = ast.parse(expression, mode='eval')
            result = safe_eval(tree.body)
            return ToolResult(
                success=True,
                data={"result": result, "expression": expression}
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Calculation error: {str(e)}")
    
    async def _json_parse(
        self,
        text: str,
        path: Optional[str] = None
    ) -> ToolResult:
        """Parse JSON and optionally extract a path."""
        try:
            data = json.loads(text)
            
            if path:
                # Simple path extraction (e.g., "data.items.0.name")
                parts = path.split(".")
                for part in parts:
                    if part.isdigit():
                        data = data[int(part)]
                    else:
                        data = data[part]
            
            return ToolResult(success=True, data=data)
        except json.JSONDecodeError as e:
            return ToolResult(success=False, error=f"JSON parse error: {str(e)}")
        except (KeyError, IndexError, TypeError) as e:
            return ToolResult(success=False, error=f"Path extraction error: {str(e)}")
    
    async def _text_extract(
        self,
        text: str,
        pattern: str,
        extract_all: bool = False
    ) -> ToolResult:
        """Extract text using regex pattern."""
        import re
        
        try:
            if extract_all:
                matches = re.findall(pattern, text)
                return ToolResult(
                    success=True,
                    data={"matches": matches, "count": len(matches)}
                )
            else:
                match = re.search(pattern, text)
                if match:
                    return ToolResult(
                        success=True,
                        data={"match": match.group(0), "groups": match.groups()}
                    )
                return ToolResult(success=False, error="Pattern not found")
        except re.error as e:
            return ToolResult(success=False, error=f"Regex error: {str(e)}")
    
    # =========================================================================
    # Convenience Methods
    # =========================================================================
    
    async def fetch(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> AgentResponse:
        """Simple fetch interface."""
        task = Task(
            description=f"HTTP {method} {url}",
            agent_type=AgentType.TOOL,
            input_data={
                "tool": f"http_{method.lower()}",
                "params": {"url": url, "headers": headers, **kwargs}
            }
        )
        return await self.execute(task)
    
    async def calculate(self, expression: str) -> AgentResponse:
        """Simple calculator interface."""
        task = Task(
            description=f"Calculate: {expression}",
            agent_type=AgentType.TOOL,
            input_data={
                "tool": "calculator",
                "params": {"expression": expression}
            }
        )
        return await self.execute(task)
