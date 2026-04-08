"""
Migration script to add new AI Agent System tables
Run this to create the new tables for Goals, Plans, Actions, Evidence, Audit, and Rules
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import inspect
from app.database import engine, Base

# Import all models to register them
from app.models import (
    Goal, GoalType, GoalStatus,
    AgentMemory, MemoryType, MemorySource,
    AgentPlan, PlanType, PlanStatus, StepStatus,
    AgentAction, ActionType, ActionStatus, RiskLevel,
    EvidenceRecord, EvidenceType,
    AuditLog, AuditActionType,
    AutomationRule, RuleType, RuleMode, TriggerType, RuleLog,
)


def get_existing_tables():
    """Get list of existing tables"""
    inspector = inspect(engine)
    return inspector.get_table_names()


def create_new_tables():
    """Create only the new tables that don't exist yet"""
    existing = get_existing_tables()
    print(f"Existing tables: {len(existing)}")
    
    new_tables = [
        'goals',
        'agent_memories',
        'agent_plans',
        'agent_actions',
        'evidence_records',
        'audit_logs',
        'automation_rules',
        'rule_logs',
    ]
    
    tables_to_create = [t for t in new_tables if t not in existing]
    
    if not tables_to_create:
        print("All tables already exist!")
        return
    
    print(f"Creating {len(tables_to_create)} new tables: {tables_to_create}")
    
    # Create all tables (will skip existing ones)
    Base.metadata.create_all(bind=engine)
    
    # Verify
    after_existing = get_existing_tables()
    created = [t for t in after_existing if t not in existing]
    print(f"Successfully created tables: {created}")
    

def show_table_info():
    """Show information about new tables"""
    inspector = inspect(engine)
    
    new_tables = [
        'goals',
        'agent_memories',
        'agent_plans',
        'agent_actions',
        'evidence_records',
        'audit_logs',
        'automation_rules',
        'rule_logs',
    ]
    
    for table_name in new_tables:
        if table_name in inspector.get_table_names():
            print(f"\n=== {table_name} ===")
            columns = inspector.get_columns(table_name)
            for col in columns:
                nullable = "NULL" if col.get('nullable', True) else "NOT NULL"
                print(f"  {col['name']}: {col['type']} {nullable}")


if __name__ == "__main__":
    print("=" * 60)
    print("AI Agent System Migration")
    print("=" * 60)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--info":
        show_table_info()
    else:
        create_new_tables()
        print("\n" + "=" * 60)
        print("Migration completed!")
        print("=" * 60)
        
        # Show table info
        print("\nNew table structures:")
        show_table_info()
