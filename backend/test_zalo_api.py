"""
Test Zalo API endpoint
"""
import requests
import json

# Login first
login_url = "http://localhost:11620/auth/login"
login_data = "username=gv.default%40test.dnu.edu.vn&password=password123"

print("🔐 Logging in...")
headers_login = {
    "Content-Type": "application/x-www-form-urlencoded"
}
response = requests.post(login_url, data=login_data, headers=headers_login)
if response.status_code == 200:
    token_data = response.json()
    access_token = token_data.get("access_token")
    print(f"✅ Login successful! Token: {access_token[:50]}...")
    
    # Test Zalo groups endpoint
    print("\n📋 Testing /lecturers/zalo/groups endpoint...")
    groups_url = "http://localhost:11620/lecturers/zalo/groups"
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    
    response = requests.get(groups_url, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"\nResponse Body:")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    
    # Test stats endpoint
    print("\n📊 Testing /lecturers/zalo/stats endpoint...")
    stats_url = "http://localhost:11620/lecturers/zalo/stats"
    response = requests.get(stats_url, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"\nResponse Body:")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    
else:
    print(f"❌ Login failed: {response.status_code}")
    print(response.text)
