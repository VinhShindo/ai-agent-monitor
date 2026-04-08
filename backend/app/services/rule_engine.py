"""
Rule Engine
Handles automation rules evaluation and execution
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import json
import logging

from app.models.automation_rule import AutomationRule, RuleLog, RuleType, TriggerType, RuleMode
from app.services.action_service import ActionService
from app.models.agent_action import ActionType

logger = logging.getLogger(__name__)


class RuleEngine:
    """Engine for evaluating and executing automation rules"""

    def __init__(self, db: Session):
        self.db = db
        self.action_service = ActionService(db)

    def create_rule(
        self,
        owner_id: int,
        name: str,
        trigger_type: TriggerType,
        trigger_condition: Dict,
        action_type: ActionType,
        action_config: Dict,
        rule_type: RuleType = RuleType.PERSONAL_RULE,
        requires_approval: bool = True,
        mode: RuleMode = RuleMode.ASSISTED,
        is_active: bool = True,
        max_runs_per_day: int = 10,
    ) -> AutomationRule:
        """Create a new automation rule"""
        rule = AutomationRule(
            owner_id=owner_id,
            name=name,
            rule_type=rule_type,
            trigger_type=trigger_type,
            trigger_condition=trigger_condition,
            action_type=action_type,
            action_config=action_config,
            requires_approval=requires_approval,
            mode=mode,
            is_active=is_active,
            max_runs_per_day=max_runs_per_day,
        )
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def get_rule(self, rule_id: int) -> Optional[AutomationRule]:
        """Get a rule by ID"""
        return self.db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()

    def get_user_rules(
        self,
        user_id: int,
        rule_type: Optional[RuleType] = None,
        is_active: Optional[bool] = None,
    ) -> List[AutomationRule]:
        """Get rules for a user"""
        query = self.db.query(AutomationRule).filter(AutomationRule.owner_id == user_id)

        if rule_type:
            query = query.filter(AutomationRule.rule_type == rule_type)

        if is_active is not None:
            query = query.filter(AutomationRule.is_active == is_active)

        return query.all()

    def evaluate_event(
        self,
        trigger_type: TriggerType,
        event_data: Dict,
        user_id: int = None,
    ) -> List[Dict]:
        """
        Evaluate an event against active rules and execute matching ones
        Returns list of results
        """
        # Find potential matching rules
        query = self.db.query(AutomationRule).filter(
            AutomationRule.is_active == True,
            AutomationRule.trigger_type == trigger_type,
        )

        if user_id:
            query = query.filter(AutomationRule.owner_id == user_id)

        rules = query.all()
        results = []

        for rule in rules:
            try:
                # Check limits
                can_run, reason = rule.can_run()
                if not can_run:
                    logger.info(f"Rule {rule.id} skipped: {reason}")
                    continue

                # Check conditions
                if self._check_conditions(rule.trigger_condition, event_data):
                    logger.info(f"Rule {rule.id} matches event")
                    result = self._execute_rule(rule, event_data)
                    results.append(result)
            except Exception as e:
                logger.error(f"Error evaluating rule {rule.id}: {e}")
                results.append({"rule_id": rule.id, "status": "error", "error": str(e)})

        return results

    def _check_conditions(self, conditions: Dict, data: Dict) -> bool:
        """
        Check if data matches conditions
        Simple implementation: checks if all key-values in conditions exist in data
        Can be extended for complex operators
        """
        # Base case: empty condition matches everything
        if not conditions:
            return True

        # Support 'operator' based conditions in future
        # For now, exact match or simple comparison
        for key, expected_val in conditions.items():
            if key not in data:
                return False
            
            actual_val = data[key]
            
            # Simple equality check for now
            # Could be extended to support {"operator": ">", "value": 10}
            if isinstance(expected_val, dict) and "operator" in expected_val:
                op = expected_val["operator"]
                val = expected_val["value"]
                if op == ">" and not (actual_val > val): return False
                if op == "<" and not (actual_val < val): return False
                if op == ">=" and not (actual_val >= val): return False
                if op == "<=" and not (actual_val <= val): return False
                if op == "!=" and not (actual_val != val): return False
            elif actual_val != expected_val:
                return False

        return True

    def _execute_rule(self, rule: AutomationRule, event_data: Dict) -> Dict:
        """Execute the action defined in the rule"""
        log = RuleLog(
            rule_id=rule.id,
            trigger_event=event_data,
            created_at=datetime.utcnow(),
        )
        self.db.add(log)
        
        try:
            # Prepare action payload (merge config with event data)
            payload = rule.action_config.copy()
            # Simple variable substitution could go here
            
            # Create the action through ActionService
            action = self.action_service.create_action(
                user_id=rule.owner_id,
                action_type=rule.action_type,
                title=f"Auto: {rule.name}",
                payload=payload,
                description=f"Triggered by rule {rule.name}",
                requires_approval=rule.requires_approval or rule.mode != RuleMode.AUTOPILOT,
            )
            
            # Determine result status
            if action.status == "executed":
                result_status = "success"
                rule.record_run(success=True)
            elif action.status == "pending":
                result_status = "pending_approval"
            else:
                result_status = "initiated"

            log.action_taken = {"action_id": action.id, "type": action.action_type.value}
            log.result = result_status
            
            self.db.commit()
            
            return {
                "rule_id": rule.id,
                "status": result_status,
                "action_id": action.id
            }

        except Exception as e:
            logger.error(f"Rule execution failed: {e}")
            log.result = "failed"
            log.impact_summary = str(e)
            self.db.commit()
            return {"rule_id": rule.id, "status": "failed", "error": str(e)}

    def toggle_rule(self, rule_id: int, active: bool) -> Optional[AutomationRule]:
        """Toggle a rule on/off"""
        rule = self.get_rule(rule_id)
        if not rule:
            return None
        
        rule.is_active = active
        self.db.commit()
        return rule

    def delete_rule(self, rule_id: int) -> bool:
        """Delete a rule"""
        rule = self.get_rule(rule_id)
        if not rule:
            return False
            
        self.db.delete(rule)
        self.db.commit()
        return True

    def get_rule_logs(self, rule_id: int, limit: int = 50) -> List[RuleLog]:
        """Get logs for a specific rule"""
        return (
            self.db.query(RuleLog)
            .filter(RuleLog.rule_id == rule_id)
            .order_by(RuleLog.created_at.desc())
            .limit(limit)
            .all()
        )
