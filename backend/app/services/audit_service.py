"""
Audit Service
Handles audit logging for all system actions with undo capability
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Type

from app.models.audit_log import AuditLog, AuditActionType
from app.database import Base


class AuditService:
    """Service for managing audit logs"""

    def __init__(self, db: Session):
        self.db = db

    def log_action(
        self,
        action_type: AuditActionType,
        entity_type: str,
        entity_id: int,
        action_description: str = None,
        entity_name: str = None,
        user_id: int = None,
        agent_type: str = None,
        actor_type: str = "user",
        before_state: Dict = None,
        after_state: Dict = None,
        related_action_id: int = None,
        related_plan_id: int = None,
        session_id: str = None,
        ip_address: str = None,
        can_undo: bool = True,
        undo_payload: Dict = None,
        reason: str = None,
        notes: str = None,
        tags: List[str] = None,
    ) -> AuditLog:
        """Create an audit log entry"""
        log = AuditLog(
            user_id=user_id,
            agent_type=agent_type,
            actor_type=actor_type,
            action_type=action_type,
            action_description=action_description,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            before_state=before_state,
            after_state=after_state,
            related_action_id=related_action_id,
            related_plan_id=related_plan_id,
            session_id=session_id,
            ip_address=ip_address,
            can_undo=can_undo,
            undo_payload=undo_payload,
            reason=reason,
            notes=notes,
            tags=tags or [],
        )
        log.compute_diff()
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def log_model_change(
        self,
        model_instance: Any,
        action_type: AuditActionType,
        user_id: int = None,
        agent_type: str = None,
        before_state: Dict = None,
        reason: str = None,
    ) -> AuditLog:
        """Log a change to a model instance"""
        log = AuditLog.create_for_model_change(
            model_instance=model_instance,
            action_type=action_type,
            user_id=user_id,
            agent_type=agent_type,
            before_state=before_state,
            reason=reason,
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def log_agent_action(
        self,
        action: Any,
        action_type: AuditActionType,
        agent_type: str,
        description: str,
        before_state: Dict = None,
        after_state: Dict = None,
        reason: str = None,
    ) -> AuditLog:
        """Log an agent action"""
        log = AuditLog.create_for_agent_action(
            action=action,
            action_type=action_type,
            agent_type=agent_type,
            description=description,
            before_state=before_state,
            after_state=after_state,
            reason=reason,
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def get_log(self, log_id: int) -> Optional[AuditLog]:
        """Get an audit log by ID"""
        return self.db.query(AuditLog).filter(AuditLog.id == log_id).first()

    def get_logs(
        self,
        user_id: int = None,
        entity_type: str = None,
        entity_id: int = None,
        action_type: AuditActionType = None,
        actor_type: str = None,
        agent_type: str = None,
        start_date: datetime = None,
        end_date: datetime = None,
        include_undone: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AuditLog]:
        """Get audit logs with filters"""
        query = self.db.query(AuditLog)

        if user_id:
            query = query.filter(AuditLog.user_id == user_id)

        if entity_type:
            query = query.filter(AuditLog.entity_type == entity_type)

        if entity_id:
            query = query.filter(AuditLog.entity_id == entity_id)

        if action_type:
            query = query.filter(AuditLog.action_type == action_type)

        if actor_type:
            query = query.filter(AuditLog.actor_type == actor_type)

        if agent_type:
            query = query.filter(AuditLog.agent_type == agent_type)

        if start_date:
            query = query.filter(AuditLog.created_at >= start_date)

        if end_date:
            query = query.filter(AuditLog.created_at <= end_date)

        if not include_undone:
            query = query.filter(AuditLog.undone_at == None)

        return (
            query.order_by(AuditLog.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_entity_history(
        self,
        entity_type: str,
        entity_id: int,
        limit: int = 50,
    ) -> List[AuditLog]:
        """Get change history for a specific entity"""
        return self.get_logs(
            entity_type=entity_type,
            entity_id=entity_id,
            limit=limit,
        )

    def get_user_audit_trail(
        self,
        user_id: int,
        days: int = 30,
        limit: int = 100,
    ) -> List[AuditLog]:
        """Get audit trail for a user"""
        start_date = datetime.utcnow() - timedelta(days=days)
        return self.get_logs(
            user_id=user_id,
            start_date=start_date,
            limit=limit,
        )

    def get_agent_audit_trail(
        self,
        agent_type: str = None,
        days: int = 7,
        limit: int = 100,
    ) -> List[AuditLog]:
        """Get audit trail for agent actions"""
        start_date = datetime.utcnow() - timedelta(days=days)
        return self.get_logs(
            actor_type="agent",
            agent_type=agent_type,
            start_date=start_date,
            limit=limit,
        )

    def undo_action(
        self,
        log_id: int,
        undone_by_id: int,
        reason: str = None,
    ) -> Optional[AuditLog]:
        """Undo an action based on its audit log"""
        log = self.get_log(log_id)
        if not log or not log.can_undo or log.undone_at:
            return None

        # Create undo log
        undo_log = self.log_action(
            action_type=AuditActionType.AGENT_UNDO,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            action_description=f"Undo: {log.action_description}",
            entity_name=log.entity_name,
            user_id=undone_by_id,
            before_state=log.after_state,
            after_state=log.before_state,
            reason=reason or "User requested undo",
            can_undo=False,
        )

        # Mark original as undone
        log.mark_undone(undone_by_id, undo_log.id)
        self.db.commit()
        self.db.refresh(log)

        return log

    def get_undoable_actions(
        self,
        user_id: int = None,
        entity_type: str = None,
        limit: int = 20,
    ) -> List[AuditLog]:
        """Get actions that can be undone"""
        query = self.db.query(AuditLog).filter(
            AuditLog.can_undo == True,
            AuditLog.undone_at == None,
        )

        if user_id:
            query = query.filter(AuditLog.user_id == user_id)

        if entity_type:
            query = query.filter(AuditLog.entity_type == entity_type)

        return query.order_by(AuditLog.created_at.desc()).limit(limit).all()

    def search_logs(
        self,
        query_text: str,
        limit: int = 50,
    ) -> List[AuditLog]:
        """Search audit logs by description or entity name"""
        search_pattern = f"%{query_text}%"
        return (
            self.db.query(AuditLog)
            .filter(
                or_(
                    AuditLog.action_description.ilike(search_pattern),
                    AuditLog.entity_name.ilike(search_pattern),
                    AuditLog.reason.ilike(search_pattern),
                )
            )
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .all()
        )

    def get_statistics(
        self,
        user_id: int = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Get audit statistics"""
        start_date = datetime.utcnow() - timedelta(days=days)

        query = self.db.query(AuditLog).filter(AuditLog.created_at >= start_date)

        if user_id:
            query = query.filter(AuditLog.user_id == user_id)

        logs = query.all()

        return {
            "total": len(logs),
            "by_action_type": {
                t.value: sum(1 for l in logs if l.action_type == t)
                for t in AuditActionType
            },
            "by_actor_type": {
                actor: sum(1 for l in logs if l.actor_type == actor)
                for actor in ["user", "agent", "system"]
            },
            "by_entity_type": self._count_by_field(logs, "entity_type"),
            "undone_count": sum(1 for l in logs if l.undone_at),
            "agent_actions": sum(1 for l in logs if l.actor_type == "agent"),
            "daily_counts": self._count_by_day(logs),
        }

    def _count_by_field(self, logs: List[AuditLog], field: str) -> Dict[str, int]:
        """Count logs by a specific field"""
        counts = {}
        for log in logs:
            value = getattr(log, field, None)
            if value:
                counts[value] = counts.get(value, 0) + 1
        return counts

    def _count_by_day(self, logs: List[AuditLog]) -> Dict[str, int]:
        """Count logs by day"""
        counts = {}
        for log in logs:
            day = log.created_at.strftime("%Y-%m-%d")
            counts[day] = counts.get(day, 0) + 1
        return counts

    def cleanup_old_logs(self, days_to_keep: int = 90) -> int:
        """Clean up old audit logs (for maintenance)"""
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        deleted = (
            self.db.query(AuditLog)
            .filter(AuditLog.created_at < cutoff_date)
            .delete()
        )
        self.db.commit()
        return deleted
