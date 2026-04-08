"""
Test script để verify auto-join và chat functionality
"""
import requests
import json

API_BASE = "http://localhost:11620"

def test_student_auto_join():
    """Test auto-join với student account"""
    
    print("=" * 60)
    print("TEST: Student Auto-Join to Groups")
    print("=" * 60)
    
    # Login as student (adjust credentials as needed)
    login_data = {
        "username": "student1@example.com",  # Change to a real student email
        "password": "password123"
    }
    
    print("\n1. Login as student...")
    try:
        response = requests.post(f"{API_BASE}/auth/login", json=login_data)
        if response.status_code != 200:
            print(f"   ❌ Login failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return
        
        token = response.json().get("access_token")
        print(f"   ✅ Login successful")
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Get current user info
    print("\n2. Get current user info...")
    try:
        response = requests.get(f"{API_BASE}/auth/me", headers=headers)
        user = response.json()
        print(f"   ✅ User: {user.get('full_name')} (role: {user.get('role')})")
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # Call auto-join
    print("\n3. Call auto-join endpoint...")
    try:
        response = requests.post(f"{API_BASE}/social/chat/auto-join", headers=headers)
        if response.status_code != 200:
            print(f"   ❌ Auto-join failed: {response.status_code}")
            print(f"   Response: {response.text}")
        else:
            result = response.json()
            print(f"   ✅ Success: Joined {len(result.get('groups', []))} groups")
            for group in result.get('groups', []):
                print(f"      - {group['name']} ({group['group_type']})")
    
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Get all groups user is member of
    print("\n4. Fetch all groups...")
    try:
        response = requests.get(f"{API_BASE}/social/chat/groups", headers=headers)
        if response.status_code != 200:
            print(f"   ❌ Failed: {response.status_code}")
            print(f"   Response: {response.text}")
        else:
            result = response.json()
            groups = result.get('groups', [])
            print(f"   ✅ Found {len(groups)} groups:")
            for group in groups:
                print(f"      - {group['name']} ({group['group_type']}) - {group['member_count']} members")
    
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test get members for first group
    if groups:
        first_group = groups[0]
        print(f"\n5. Get members of '{first_group['name']}'...")
        try:
            response = requests.get(
                f"{API_BASE}/social/chat/groups/{first_group['id']}/members",
                headers=headers
            )
            if response.status_code != 200:
                print(f"   ❌ Failed: {response.status_code}")
                print(f"   Response: {response.text}")
            else:
                result = response.json()
                members = result.get('members', [])
                print(f"   ✅ Found {len(members)} members:")
                for member in members[:5]:  # Show first 5
                    print(f"      - {member['user']['full_name']} ({member['role']})")
        
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)


def check_groups_exist():
    """Check if groups exist in database"""
    print("\n" + "=" * 60)
    print("CHECK: Groups in Database")
    print("=" * 60)
    
    # This requires admin access or direct DB query
    print("\nTo check groups in database, run:")
    print("  cd backend && python -c \"")
    print("from app.database import SessionLocal")
    print("from app.models.social_chat import ChatGroup")
    print("db = SessionLocal()")
    print("groups = db.query(ChatGroup).all()")
    print("for g in groups:")
    print("    print(f'{g.id}. {g.name} ({g.group_type.value}) - {g.member_count} members')")
    print("\"")


if __name__ == "__main__":
    # Check groups first
    check_groups_exist()
    
    print("\n\nPress Enter to test student auto-join (or Ctrl+C to exit)...")
    input()
    
    # Test student auto-join
    test_student_auto_join()
