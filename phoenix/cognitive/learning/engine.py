"""
Phoenix Cognitive Layer - Learning Engine
========================================

The Learning Engine provides POST-EXECUTION LEARNING.

This is NOT just logging.
This is SELF-IMPROVEMENT through:
- Success pattern learning
- Failure analysis
- Knowledge extraction
- Relation strengthening
- Confidence adjustment
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field as PydanticField
from datetime import datetime
import uuid


class LearningType(str, Enum):
    """Types of learning operations."""
    SUCCESS = "success"
    FAILURE = "failure"
    PATTERN = "pattern"
    FEEDBACK = "feedback"
    ADAPTATION = "adaptation"
    REINFORCEMENT = "reinforcement"


class LearningResult(BaseModel):
    """Result of a learning operation."""
    
    id: str = PydanticField(default_factory=lambda: f"learn_{uuid.uuid4().hex[:8]}")
    learning_type: LearningType = PydanticField(..., description="Type of learning")
    
    insight: str = PydanticField(..., description="Key insight learned")
    details: Dict[str, Any] = PydanticField(default_factory=dict)
    
    objects_to_create: List[Dict[str, Any]] = PydanticField(default_factory=list)
    objects_to_update: List[Dict[str, Any]] = PydanticField(default_factory=list)
    relations_to_create: List[Dict[str, Any]] = PydanticField(default_factory=list)
    
    confidence_changes: Dict[str, float] = PydanticField(default_factory=dict)
    improvement_score: float = PydanticField(default=0.0)
    
    timestamp: datetime = PydanticField(default_factory=datetime.utcnow)
    processing_time_ms: float = PydanticField(default=0.0)


class FeedbackLoop(BaseModel):
    """A feedback loop for continuous improvement."""
    
    id: str = PydanticField(default_factory=lambda: f"loop_{uuid.uuid4().hex[:8]}")
    
    goal: str = PydanticField(..., description="Original goal")
    context: Dict[str, Any] = PydanticField(default_factory=dict)
    plan: Dict[str, Any] = PydanticField(default_factory=dict)
    
    result: Dict[str, Any] = PydanticField(default_factory=dict)
    success: bool = PydanticField(default=False)
    
    user_feedback: Optional[str] = PydanticField(default=None)
    user_rating: Optional[float] = PydanticField(default=None)
    
    lessons_learned: List[str] = PydanticField(default_factory=list)
    patterns_identified: List[str] = PydanticField(default_factory=list)
    
    created_at: datetime = PydanticField(default_factory=datetime.utcnow)
    
    def to_learning_input(self) -> Dict[str, Any]:
        """Convert to input for LearningEngine."""
        return {
            "goal": self.goal,
            "context": self.context,
            "plan": self.plan,
            "result": self.result,
            "success": self.success,
            "user_feedback": self.user_feedback,
            "user_rating": self.user_rating
        }


class LearningEngine:
    """
    The Learning Engine - POST-EXECUTION LEARNING.
    
    Enables self-improvement through:
    1. Success Learning - What worked?
    2. Failure Learning - What went wrong?
    3. Pattern Learning - Recurring patterns
    4. Feedback Learning - User input
    5. Reinforcement - Strengthen/weaken knowledge
    """
    
    def __init__(self, generic_engine=None, relation_engine=None):
        self.generic_engine = generic_engine
        self.relation_engine = relation_engine
        
        # Learning history
        self._learning_history: List[LearningResult] = []
        
        # Pattern tracking
        self._success_patterns: Dict[str, int] = {}
        self._failure_patterns: Dict[str, int] = {}
        
        # Strategy effectiveness
        self._strategy_effectiveness: Dict[str, List[float]] = {}
    
    async def learn(
        self,
        learning_type: LearningType,
        data: Dict[str, Any]
    ) -> LearningResult:
        """Perform a learning operation."""
        start_time = datetime.utcnow()
        
        if learning_type == LearningType.SUCCESS:
            result = await self._learn_from_success(data)
        elif learning_type == LearningType.FAILURE:
            result = await self._learn_from_failure(data)
        elif learning_type == LearningType.PATTERN:
            result = await self._learn_pattern(data)
        elif learning_type == LearningType.FEEDBACK:
            result = await self._learn_from_feedback(data)
        elif learning_type == LearningType.REINFORCEMENT:
            result = await self._reinforce(data)
        else:
            result = LearningResult(
                learning_type=learning_type,
                insight="Unknown learning type"
            )
        
        result.processing_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        self._learning_history.append(result)
        
        return result
    
    async def _learn_from_success(self, data: Dict[str, Any]) -> LearningResult:
        """Learn from successful execution."""
        goal = data.get("goal", "")
        plan = data.get("plan", {})
        result = data.get("result", {})
        
        # Classify goal type
        goal_type = self._classify_goal(goal)
        
        # Record success pattern
        pattern_key = f"{goal_type}:success"
        self._success_patterns[pattern_key] = self._success_patterns.get(pattern_key, 0) + 1
        
        # Track strategy effectiveness
        strategy = plan.get("strategy", "default")
        if strategy not in self._strategy_effectiveness:
            self._strategy_effectiveness[strategy] = []
        self._strategy_effectiveness[strategy].append(1.0)
        
        # Extract knowledge
        objects_to_create = []
        
        # Create success record
        objects_to_create.append({
            "type": "SuccessRecord",
            "fields": {
                "goal": goal[:200],
                "goal_type": goal_type,
                "strategy": strategy,
                "result_summary": str(result.get("output", ""))[:500]
            }
        })
        
        return LearningResult(
            learning_type=LearningType.SUCCESS,
            insight=f"Success pattern recorded for {goal_type}",
            details={
                "goal_type": goal_type,
                "strategy": strategy,
                "pattern_count": self._success_patterns[pattern_key]
            },
            objects_to_create=objects_to_create,
            improvement_score=0.1
        )
    
    async def _learn_from_failure(self, data: Dict[str, Any]) -> LearningResult:
        """Learn from failure."""
        goal = data.get("goal", "")
        error = data.get("error", "Unknown error")
        plan = data.get("plan", {})
        
        goal_type = self._classify_goal(goal)
        failure_type = self._classify_failure(error)
        
        # Record failure pattern
        pattern_key = f"{goal_type}:{failure_type}"
        self._failure_patterns[pattern_key] = self._failure_patterns.get(pattern_key, 0) + 1
        
        # Track strategy ineffectiveness
        strategy = plan.get("strategy", "default")
        if strategy not in self._strategy_effectiveness:
            self._strategy_effectiveness[strategy] = []
        self._strategy_effectiveness[strategy].append(0.0)
        
        # Suggest fix
        suggested_fix = self._suggest_fix(failure_type, data)
        
        return LearningResult(
            learning_type=LearningType.FAILURE,
            insight=f"Failure pattern recorded: {failure_type}",
            details={
                "goal_type": goal_type,
                "failure_type": failure_type,
                "error": str(error)[:200],
                "suggested_fix": suggested_fix
            },
            improvement_score=-0.05
        )
    
    async def _learn_pattern(self, data: Dict[str, Any]) -> LearningResult:
        """Learn a recurring pattern."""
        pattern_name = data.get("pattern_name", "unknown")
        pattern_data = data.get("pattern_data", {})
        occurrences = data.get("occurrences", 1)
        
        return LearningResult(
            learning_type=LearningType.PATTERN,
            insight=f"Pattern '{pattern_name}' recognized",
            details={
                "pattern_name": pattern_name,
                "occurrences": occurrences,
                "pattern_data": pattern_data
            },
            objects_to_create=[{
                "type": "Pattern",
                "fields": {
                    "name": pattern_name,
                    "data": pattern_data,
                    "occurrences": occurrences
                }
            }],
            improvement_score=0.05
        )
    
    async def _learn_from_feedback(self, data: Dict[str, Any]) -> LearningResult:
        """Learn from user feedback."""
        feedback = data.get("user_feedback", "")
        rating = data.get("user_rating", 0.5)
        goal = data.get("goal", "")
        
        sentiment = self._analyze_sentiment(feedback)
        preferences = self._extract_preferences(feedback)
        
        objects_to_create = []
        
        # Store feedback
        objects_to_create.append({
            "type": "Feedback",
            "fields": {
                "goal": goal[:200],
                "feedback": feedback,
                "rating": rating,
                "sentiment": sentiment,
                "preferences": preferences
            }
        })
        
        return LearningResult(
            learning_type=LearningType.FEEDBACK,
            insight=f"Feedback processed: {sentiment} sentiment, rating {rating}",
            details={
                "sentiment": sentiment,
                "rating": rating,
                "preferences": preferences
            },
            objects_to_create=objects_to_create,
            improvement_score=abs(rating - 0.5) * 0.1
        )
    
    async def _reinforce(self, data: Dict[str, Any]) -> LearningResult:
        """Reinforce or weaken knowledge."""
        object_id = data.get("object_id")
        reinforcement_type = data.get("reinforcement_type", "positive")
        strength = data.get("strength", 0.1)
        
        confidence_changes = {}
        insights = []
        
        if self.generic_engine:
            obj = self.generic_engine.get_object(object_id)
            if obj:
                current_confidence = obj.confidence
                
                if reinforcement_type == "positive":
                    new_confidence = min(1.0, current_confidence + strength)
                    insights.append(f"Reinforced: {current_confidence:.2f} -> {new_confidence:.2f}")
                else:
                    new_confidence = max(0.0, current_confidence - strength)
                    insights.append(f"Weakened: {current_confidence:.2f} -> {new_confidence:.2f}")
                
                confidence_changes[object_id] = new_confidence
        
        return LearningResult(
            learning_type=LearningType.REINFORCEMENT,
            insight="; ".join(insights) if insights else "No reinforcement applied",
            details={
                "object_id": object_id,
                "reinforcement_type": reinforcement_type,
                "strength": strength
            },
            confidence_changes=confidence_changes,
            improvement_score=strength * 0.5
        )
    
    def _classify_goal(self, goal: str) -> str:
        """Classify goal type."""
        goal_lower = goal.lower()
        
        if any(w in goal_lower for w in ["write", "create", "implement", "code", "function"]):
            return "code_generation"
        elif any(w in goal_lower for w in ["analyze", "explain", "compare"]):
            return "analysis"
        elif any(w in goal_lower for w in ["solve", "fix", "debug"]):
            return "problem_solving"
        else:
            return "general"
    
    def _classify_failure(self, error: str) -> str:
        """Classify failure type."""
        error_lower = str(error).lower()
        
        if "timeout" in error_lower:
            return "timeout"
        elif "budget" in error_lower:
            return "budget_exceeded"
        elif "validation" in error_lower:
            return "validation_failed"
        elif "provider" in error_lower:
            return "provider_error"
        else:
            return "unknown"
    
    def _suggest_fix(self, failure_type: str, data: Dict[str, Any]) -> str:
        """Suggest a fix for a failure."""
        suggestions = {
            "timeout": "Reduce task complexity or increase timeout",
            "budget_exceeded": "Simplify task or increase budget",
            "validation_failed": "Review output constraints",
            "provider_error": "Check provider availability"
        }
        return suggestions.get(failure_type, "Review execution logs")
    
    def _analyze_sentiment(self, text: str) -> str:
        """Analyze sentiment."""
        if not text:
            return "neutral"
        
        text_lower = text.lower()
        positive = ["good", "great", "excellent", "perfect", "helpful"]
        negative = ["bad", "poor", "wrong", "incorrect", "unhelpful"]
        
        pos_count = sum(1 for w in positive if w in text_lower)
        neg_count = sum(1 for w in negative if w in text_lower)
        
        if pos_count > neg_count:
            return "positive"
        elif neg_count > pos_count:
            return "negative"
        return "neutral"
    
    def _extract_preferences(self, feedback: str) -> List[str]:
        """Extract preferences from feedback."""
        import re
        
        preferences = []
        patterns = re.findall(r'prefer[s]? (.+?)(?:\.|,|but)', feedback.lower())
        preferences.extend(patterns)
        
        return [p.strip() for p in preferences if p.strip()]
    
    def get_learning_stats(self) -> Dict[str, Any]:
        """Get learning statistics."""
        return {
            "total_learning_events": len(self._learning_history),
            "success_patterns": dict(list(self._success_patterns.items())[:5]),
            "failure_patterns": dict(list(self._failure_patterns.items())[:5])
        }
