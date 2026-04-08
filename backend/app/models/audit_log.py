"""
Audit Log Model
Tracks all agent actions with before/after state for undo capability
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum
import json
from typing import Dict, Any

from app.database import Base


class AuditActionType(str, enum.Enum):
    """Types of auditable actions"""
    # Agent actions
    AGENT_RECOMMEND = "agent_recommend"
    AGENT_EXECUTE = "agent_execute"
    AGENT_UNDO = "agent_undo"
    
    # Data modifications
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    
    # Approval actions
    APPROVE = "approve"
    REJECT = "reject"
    
    # User actions
    USER_OVERRIDE = "user_override"
    USER_MODIFY = "user_modify"
    
    # System actions
    SYSTEM_AUTO = "system_auto"
    RULE_EXECUTE = "rule_execute"


class AuditLog(Base):
    """
    Audit Log model for tracking all changes
    Supports diff view and undo functionality
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    
    # Actor
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    agent_type = Column(String(50))  # Which agent if any
    actor_type = Column(String(20), default="user")  # user, agent, system
    
    # Action
    action_type = Column(SQLEnum(AuditActionType), nullable=False, index=True)
    action_description = Column(Text)
    
    # Target entity
    entity_type = Column(String(50), nullable=False, index=True)  # Table/model name
    entity_id = Column(Integer, nullable=False, index=True)
    entity_name = Column(String(255))  # Human-readable entity identifier
    
    # State tracking
    before_state = Column(JSON)  # State before action
    after_state = Column(JSON)  # State after action
    diff = Column(JSON)  # Computed difference
    
    # Context
    related_action_id = Column(Integer, ForeignKey("agent_actions.id"), index=True)
    related_plan_id = Column(Integer, ForeignKey("agent_plans.id"), index=True)
    session_id = Column(String(100))  # User session
    ip_address = Column(String(50))
    
    # Undo capability
    can_undo = Column(Boolean, default=False)
    undo_payload = Column(JSON)  # How to undo
    undone_at = Column(DateTime)
    undone_by_id = Column(Integer, ForeignKey("users.id"))
    undo_log_id = Column(Integer, ForeignKey("audit_logs.id"))  # Link to undo log entry
    
    # Reason
    reason = Column(Text)
    notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Extra
    tags = Column(JSON, default=list)
    extra_data = Column(JSON)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], backref="audit_logs")
    undone_by = relationship("User", foreign_keys=[undone_by_id])
    related_action = relationship("AgentAction", backref="audit_logs")
    related_plan = relationship("AgentPlan", backref="audit_logs")
    undo_log = relationship("AuditLog", remote_side=[id])

    def __repr__(self):
        return f"<AuditLog {self.id}: {self.action_type.value} on {self.entity_type}:{self.entity_id}>"

    def to_dict(self, include_states=True):
        """Convert to dictionary"""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "agent_type": self.agent_type,
            "actor_type": self.actor_type,
            "action_type": self.action_type.value if self.action_type else None,
            "action_description": self.action_description,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "entity_name": self.entity_name,
            "related_action_id": self.related_action_id,
            "related_plan_id": self.related_plan_id,
            "can_undo": self.can_undo,
            "undone_at": self.undone_at.isoformat() if self.undone_at else None,
            "undone_by_id": self.undone_by_id,
            "undo_log_id": self.undo_log_id,
            "reason": self.reason,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "tags": self.tags,
        }
        
        if include_states:
            data["before_state"] = self.before_state
            data["after_state"] = self.after_state
            data["diff"] = self.diff
            
        return data

    def compute_diff(self):
        """Compute diff between before and after states"""
        if not self.before_state or not self.after_state:
            self.diff = None
            return
        
        diff = {"added": {}, "removed": {}, "changed": {}}
        
        before = self.before_state if isinstance(self.before_state, dict) else {}
        after = self.after_state if isinstance(self.after_state, dict) else {}
        
        all_keys = set(before.keys()) | set(after.keys())
        
        for key in all_keys:
            if key not in before:
                diff["added"][key] = after[key]
            elif key not in after:
                diff["removed"][key] = before[key]
            elif before[key] != after[key]:
                diff["changed"][key] = {
                    "from": before[key],
                    "to": after[key]
                }
        
        # Only store if there are actual differences
        if diff["added"] or diff["removed"] or diff["changed"]:
            self.diff = diff
        else:
            self.diff = None

    def mark_undone(self, undone_by_id: int, undo_log_id: int = None):
        """Mark this log entry as undone"""
        self.undone_at = datetime.utcnow()
        self.undone_by_id = undone_by_id
        self.undo_log_id = undo_log_id
        self.can_undo = False

    @classmethod
    def create_for_model_change(cls, model_instance: Any, action_type: AuditActionType,
                                user_id: int = None, agent_type: str = None,
                                before_state: dict = None, reason: str = None) -> "AuditLog":
        """Factory for creating audit log from model change"""
        after_state = None
        if hasattr(model_instance, 'to_dict'):
            after_state = model_instance.to_dict()
        elif hasattr(model_instance, '__dict__'):
            after_state = {k: v for k, v in model_instance.__dict__.items() 
                          if not k.startswith('_')}
        
        entity_name = None
        if hasattr(model_instance, 'title'):
            entity_name = model_instance.title
        elif hasattr(model_instance, 'name'):
            entity_name = model_instance.name
        elif hasattr(model_instance, 'full_name'):
            entity_name = model_instance.full_name
        
        log = cls(
            user_id=user_id,
            agent_type=agent_type,
            actor_type="agent" if agent_type else "user",
            action_type=action_type,
            entity_type=model_instance.__class__.__name__,
            entity_id=getattr(model_instance, 'id', None),
            entity_name=entity_name,
            before_state=before_state,
            after_state=after_state,
            reason=reason,
            can_undo=action_type not in [AuditActionType.DELETE]
        )
        log.compute_diff()
        
        return log

    @classmethod
    def create_for_agent_action(cls, action: Any, action_type: AuditActionType,
                                agent_type: str, description: str,
                                before_state: dict = None, after_state: dict = None,
                                reason: str = None) -> "AuditLog":
        """Factory for creating audit log from agent action"""
        log = cls(
            user_id=action.user_id if hasattr(action, 'user_id') else None,
            agent_type=agent_type,
            actor_type="agent",
            action_type=action_type,
            action_description=description,
            entity_type="AgentAction",
            entity_id=action.id if hasattr(action, 'id') else None,
            entity_name=action.title if hasattr(action, 'title') else None,
            related_action_id=action.id if hasattr(action, 'id') else None,
            before_state=before_state,
            after_state=after_state,
            reason=reason,
            can_undo=True
        )
        log.compute_diff()
        
        return log
