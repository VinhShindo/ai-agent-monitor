"""
Test WebSocket presence tracking
"""
import asyncio
import websockets
import json

async def test_presence():
    # URLs - adjust if needed
    WS_URL = "ws://localhost:11620/social/chat/ws/1"  # DNU General (group_id=1)
    
    # Get token from login
    # You need to replace with actual tokens from 2 different users
    TOKEN_USER1 = "YOUR_TOKEN_HERE"
    TOKEN_USER2 = "YOUR_TOKEN_HERE"
    
    print("📝 To test properly:")
    print("1. Login as 2 different students in the browser")
    print("2. Copy their JWT tokens from localStorage")
    print("3. Replace TOKEN_USER1 and TOKEN_USER2 in this script")
    print("4. Run this script")
    print()
    print("Expected behavior:")
    print("✅ When user1 connects → broadcast 'user_online'")
    print("✅ When user2 connects → broadcast 'user_online'")
    print("✅ When user1 disconnects → broadcast 'user_offline'")
    print()
    
    # For now just show the URL format
    print(f"WebSocket URL format: {WS_URL}?token=YOUR_TOKEN")
    print()
    print("Or test manually:")
    print("1. Open browser console on /social page")
    print("2. Run: localStorage.getItem('access_token')")
    print("3. Open another browser/tab, login as different user")
    print("4. Both should see each other as ONLINE in members list")
    print("5. Close one tab → other should see them go OFFLINE")

if __name__ == "__main__":
    asyncio.run(test_presence())
