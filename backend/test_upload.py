"""
Test script to upload a document
"""
import requests

# Login first
login_response = requests.post(
    "http://localhost:8000/auth/login",
    data={"username": "lecturer@university.edu.vn", "password": "password123"}
)

if login_response.status_code != 200:
    print(f"Login failed: {login_response.status_code}")
    print(login_response.text)
    exit(1)

token = login_response.json()["access_token"]
print(f"✓ Login successful, token: {token[:20]}...")

# Create a test file
test_content = b"This is a test document content"
files = {
    'file': ('test.txt', test_content, 'text/plain')
}
data = {
    'title': 'Test Document',
    'description': 'This is a test',
    'category': 'lecture',
    'is_public': 'true',
    'tags': 'test,demo'
}

# Upload
headers = {"Authorization": f"Bearer {token}"}
upload_response = requests.post(
    "http://localhost:8000/lecturers/documents/upload",
    files=files,
    data=data,
    headers=headers
)

print(f"\nUpload response status: {upload_response.status_code}")
print(f"Response body: {upload_response.text}")

if upload_response.status_code == 200:
    print("\n✅ Upload successful!")
    print(upload_response.json())
else:
    print("\n❌ Upload failed!")
