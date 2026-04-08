"""
Action Service
Handles agent action creation, approval, execution, and undo
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from app.models.agent_action import AgentAction, ActionType, ActionStatus, RiskLevel
from app.models.approval import ApprovalRequest, ApprovalStatus, ApprovalType


class ActionService:
    """Service for managing agent actions"""

    def __init__(self, db: Session):
        self.db = db

    def create_action(
        self,
        user_id: int,
        action_type: ActionType,
        title: str,
        payload: Dict,
        description: str = None,
        plan_id: int = None,
        created_by_agent: str = None,
        target_entity_type: str = None,
        target_entity_id: int = None,
        target_user_ids: List[int] = None,
        preview_data: Dict = None,
        impact_summary: str = None,
        affected_count: int = 0,
        risks: List[str] = None,
        alternatives: List[Dict] = None,
        requires_approval: bool = None,
        can_undo: bool = False,
        undo_payload: Dict = None,
        tags: List[str] = None,
        risk_level: RiskLevel = None,
    ) -> AgentAction:
        """Create a new action"""
        # Determine risk level (use provided or calculate)
        if risk_level is None:
            risk_level = AgentAction.determine_risk_level(action_type, affected_count)

        # Determine if approval is required (if not explicitly set)
        if requires_approval is None:
            requires_approval = risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]

        action = AgentAction(
            user_id=user_id,
            plan_id=plan_id,
            created_by_agent=created_by_agent,
            action_type=action_type,
            title=title,
            description=description,
            target_entity_type=target_entity_type,
            target_entity_id=target_entity_id,
            target_user_ids=target_user_ids,
            payload=payload,
            preview_data=preview_data,
            impact_summary=impact_summary,
            affected_count=affected_count,
            risk_level=risk_level,
            risks=risks,
            alternatives=alternatives,
            status=ActionStatus.APPROVED if not requires_approval else ActionStatus.PENDING,
            requires_approval=requires_approval,
            can_undo=can_undo,
            undo_payload=undo_payload,
            tags=tags or [],
        )
        self.db.add(action)
        self.db.commit()
        self.db.refresh(action)

        # Create approval request if needed
        if requires_approval:
            self._create_approval_request(action)

        return action

    def _create_approval_request(self, action: AgentAction) -> ApprovalRequest:
        """Create an approval request for an action"""
        approval = ApprovalRequest(
            approval_type=ApprovalType.AGENT_ACTION,
            requester_id=action.user_id,
            target_user_id=action.target_user_ids[0] if action.target_user_ids else None,
            action_payload={
                "action_id": action.id,
                "action_type": action.action_type.value,
                "title": action.title,
                "impact_summary": action.impact_summary,
                "risk_level": action.risk_level.value,
            },
            context={
                "agent": action.created_by_agent,
                "plan_id": action.plan_id,
            },
            status=ApprovalStatus.PENDING,
            expires_at=datetime.utcnow() + timedelta(days=7),
        )
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)

        action.approval_id = approval.id
        self.db.commit()
        self.db.refresh(action)

        return approval

    def get_action(self, action_id: int) -> Optional[AgentAction]:
        """Get an action by ID"""
        return self.db.query(AgentAction).filter(AgentAction.id == action_id).first()

    def get_user_actions(
        self,
        user_id: int,
        status: Optional[ActionStatus] = None,
        action_type: Optional[ActionType] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AgentAction]:
        """Get actions for a user"""
        query = self.db.query(AgentAction).filter(AgentAction.user_id == user_id)

        if status:
            query = query.filter(AgentAction.status == status)

        if action_type:
            query = query.filter(AgentAction.action_type == action_type)

        return (
            query.order_by(AgentAction.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_pending_actions(self, user_id: int) -> List[AgentAction]:
        """Get pending actions awaiting approval"""
        return self.get_user_actions(user_id, status=ActionStatus.PENDING)

    def get_recent_action_by_type(
        self,
        user_id: int,
        action_type: ActionType,
        days: int = 30,
    ) -> Optional[AgentAction]:
        """Check if an action of a certain type was created recently for a user"""
        cutoff = datetime.utcnow() - timedelta(days=days)
        return (
            self.db.query(AgentAction)
            .filter(
                AgentAction.user_id == user_id,
                AgentAction.action_type == action_type,
                AgentAction.created_at >= cutoff,
            )
            .first()
        )

    def get_plan_actions(self, plan_id: int) -> List[AgentAction]:
        """Get all actions for a plan"""
        return (
            self.db.query(AgentAction)
            .filter(AgentAction.plan_id == plan_id)
            .order_by(AgentAction.created_at.asc())
            .all()
        )

    def approve_action(
        self,
        action_id: int,
        approver_id: int,
        execute_now: bool = False,
    ) -> Optional[AgentAction]:
        """Approve an action"""
        action = self.get_action(action_id)
        if not action:
            return None

        action.approve(approver_id)

        # Update approval request
        if action.approval_id:
            approval = self.db.query(ApprovalRequest).get(action.approval_id)
            if approval:
                approval.status = ApprovalStatus.APPROVED
                approval.approver_id = approver_id
                approval.decided_at = datetime.utcnow()

        self.db.commit()

        # Execute if requested
        if execute_now:
            return self.execute_action(action_id)

        self.db.refresh(action)
        return action

    def reject_action(
        self,
        action_id: int,
        reason: str = None,
    ) -> Optional[AgentAction]:
        """Reject an action"""
        action = self.get_action(action_id)
        if not action:
            return None

        action.reject(reason)

        # Update approval request
        if action.approval_id:
            approval = self.db.query(ApprovalRequest).get(action.approval_id)
            if approval:
                approval.status = ApprovalStatus.REJECTED
                approval.decided_at = datetime.utcnow()
                approval.decision_notes = reason

        self.db.commit()
        self.db.refresh(action)
        return action

    def execute_action(
        self,
        action_id: int,
        executor: Any = None,
    ) -> Optional[AgentAction]:
        """Execute an approved action"""
        action = self.get_action(action_id)
        if not action:
            return None

        if action.status not in [ActionStatus.APPROVED, ActionStatus.SCHEDULED]:
            raise ValueError(f"Cannot execute action in {action.status.value} status")

        action.status = ActionStatus.EXECUTING
        self.db.commit()

        try:
            # Execute the action (this would call the actual implementation)
            result = self._execute_action_impl(action, executor)
            action.execute(result=result)
        except Exception as e:
            action.execute(error=str(e))

        self.db.commit()
        self.db.refresh(action)
        return action

    def _execute_action_impl(
        self,
        action: AgentAction,
        executor: Any = None,
    ) -> Dict[str, Any]:
        """
        Execute the actual action implementation
        """
        import logging
        logger = logging.getLogger(__name__)
        
        # 1. Handle REMINDER / MESSAGE
        if action.action_type in [ActionType.SEND_REMINDER, ActionType.SEND_MESSAGE]:
            from app.services.zalo_oa_service import zalo_oa_service
            from app.models.student import Student
            
            payload = action.payload or {}
            student_id = payload.get("student_id")
            
            if student_id:
                student = self.db.query(Student).get(student_id)
                if student and student.user:
                    # In production, we'd send via Zalo OA or Email
                    logger.info(f"📤 [EXECUTOR] Sending reminder to Student {student_id}: {action.title}")
                    
                    # Try to send via Zalo (mock/real)
                    try:
                        # Find zalo_user_id from student info or zalo members
                        zalo_id = payload.get("zalo_user_id")
                        if not zalo_id:
                            # Try to find from zalo_memberships
                            from app.models.zalo_agent import ZaloGroupMember
                            member = self.db.query(ZaloGroupMember).filter(ZaloGroupMember.student_id == student_id).first()
                            if member:
                                zalo_id = member.zalo_user_id
                        
                        notification_msg = f"🔔 {action.title}\n\n{action.description}"
                        
                        from app.models.advising import Notification
                        from app.services.email_service import email_service
                        
                        # 1. Create in-app notification
                        notification = Notification(
                            sender_id=None,  # System
                            recipient_id=student.user_id,
                            title=action.title,
                            content=action.description,
                            notification_type="reminder" if action.action_type == ActionType.SEND_REMINDER else "announcement",
                            is_read=False,
                            created_at=datetime.utcnow()
                        )
                        self.db.add(notification)
                        self.db.commit()
                        
                        # 2. Send Email if user has email
                        if student.user.email:
                            email_service.send_email(
                                recipients=[student.user.email],
                                subject=action.title,
                                body=action.description
                            )
                        
                        return {
                            "status": "success", 
                            "channel": "email_and_notification", 
                            "notification_id": notification.id,
                            "email_sent": bool(student.user.email)
                        }
                    except Exception as e:
                        self.db.rollback()
                        logger.error(f"Failed to execute reminder action: {e}")
                        return {"status": "failed", "error": str(e)}

        # Default implementation
        return {
            "status": "completed",
            "action_type": action.action_type.value,
            "payload": action.payload,
            "executed_at": datetime.utcnow().isoformat(),
        }

    def schedule_action(
        self,
        action_id: int,
        scheduled_for: datetime,
    ) -> Optional[AgentAction]:
        """Schedule an action for later execution"""
        action = self.get_action(action_id)
        if not action:
            return None

        action.schedule(scheduled_for)
        self.db.commit()
        self.db.refresh(action)
        return action

    def undo_action(self, action_id: int) -> Optional[AgentAction]:
        """Undo an executed action"""
        action = self.get_action(action_id)
        if not action:
            return None

        undo_action = action.undo()
        self.db.add(undo_action)

        # Link the undo action
        action.undo_action_id = undo_action.id

        self.db.commit()
        self.db.refresh(action)
        self.db.refresh(undo_action)

        # Execute the undo action
        self.execute_action(undo_action.id)

        return action

    def cancel_action(self, action_id: int) -> Optional[AgentAction]:
        """Cancel a pending action"""
        action = self.get_action(action_id)
        if not action:
            return None

        action.cancel()
        self.db.commit()
        self.db.refresh(action)
        return action

    def get_scheduled_actions(self) -> List[AgentAction]:
        """Get all actions scheduled for execution"""
        now = datetime.utcnow()
        return (
            self.db.query(AgentAction)
            .filter(
                AgentAction.status == ActionStatus.SCHEDULED,
                AgentAction.scheduled_for <= now,
            )
            .order_by(AgentAction.scheduled_for.asc())
            .all()
        )

    def get_actions_by_risk_level(
        self,
        user_id: int,
        risk_level: RiskLevel,
    ) -> List[AgentAction]:
        """Get actions by risk level"""
        return (
            self.db.query(AgentAction)
            .filter(
                AgentAction.user_id == user_id,
                AgentAction.risk_level == risk_level,
            )
            .order_by(AgentAction.created_at.desc())
            .all()
        )

    def get_action_statistics(self, user_id: int) -> Dict[str, Any]:
        """Get action statistics for a user"""
        actions = self.get_user_actions(user_id, limit=1000)

        return {
            "total": len(actions),
            "by_status": {
                status.value: sum(1 for a in actions if a.status == status)
                for status in ActionStatus
            },
            "by_risk": {
                risk.value: sum(1 for a in actions if a.risk_level == risk)
                for risk in RiskLevel
            },
            "by_type": {
                action_type.value: sum(1 for a in actions if a.action_type == action_type)
                for action_type in ActionType
            },
            "pending_count": sum(1 for a in actions if a.status == ActionStatus.PENDING),
            "executed_count": sum(1 for a in actions if a.status == ActionStatus.EXECUTED),
            "undone_count": sum(1 for a in actions if a.status == ActionStatus.UNDONE),
        }
