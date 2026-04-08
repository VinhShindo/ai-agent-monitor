"""
Delete test Zalo groups from database and real Zalo
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal
from app.models.zalo_agent import ZaloGroup, ZaloGroupMember, ZaloMessage
import subprocess
import shutil

def delete_test_groups():
    db = SessionLocal()
    
    try:
        # Get all groups
        groups = db.query(ZaloGroup).all()
        
        print(f"\n📋 Found {len(groups)} Zalo groups in database:")
        for g in groups:
            print(f"  - ID {g.id}: {g.name} (Zalo ID: {g.zalo_group_id})")
        
        if not groups:
            print("✅ No groups to delete")
            return
        
        # Ask for confirmation
        confirm = input("\n⚠️  Delete ALL groups? (yes/no): ")
        if confirm.lower() != "yes":
            print("❌ Cancelled")
            return
        
        # Try to delete from real Zalo first
        zalo_agent_path = shutil.which("zalo-agent")
        if zalo_agent_path:
            print("\n🗑️  Deleting from real Zalo...")
            for g in groups:
                # Only delete if it's a real Zalo group ID (not generated)
                if g.zalo_group_id and not g.zalo_group_id.startswith("zalo_group_"):
                    try:
                        print(f"  Leaving group {g.zalo_group_id}...")
                        cmd = [zalo_agent_path, "group", "leave", g.zalo_group_id]
                        result = subprocess.run(
                            cmd, 
                            capture_output=True, 
                            timeout=10, 
                            text=True,
                            encoding='utf-8',
                            errors='ignore'
                        )
                        if result.returncode == 0:
                            print(f"  ✅ Left group {g.zalo_group_id}")
                        else:
                            print(f"  ⚠️  Failed to leave group {g.zalo_group_id}: {result.stderr}")
                    except Exception as e:
                        print(f"  ⚠️  Error leaving group {g.zalo_group_id}: {e}")
        
        # Delete from database
        print("\n🗑️  Deleting from database...")
        
        # Delete related records first
        for g in groups:
            # Delete messages
            msg_count = db.query(ZaloMessage).filter(ZaloMessage.group_id == g.id).delete()
            print(f"  Deleted {msg_count} messages from group {g.id}")
            
            # Delete members
            member_count = db.query(ZaloGroupMember).filter(ZaloGroupMember.group_id == g.id).delete()
            print(f"  Deleted {member_count} members from group {g.id}")
        
        # Delete groups
        group_count = db.query(ZaloGroup).delete()
        db.commit()
        
        print(f"\n✅ Deleted {group_count} groups from database")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        db.rollback()
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    delete_test_groups()
