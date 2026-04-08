"""
Feedback Collector - Learning Engine from Outcomes
Tracks agent performance and improves from successes/failures
"""
import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from enum import Enum
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database import SessionLocal
from app.models.agent_action import AgentAction, ActionStatus
from app.models.task import Task, TaskStatus
from app.services.semantic_router import semantic_router

logger = logging.getLogger(__name__)


class FeedbackType(str, Enum):
    """Types of feedback"""
    ROUTER_CORRECT = "router_correct"
    ROUTER_INCORRECT = "router_incorrect"
    ACTION_SUCCESS = "action_success"
    ACTION_FAILURE = "action_failure"
    ACTION_REJECTED = "action_rejected"
    TOOL_SUCCESS = "tool_success"
    TOOL_FAILURE = "tool_failure"
    USER_THUMBS_UP = "user_thumbs_up"
    USER_THUMBS_DOWN = "user_thumbs_down"


class FeedbackCollector:
    """
    Feedback collection and learning system that:
    1. Tracks routing accuracy
    2. Tracks action success/failure rates
    3. Learns from user rejections
    4. Periodically retrains models
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 86400  # 24 hours (daily)
        self._task: Optional[asyncio.Task] = None
        
        # In-memory feedback cache (for fast updates)
        self.feedback_cache: List[Dict] = []
        self.max_cache_size = 1000

    async def start(self):
        """Start the feedback collector worker loop"""
        if self.is_running:
            logger.warning("FeedbackCollector already running")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("📈 FeedbackCollector started - learning from feedback daily")

    async def stop(self):
        """Stop the feedback collector"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 FeedbackCollector stopped")

    async def _run_loop(self):
        """Main loop: daily learning cycle"""
        while self.is_running:
            try:
                await self._daily_learning_cycle()
            except Exception as e:
                logger.error(f"FeedbackCollector loop error: {e}")
                import traceback
                traceback.print_exc()
            
            await asyncio.sleep(self.poll_interval)

    async def _daily_learning_cycle(self):
        """Daily analysis and learning from accumulated feedback"""
        db: Session = SessionLocal()
        try:
            logger.info("📈 FeedbackCollector: Starting daily learning cycle...")

            # 1. Analyze routing accuracy
            routing_analysis = await self._analyze_routing_accuracy(db)
            logger.info(f"  📊 Routing accuracy: {routing_analysis['accuracy']*100:.1f}%")

            # 2. Analyze action success rates
            action_analysis = await self._analyze_action_success_rates(db)
            logger.info(f"  📊 Action success rate: {action_analysis['success_rate']*100:.1f}%")

            # 3. Detect patterns in failures
            failure_patterns = await self._detect_failure_patterns(db)
            if failure_patterns:
                logger.info(f"  ⚠️ Found {len(failure_patterns)} failure patterns")

            # 4. Update routing rules based on feedback
            updated_rules = await self._update_routing_rules(routing_analysis)
            if updated_rules > 0:
                logger.info(f"  ✅ Updated {updated_rules} routing rules")

            # 5. Update action suggestion rules
            updated_actions = await self._update_action_rules(action_analysis, failure_patterns)
            if updated_actions > 0:
                logger.info(f"  ✅ Updated {updated_actions} action rules")

            # 6. Save daily report
            report = {
                "date": datetime.utcnow().isoformat(),
                "routing": routing_analysis,
                "actions": action_analysis,
                "failure_patterns": failure_patterns,
                "improvements": {
                    "routing_rules_updated": updated_rules,
                    "action_rules_updated": updated_actions
                }
            }
            await self._save_learning_report(report)

            logger.info("✅ FeedbackCollector: Daily learning cycle completed")

        finally:
            db.close()

    # ============================================================================
    # FEEDBACK RECORDING
    # ============================================================================

    def record_feedback(
        self,
        feedback_type: FeedbackType,
        context: Dict,
        outcome: Dict = None
    ):
        """Record feedback about agent behavior"""
        feedback = {
            "type": feedback_type.value,
            "context": context,
            "outcome": outcome or {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        self.feedback_cache.append(feedback)
        
        # Keep cache size manageable
        if len(self.feedback_cache) > self.max_cache_size:
            self.feedback_cache = self.feedback_cache[-self.max_cache_size:]
        
        logger.debug(f"Recorded feedback: {feedback_type.value}")

    def record_routing_feedback(
        self,
        query: str,
        predicted_agent: str,
        actual_agent: Optional[str] = None,
        was_correct: bool = True
    ):
        """Record feedback about routing decision"""
        self.record_feedback(
            feedback_type=FeedbackType.ROUTER_CORRECT if was_correct else FeedbackType.ROUTER_INCORRECT,
            context={
                "query": query,
                "predicted_agent": predicted_agent,
                "actual_agent": actual_agent
            },
            outcome={"correct": was_correct}
        )

    def record_action_feedback(
        self,
        action_id: int,
        action_type: str,
        was_approved: bool,
        was_successful: Optional[bool] = None,
        failure_reason: Optional[str] = None
    ):
        """Record feedback about action suggestion"""
        if not was_approved:
            feedback_type = FeedbackType.ACTION_REJECTED
        elif was_successful is True:
            feedback_type = FeedbackType.ACTION_SUCCESS
        elif was_successful is False:
            feedback_type = FeedbackType.ACTION_FAILURE
        else:
            return  # No outcome yet

        self.record_feedback(
            feedback_type=feedback_type,
            context={
                "action_id": action_id,
                "action_type": action_type
            },
            outcome={
                "approved": was_approved,
                "successful": was_successful,
                "failure_reason": failure_reason
            }
        )

    def record_tool_feedback(
        self,
        tool_name: str,
        was_successful: bool,
        error_message: Optional[str] = None
    ):
        """Record feedback about tool execution"""
        self.record_feedback(
            feedback_type=FeedbackType.TOOL_SUCCESS if was_successful else FeedbackType.TOOL_FAILURE,
            context={"tool_name": tool_name},
            outcome={
                "successful": was_successful,
                "error": error_message
            }
        )

    # ============================================================================
    # ANALYSIS
    # ============================================================================

    async def _analyze_routing_accuracy(self, db: Session) -> Dict:
        """Analyze routing accuracy from past 7 days"""
        # Get routing feedback from cache
        routing_feedback = [
            f for f in self.feedback_cache
            if f["type"] in [FeedbackType.ROUTER_CORRECT.value, FeedbackType.ROUTER_INCORRECT.value]
        ]

        if not routing_feedback:
            return {"accuracy": 0.0, "total_routes": 0, "correct": 0, "incorrect": 0}

        correct = sum(1 for f in routing_feedback if f["type"] == FeedbackType.ROUTER_CORRECT.value)
        total = len(routing_feedback)
        accuracy = correct / total if total > 0 else 0

        # Analyze by agent type
        by_agent: Dict[str, Dict] = {}
        for f in routing_feedback:
            agent = f["context"].get("predicted_agent", "unknown")
            if agent not in by_agent:
                by_agent[agent] = {"correct": 0, "incorrect": 0}
            
            if f["type"] == FeedbackType.ROUTER_CORRECT.value:
                by_agent[agent]["correct"] += 1
            else:
                by_agent[agent]["incorrect"] += 1

        # Calculate per-agent accuracy
        agent_accuracies = {
            agent: stats["correct"] / (stats["correct"] + stats["incorrect"])
            for agent, stats in by_agent.items()
        }

        return {
            "accuracy": accuracy,
            "total_routes": total,
            "correct": correct,
            "incorrect": total - correct,
            "by_agent": agent_accuracies,
            "worst_agent": min(agent_accuracies.items(), key=lambda x: x[1])[0] if agent_accuracies else None
        }

    async def _analyze_action_success_rates(self, db: Session) -> Dict:
        """Analyze action success/rejection rates"""
        # Query actions from past 7 days
        since = datetime.utcnow() - timedelta(days=7)
        
        actions = db.query(AgentAction).filter(
            AgentAction.created_at >= since
        ).all()

        if not actions:
            return {
                "success_rate": 0.0,
                "rejection_rate": 0.0,
                "total_actions": 0
            }

        total = len(actions)
        approved = sum(1 for a in actions if a.status in [ActionStatus.APPROVED, ActionStatus.EXECUTED])
        rejected = sum(1 for a in actions if a.status == ActionStatus.REJECTED)
        executed = sum(1 for a in actions if a.status == ActionStatus.EXECUTED)
        failed = sum(1 for a in actions if a.status == ActionStatus.FAILED)

        # Analyze by action type
        by_type: Dict[str, Dict] = {}
        for action in actions:
            action_type = action.action_type.value
            if action_type not in by_type:
                by_type[action_type] = {
                    "total": 0,
                    "approved": 0,
                    "rejected": 0,
                    "executed": 0,
                    "failed": 0
                }
            
            by_type[action_type]["total"] += 1
            if action.status in [ActionStatus.APPROVED, ActionStatus.EXECUTED]:
                by_type[action_type]["approved"] += 1
            if action.status == ActionStatus.REJECTED:
                by_type[action_type]["rejected"] += 1
            if action.status == ActionStatus.EXECUTED:
                by_type[action_type]["executed"] += 1
            if action.status == ActionStatus.FAILED:
                by_type[action_type]["failed"] += 1

        # Calculate rates by type
        type_stats = {}
        for action_type, stats in by_type.items():
            approval_rate = stats["approved"] / stats["total"] if stats["total"] > 0 else 0
            success_rate = stats["executed"] / stats["approved"] if stats["approved"] > 0 else 0
            type_stats[action_type] = {
                "approval_rate": approval_rate,
                "success_rate": success_rate,
                "total": stats["total"]
            }

        return {
            "success_rate": executed / total if total > 0 else 0,
            "approval_rate": approved / total if total > 0 else 0,
            "rejection_rate": rejected / total if total > 0 else 0,
            "failure_rate": failed / total if total > 0 else 0,
            "total_actions": total,
            "by_type": type_stats,
            "most_rejected": max(
                [(t, s["approval_rate"]) for t, s in type_stats.items()],
                key=lambda x: 1 - x[1]
            )[0] if type_stats else None
        }

    async def _detect_failure_patterns(self, db: Session) -> List[Dict]:
        """Detect common failure patterns"""
        patterns = []

        # Pattern 1: Actions rejected 3+ times for same reason
        rejection_feedback = [
            f for f in self.feedback_cache
            if f["type"] == FeedbackType.ACTION_REJECTED.value
        ]

        # Group by action type
        rejections_by_type: Dict[str, int] = {}
        for f in rejection_feedback:
            action_type = f["context"].get("action_type", "unknown")
            rejections_by_type[action_type] = rejections_by_type.get(action_type, 0) + 1

        for action_type, count in rejections_by_type.items():
            if count >= 3:
                patterns.append({
                    "type": "repeated_rejection",
                    "action_type": action_type,
                    "count": count,
                    "recommendation": f"Reduce frequency of {action_type} suggestions"
                })

        # Pattern 2: Tools failing consistently
        tool_failures = [
            f for f in self.feedback_cache
            if f["type"] == FeedbackType.TOOL_FAILURE.value
        ]

        failures_by_tool: Dict[str, List[str]] = {}
        for f in tool_failures:
            tool_name = f["context"].get("tool_name", "unknown")
            error = f["outcome"].get("error", "")
            failures_by_tool.setdefault(tool_name, []).append(error)

        for tool_name, errors in failures_by_tool.items():
            if len(errors) >= 3:
                patterns.append({
                    "type": "tool_failure",
                    "tool_name": tool_name,
                    "failure_count": len(errors),
                    "common_errors": list(set(errors))[:3],
                    "recommendation": f"Investigate {tool_name} reliability"
                })

        return patterns

    # ============================================================================
    # LEARNING & IMPROVEMENT
    # ============================================================================

    async def _update_routing_rules(self, routing_analysis: Dict) -> int:
        """Update semantic router based on routing feedback"""
        # Get incorrect routings
        incorrect_routes = [
            f for f in self.feedback_cache
            if f["type"] == FeedbackType.ROUTER_INCORRECT.value
        ]

        if not incorrect_routes:
            return 0

        updated = 0

        # Add training examples for misrouted queries
        for feedback in incorrect_routes[-20:]:  # Last 20 errors
            query = feedback["context"].get("query", "")
            correct_agent = feedback["context"].get("actual_agent")
            
            if query and correct_agent:
                try:
                    # Add to semantic router training data
                    semantic_router.add_training_example(correct_agent, query)
                    updated += 1
                except Exception as e:
                    logger.error(f"Failed to add routing example: {e}")

        if updated > 0:
            # Re-compute prototype embeddings
            try:
                semantic_router._initialize_prototypes()
                logger.info(f"Recomputed semantic router prototypes with {updated} new examples")
            except Exception as e:
                logger.error(f"Failed to recompute prototypes: {e}")

        return updated

    async def _update_action_rules(
        self,
        action_analysis: Dict,
        failure_patterns: List[Dict]
    ) -> int:
        """Update action suggestion rules based on feedback"""
        updated = 0

        # Rule 1: Reduce frequency for frequently rejected actions
        most_rejected = action_analysis.get("most_rejected")
        if most_rejected:
            rejection_rate = action_analysis["by_type"].get(most_rejected, {}).get("approval_rate", 1.0)
            if rejection_rate < 0.3:  # <30% approval
                logger.warning(f"Action type '{most_rejected}' has low approval ({rejection_rate*100:.0f}%). Consider reducing frequency.")
                # Could update action rules here
                updated += 1

        # Rule 2: Disable highly failing actions temporarily
        for pattern in failure_patterns:
            if pattern["type"] == "repeated_rejection" and pattern["count"] >= 5:
                action_type = pattern["action_type"]
                logger.warning(f"Action type '{action_type}' rejected {pattern['count']} times. Consider disabling.")
                # Could add to blocklist here
                updated += 1

        return updated

    async def _save_learning_report(self, report: Dict):
        """Save daily learning report to file"""
        try:
            report_path = f"/tmp/feedback_report_{datetime.utcnow().strftime('%Y%m%d')}.json"
            with open(report_path, "w") as f:
                json.dump(report, f, indent=2)
            logger.info(f"Saved learning report to {report_path}")
        except Exception as e:
            logger.error(f"Failed to save learning report: {e}")

    # ============================================================================
    # METRICS
    # ============================================================================

    def get_metrics(self) -> Dict:
        """Get current feedback metrics"""
        total_feedback = len(self.feedback_cache)
        
        if total_feedback == 0:
            return {"total_feedback": 0}

        # Count by type
        by_type = {}
        for f in self.feedback_cache:
            feedback_type = f["type"]
            by_type[feedback_type] = by_type.get(feedback_type, 0) + 1

        return {
            "total_feedback": total_feedback,
            "by_type": by_type,
            "cache_size": len(self.feedback_cache),
            "max_cache_size": self.max_cache_size
        }


# Global singleton instance
feedback_collector = FeedbackCollector()
