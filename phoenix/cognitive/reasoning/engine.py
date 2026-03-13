"""
Phoenix Cognitive Layer - Reasoning Engine
=========================================

The Reasoning Engine provides PRE-LLM REASONING.

This is NOT just prompt engineering.
This is STRUCTURED REASONING before calling the LLM.

Key Difference:
- Traditional: Prompt → LLM → Response
- Phoenix: Goal → Reason → Structure → LLM → Validate → Learn

Reasoning Types:
- ANALYSIS: Understand what's being asked
- DECOMPOSITION: Break complex goals into parts
- MAPPING: Map to Generic Objects
- INFERENCE: Infer missing information
- PLANNING: Create execution plan
- VALIDATION: Check results
"""

from enum import Enum
from typing import Optional, Dict, Any, List, Set
from pydantic import BaseModel, Field as PydanticField
from datetime import datetime
import uuid


# =============================================================================
# REASONING TYPES
# =============================================================================

class ReasoningType(str, Enum):
    """Types of reasoning operations."""
    
    # Analysis
    ANALYZE_GOAL = "analyze_goal"          # What is the user asking?
    ANALYZE_CONTEXT = "analyze_context"    # What context is relevant?
    
    # Decomposition
    DECOMPOSE = "decompose"                # Break into sub-goals
    PRIORITIZE = "prioritize"              # Order by importance
    
    # Mapping
    MAP_TO_OBJECTS = "map_to_objects"      # Create Generic Objects
    MAP_TO_RELATIONS = "map_to_relations"  # Create Relations
    
    # Inference
    INFER_MISSING = "infer_missing"        # What's missing?
    INFER_IMPLICIT = "infer_implicit"      # What's implied?
    
    # Planning
    CREATE_PLAN = "create_plan"            # Create execution plan
    ESTIMATE_RESOURCES = "estimate"        # Estimate resources
    
    # Validation
    VALIDATE_RESULT = "validate_result"    # Check correctness
    EVALUATE_QUALITY = "evaluate_quality"  # Evaluate quality


# =============================================================================
# REASONING CONTEXT
# =============================================================================

class ReasoningContext(BaseModel):
    """
    Context for a reasoning operation.
    
    Contains all information needed for reasoning:
    - The goal/question
    - Available data
    - Constraints
    - Previous reasoning results
    """
    
    id: str = PydanticField(default_factory=lambda: f"reason_{uuid.uuid4().hex[:8]}")
    
    # Input
    goal: str = PydanticField(..., description="The goal to reason about")
    input_data: Dict[str, Any] = PydanticField(default_factory=dict)
    
    # Available context
    available_objects: List[str] = PydanticField(
        default_factory=list,
        description="IDs of available Generic Objects"
    )
    available_relations: List[str] = PydanticField(
        default_factory=list,
        description="IDs of available Relations"
    )
    memory_context: Dict[str, Any] = PydanticField(default_factory=dict)
    
    # Constraints
    constraints: Dict[str, Any] = PydanticField(default_factory=dict)
    time_limit_seconds: Optional[float] = PydanticField(default=None)
    budget_limit: Optional[float] = PydanticField(default=None)
    
    # Previous reasoning
    previous_results: Dict[str, Any] = PydanticField(
        default_factory=dict,
        description="Results from previous reasoning steps"
    )
    
    # Metadata
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "goal": "Create a Python function for data validation",
                "input_data": {"language": "python"},
                "constraints": {"max_lines": 50}
            }
        }


# =============================================================================
# REASONING RESULT
# =============================================================================

class ReasoningResult(BaseModel):
    """
    Result of a reasoning operation.
    
    Contains:
    - The reasoning output
    - Confidence
    - Derived objects/relations
    - Next recommended steps
    """
    
    id: str = PydanticField(default_factory=lambda: f"res_{uuid.uuid4().hex[:8]}")
    reasoning_type: ReasoningType = PydanticField(..., description="Type of reasoning performed")
    
    # Output
    conclusion: str = PydanticField(..., description="The reasoning conclusion")
    details: Dict[str, Any] = PydanticField(default_factory=dict, description="Detailed results")
    
    # Confidence
    confidence: float = PydanticField(
        default=1.0, 
        ge=0.0, 
        le=1.0, 
        description="Confidence in this reasoning"
    )
    reasoning_chain: List[str] = PydanticField(
        default_factory=list,
        description="Chain of reasoning steps"
    )
    
    # Derived data
    derived_objects: List[Dict[str, Any]] = PydanticField(
        default_factory=list,
        description="Generic Objects to create"
    )
    derived_relations: List[Dict[str, Any]] = PydanticField(
        default_factory=list,
        description="Relations to create"
    )
    
    # Recommendations
    next_steps: List[str] = PydanticField(
        default_factory=list,
        description="Recommended next reasoning steps"
    )
    estimated_cost: float = PydanticField(default=0.0, description="Estimated execution cost")
    
    # Metadata
    timestamp: datetime = PydanticField(default_factory=datetime.utcnow)
    processing_time_ms: float = PydanticField(default=0.0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "reasoning_type": "decompose",
                "conclusion": "Goal can be decomposed into 3 sub-tasks",
                "details": {
                    "sub_tasks": [
                        "Define validation schema",
                        "Implement validation logic",
                        "Add error handling"
                    ]
                },
                "confidence": 0.9
            }
        }


# =============================================================================
# REASONING ENGINE
# =============================================================================

class ReasoningEngine:
    """
    The Reasoning Engine - PRE-LLM REASONING.
    
    This engine performs structured reasoning BEFORE calling the LLM.
    This reduces token usage and improves response quality.
    
    Key Capabilities:
    - Goal analysis
    - Task decomposition
    - Object mapping
    - Inference
    - Planning
    - Validation
    
    Usage:
        engine = ReasoningEngine()
        
        context = ReasoningContext(
            goal="Create a Python function for data validation"
        )
        
        result = await engine.reason(ReasoningType.ANALYZE_GOAL, context)
    """
    
    def __init__(
        self,
        generic_engine=None,
        relation_engine=None
    ):
        """
        Initialize the Reasoning Engine.
        
        Args:
            generic_engine: GenericEngine for object operations
            relation_engine: RelationEngine for relation operations
        """
        self.generic_engine = generic_engine
        self.relation_engine = relation_engine
        
        # Reasoning patterns
        self._patterns = self._initialize_patterns()
    
    def _initialize_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize reasoning patterns."""
        return {
            "code_generation": {
                "keywords": ["write", "create", "implement", "code", "function", "class"],
                "decomposition": [
                    "Understand requirements",
                    "Design structure",
                    "Implement logic",
                    "Add error handling",
                    "Test and validate"
                ],
                "object_types": ["CodeSnippet", "Test", "Documentation"]
            },
            "analysis": {
                "keywords": ["analyze", "explain", "compare", "evaluate", "review"],
                "decomposition": [
                    "Gather information",
                    "Identify patterns",
                    "Draw conclusions",
                    "Provide recommendations"
                ],
                "object_types": ["Analysis", "Finding", "Recommendation"]
            },
            "problem_solving": {
                "keywords": ["solve", "fix", "debug", "optimize", "improve"],
                "decomposition": [
                    "Identify problem",
                    "Analyze causes",
                    "Generate solutions",
                    "Evaluate options",
                    "Implement solution"
                ],
                "object_types": ["Problem", "Solution", "Outcome"]
            },
            "learning": {
                "keywords": ["learn", "understand", "study", "teach"],
                "decomposition": [
                    "Assess current knowledge",
                    "Identify gaps",
                    "Gather resources",
                    "Practice and apply",
                    "Verify understanding"
                ],
                "object_types": ["Concept", "Resource", "Progress"]
            }
        }
    
    async def reason(
        self,
        reasoning_type: ReasoningType,
        context: ReasoningContext
    ) -> ReasoningResult:
        """
        Perform a reasoning operation.
        
        Args:
            reasoning_type: Type of reasoning to perform
            context: Reasoning context
            
        Returns:
            ReasoningResult with the reasoning output
        """
        start_time = datetime.utcnow()
        
        # Dispatch to appropriate reasoning method
        if reasoning_type == ReasoningType.ANALYZE_GOAL:
            result = await self._analyze_goal(context)
        elif reasoning_type == ReasoningType.ANALYZE_CONTEXT:
            result = await self._analyze_context(context)
        elif reasoning_type == ReasoningType.DECOMPOSE:
            result = await self._decompose(context)
        elif reasoning_type == ReasoningType.MAP_TO_OBJECTS:
            result = await self._map_to_objects(context)
        elif reasoning_type == ReasoningType.MAP_TO_RELATIONS:
            result = await self._map_to_relations(context)
        elif reasoning_type == ReasoningType.INFER_MISSING:
            result = await self._infer_missing(context)
        elif reasoning_type == ReasoningType.CREATE_PLAN:
            result = await self._create_plan(context)
        elif reasoning_type == ReasoningType.VALIDATE_RESULT:
            result = await self._validate_result(context)
        else:
            result = ReasoningResult(
                reasoning_type=reasoning_type,
                conclusion="Unknown reasoning type",
                confidence=0.0
            )
        
        result.processing_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        return result
    
    # =========================================================================
    # ANALYSIS METHODS
    # =========================================================================
    
    async def _analyze_goal(self, context: ReasoningContext) -> ReasoningResult:
        """Analyze the goal to understand what's being asked."""
        goal = context.goal.lower()
        
        # Determine goal type
        goal_type = "general"
        matched_pattern = None
        
        for pattern_name, pattern in self._patterns.items():
            for keyword in pattern["keywords"]:
                if keyword in goal:
                    goal_type = pattern_name
                    matched_pattern = pattern
                    break
            if matched_pattern:
                break
        
        # Extract key entities
        entities = self._extract_entities(context.goal)
        
        # Determine complexity
        complexity = self._estimate_complexity(context.goal)
        
        # Create reasoning result
        result = ReasoningResult(
            reasoning_type=ReasoningType.ANALYZE_GOAL,
            conclusion=f"Goal is a {goal_type} task with {complexity} complexity",
            details={
                "goal_type": goal_type,
                "complexity": complexity,
                "entities": entities,
                "pattern": matched_pattern["decomposition"] if matched_pattern else None
            },
            confidence=0.85 if matched_pattern else 0.6,
            reasoning_chain=[
                f"Analyzed goal: '{context.goal[:100]}...'",
                f"Detected goal type: {goal_type}",
                f"Extracted {len(entities)} entities",
                f"Estimated complexity: {complexity}"
            ]
        )
        
        # Add next steps
        if matched_pattern:
            result.next_steps = ["decompose"]
        
        return result
    
    async def _analyze_context(self, context: ReasoningContext) -> ReasoningResult:
        """Analyze available context for relevance."""
        relevant = {}
        irrelevant = []
        
        # Check memory context
        if context.memory_context:
            for key, value in context.memory_context.items():
                relevance = self._estimate_relevance(
                    str(value),
                    context.goal
                )
                if relevance > 0.5:
                    relevant[key] = value
                else:
                    irrelevant.append(key)
        
        # Check available objects
        relevant_objects = []
        if self.generic_engine:
            for obj_id in context.available_objects:
                obj = self.generic_engine.get_object(obj_id)
                if obj:
                    relevance = self._estimate_relevance(
                        obj.to_search_text(),
                        context.goal
                    )
                    if relevance > 0.5:
                        relevant_objects.append(obj_id)
        
        return ReasoningResult(
            reasoning_type=ReasoningType.ANALYZE_CONTEXT,
            conclusion=f"Found {len(relevant)} relevant context items",
            details={
                "relevant": relevant,
                "irrelevant": irrelevant,
                "relevant_objects": relevant_objects
            },
            confidence=0.8,
            next_steps=["decompose"] if relevant else ["request_context"]
        )
    
    # =========================================================================
    # DECOMPOSITION METHODS
    # =========================================================================
    
    async def _decompose(self, context: ReasoningContext) -> ReasoningResult:
        """Decompose a goal into sub-goals."""
        # Get analysis results
        analysis = context.previous_results.get("analyze_goal", {})
        goal_type = analysis.get("details", {}).get("goal_type", "general")
        
        # Get decomposition pattern
        pattern = self._patterns.get(goal_type, self._patterns["problem_solving"])
        decomposition = pattern["decomposition"].copy()
        
        # Customize based on context
        if context.constraints:
            if context.constraints.get("time_constraint"):
                decomposition = [d for d in decomposition if "test" not in d.lower()]
            if context.constraints.get("comprehensive"):
                decomposition.append("Document results")
        
        # Create sub-goal objects
        sub_goals = []
        for i, step in enumerate(decomposition):
            sub_goals.append({
                "order": i,
                "description": step,
                "status": "pending",
                "dependencies": [f"subgoal_{i-1}"] if i > 0 else []
            })
        
        return ReasoningResult(
            reasoning_type=ReasoningType.DECOMPOSE,
            conclusion=f"Decomposed into {len(sub_goals)} sub-goals",
            details={
                "sub_goals": sub_goals,
                "goal_type": goal_type,
                "decomposition_pattern": decomposition
            },
            derived_objects=[
                {
                    "type": "SubGoal",
                    "fields": sg
                }
                for sg in sub_goals
            ],
            confidence=0.85,
            next_steps=["map_to_objects", "create_plan"]
        )
    
    # =========================================================================
    # MAPPING METHODS
    # =========================================================================
    
    async def _map_to_objects(self, context: ReasoningContext) -> ReasoningResult:
        """Map goal elements to Generic Objects."""
        # Get decomposition
        decomposition = context.previous_results.get("decompose", {})
        sub_goals = decomposition.get("details", {}).get("sub_goals", [])
        
        # Determine object types needed
        analysis = context.previous_results.get("analyze_goal", {})
        goal_type = analysis.get("details", {}).get("goal_type", "general")
        pattern = self._patterns.get(goal_type, {})
        object_types = pattern.get("object_types", ["Entity"])
        
        # Create object definitions
        objects = []
        for i, sg in enumerate(sub_goals):
            obj_type = object_types[i % len(object_types)] if object_types else "Entity"
            objects.append({
                "type": obj_type,
                "fields": {
                    "description": sg["description"],
                    "order": sg["order"],
                    "status": "pending"
                }
            })
        
        # Create main goal object
        objects.insert(0, {
            "type": "Goal",
            "fields": {
                "description": context.goal,
                "goal_type": goal_type,
                "status": "in_progress"
            }
        })
        
        return ReasoningResult(
            reasoning_type=ReasoningType.MAP_TO_OBJECTS,
            conclusion=f"Created {len(objects)} Generic Objects",
            details={
                "object_types": object_types,
                "object_count": len(objects)
            },
            derived_objects=objects,
            confidence=0.9,
            next_steps=["map_to_relations"]
        )
    
    async def _map_to_relations(self, context: ReasoningContext) -> ReasoningResult:
        """Map relationships between objects."""
        objects = context.previous_results.get("map_to_objects", {}).get("derived_objects", [])
        
        relations = []
        
        # Create parent-child relations
        if len(objects) > 1:
            main_obj = objects[0]
            for i, obj in enumerate(objects[1:], 1):
                relations.append({
                    "source_type": "Goal",
                    "target_type": obj["type"],
                    "relation_type": "contains",
                    "context": {"order": i}
                })
        
        # Create dependency relations
        for i, obj in enumerate(objects[1:], 1):
            if i > 1:
                relations.append({
                    "source_type": obj["type"],
                    "target_type": objects[i-1]["type"],
                    "relation_type": "depends_on",
                    "context": {"sequence": True}
                })
        
        return ReasoningResult(
            reasoning_type=ReasoningType.MAP_TO_RELATIONS,
            conclusion=f"Created {len(relations)} Relations",
            details={
                "relation_types": list(set(r["relation_type"] for r in relations)),
                "relation_count": len(relations)
            },
            derived_relations=relations,
            confidence=0.85,
            next_steps=["create_plan"]
        )
    
    # =========================================================================
    # INFERENCE METHODS
    # =========================================================================
    
    async def _infer_missing(self, context: ReasoningContext) -> ReasoningResult:
        """Infer missing information."""
        missing = []
        inferred = []
        
        # Check for missing entities
        analysis = context.previous_results.get("analyze_goal", {})
        entities = analysis.get("details", {}).get("entities", [])
        
        for entity in entities:
            if entity not in context.input_data:
                missing.append(entity)
                # Try to infer
                inferred_value = self._infer_entity_value(entity, context)
                if inferred_value:
                    inferred.append({
                        "entity": entity,
                        "inferred_value": inferred_value,
                        "confidence": 0.6
                    })
        
        return ReasoningResult(
            reasoning_type=ReasoningType.INFER_MISSING,
            conclusion=f"Found {len(missing)} missing, inferred {len(inferred)}",
            details={
                "missing": missing,
                "inferred": inferred
            },
            confidence=0.7,
            next_steps=["request_input"] if len(missing) > len(inferred) else ["create_plan"]
        )
    
    # =========================================================================
    # PLANNING METHODS
    # =========================================================================
    
    async def _create_plan(self, context: ReasoningContext) -> ReasoningResult:
        """Create execution plan."""
        # Gather all previous results
        objects = context.previous_results.get("map_to_objects", {}).get("derived_objects", [])
        relations = context.previous_results.get("map_to_relations", {}).get("derived_relations", [])
        decomposition = context.previous_results.get("decompose", {}).get("details", {}).get("sub_goals", [])
        
        # Create execution steps
        steps = []
        
        # Step 1: Initialize context
        steps.append({
            "step": 0,
            "action": "initialize",
            "description": "Initialize execution context",
            "estimated_cost": 0.0
        })
        
        # Step 2-N: Execute sub-goals
        for i, sg in enumerate(decomposition, 1):
            step = {
                "step": i,
                "action": "execute",
                "description": sg["description"],
                "dependencies": sg.get("dependencies", []),
                "estimated_cost": 0.01
            }
            steps.append(step)
        
        # Final step: Verify
        steps.append({
            "step": len(steps),
            "action": "verify",
            "description": "Verify and validate results",
            "dependencies": [f"step_{len(steps)-1}"],
            "estimated_cost": 0.005
        })
        
        # Calculate total cost
        total_cost = sum(s.get("estimated_cost", 0) for s in steps)
        
        return ReasoningResult(
            reasoning_type=ReasoningType.CREATE_PLAN,
            conclusion=f"Created plan with {len(steps)} steps",
            details={
                "steps": steps,
                "total_estimated_cost": total_cost,
                "object_count": len(objects),
                "relation_count": len(relations)
            },
            estimated_cost=total_cost,
            confidence=0.9,
            next_steps=["execute"]
        )
    
    # =========================================================================
    # VALIDATION METHODS
    # =========================================================================
    
    async def _validate_result(self, context: ReasoningContext) -> ReasoningResult:
        """Validate execution results."""
        result_data = context.input_data.get("result", {})
        quality_score = 0.0
        issues = []
        
        # Check completeness
        if result_data.get("content"):
            quality_score += 0.3
        else:
            issues.append("No content generated")
        
        # Check relevance
        if result_data.get("content"):
            relevance = self._estimate_relevance(
                str(result_data["content"]),
                context.goal
            )
            quality_score += relevance * 0.4
            if relevance < 0.5:
                issues.append(f"Low relevance: {relevance:.2f}")
        
        # Check constraints
        if context.constraints:
            for constraint, value in context.constraints.items():
                if not self._check_constraint(result_data, constraint, value):
                    issues.append(f"Constraint '{constraint}' not satisfied")
                else:
                    quality_score += 0.1
        
        # Normalize
        quality_score = min(1.0, quality_score)
        
        return ReasoningResult(
            reasoning_type=ReasoningType.VALIDATE_RESULT,
            conclusion=f"Validation {'passed' if quality_score > 0.6 else 'failed'}",
            details={
                "quality_score": quality_score,
                "issues": issues,
                "passed": quality_score > 0.6
            },
            confidence=0.85,
            next_steps=["learn"] if quality_score > 0.6 else ["retry"]
        )
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract entities from text."""
        import re
        
        # Simple entity extraction
        entities = []
        
        # Capitalized words
        entities.extend(re.findall(r'\b[A-Z][a-z]+\b', text))
        
        # Quoted strings
        entities.extend(re.findall(r'"([^"]+)"', text))
        entities.extend(re.findall(r"'([^']+)'", text))
        
        # Technical terms
        entities.extend(re.findall(r'\b\w+_\w+\b', text))  # snake_case
        entities.extend(re.findall(r'\b\w+\.\w+\b', text))  # dotted.names
        
        return list(set(entities))
    
    def _estimate_complexity(self, text: str) -> str:
        """Estimate goal complexity."""
        words = len(text.split())
        sentences = len(text.split('.'))
        
        if words < 20 and sentences <= 1:
            return "simple"
        elif words < 100 and sentences <= 3:
            return "moderate"
        else:
            return "complex"
    
    def _estimate_relevance(self, text: str, goal: str) -> float:
        """Estimate relevance of text to goal."""
        text_words = set(text.lower().split())
        goal_words = set(goal.lower().split())
        
        if not goal_words:
            return 0.0
        
        overlap = len(text_words & goal_words)
        return overlap / len(goal_words)
    
    def _infer_entity_value(self, entity: str, context: ReasoningContext) -> Optional[Any]:
        """Infer a value for a missing entity."""
        # Check memory context
        if context.memory_context:
            for key, value in context.memory_context.items():
                if entity.lower() in key.lower():
                    return value
        
        # Check previous results
        for result_type, result in context.previous_results.items():
            if isinstance(result, dict):
                details = result.get("details", {})
                if entity.lower() in str(details).lower():
                    return details
        
        return None
    
    def _check_constraint(self, result: Dict[str, Any], constraint: str, value: Any) -> bool:
        """Check if a constraint is satisfied."""
        content = result.get("content", "")
        
        if constraint == "max_length":
            return len(content) <= value
        elif constraint == "min_length":
            return len(content) >= value
        elif constraint == "contains":
            return value in content
        elif constraint == "format":
            import re
            return bool(re.match(value, content))
        
        return True  # Unknown constraint, assume passed
