"""
Test script to debug Zalo messages endpoint
"""
import subprocess
import shutil
import json
from datetime import datetime

# Get zalo-agent path
zalo_agent_path = shutil.which("zalo-agent")
print(f"Zalo agent path: {zalo_agent_path}")

if not zalo_agent_path:
    print("ERROR: zalo-agent not found!")
    exit(1)

# Test group ID
group_id = "2018795677296767688"
limit = 50

# Run command
print(f"\nRunning command: {zalo_agent_path} group history {group_id} -n {limit} --json")
cmd = [zalo_agent_path, "group", "history", group_id, "-n", str(limit), "--json"]

proc_result = subprocess.run(
    cmd,
    capture_output=True,
    timeout=30,
    text=True,
    encoding='utf-8',
    errors='ignore'
)

print(f"\nExit code: {proc_result.returncode}")
print(f"Stderr: {proc_result.stderr}")
print(f"\nStdout length: {len(proc_result.stdout)}")
print(f"Stdout first 500 chars: {repr(proc_result.stdout[:500])}")

if proc_result.returncode != 0 or not proc_result.stdout:
    print("ERROR: Command failed!")
    exit(1)

# Find JSON in output
stdout = proc_result.stdout.strip()
json_start = stdout.find('[')
if json_start == -1:
    json_start = stdout.find('{')

if json_start == -1:
    print("ERROR: No JSON found in output!")
    exit(1)

print(f"\nJSON starts at position: {json_start}")
json_str = stdout[json_start:]

# Try to parse JSON
try:
    # Use JSONDecoder to handle extra data after JSON
    from json import JSONDecoder
    decoder = JSONDecoder()
    messages_data, idx = decoder.raw_decode(json_str)
    print(f"\nParsed JSON successfully!")
    print(f"Type: {type(messages_data)}")
    print(f"Keys: {messages_data.keys() if isinstance(messages_data, dict) else 'N/A'}")
except (json.JSONDecodeError, ValueError) as e:
    print(f"ERROR parsing JSON: {e}")
    # Try removing ANSI codes
    import re
    json_str = re.sub(r'\x1b\[[0-9;]*m', '', json_str)
    try:
        decoder = JSONDecoder()
        messages_data, idx = decoder.raw_decode(json_str)
        print(f"\nParsed JSON after removing ANSI codes!")
        print(f"Type: {type(messages_data)}")
        print(f"Keys: {messages_data.keys() if isinstance(messages_data, dict) else 'N/A'}")
    except (json.JSONDecodeError, ValueError) as e2:
        print(f"ERROR parsing JSON after ANSI removal: {e2}")
        exit(1)

# Handle different response formats
if isinstance(messages_data, dict):
    if "messages" in messages_data:
        messages_list = messages_data["messages"]
    elif "data" in messages_data:
        messages_list = messages_data["data"]
    else:
        messages_list = []
else:
    messages_list = messages_data

print(f"\nFound {len(messages_list)} messages")

# Parse messages
result = []
for idx, msg in enumerate(messages_list):
    if not isinstance(msg, dict):
        print(f"WARNING: Message {idx} is not a dict: {type(msg)}")
        continue
    
    # Handle different field names from CLI
    sender_id = msg.get("fromUid") or msg.get("senderId") or msg.get("fromId") or msg.get("userId")
    content = msg.get("content") or msg.get("message") or msg.get("text") or ""
    msg_type = msg.get("msgType") or msg.get("type") or "text"
    timestamp = msg.get("timestamp") or msg.get("time") or msg.get("ts") or 0
    msg_id = msg.get("msgId") or msg.get("id") or idx
    is_self = msg.get("isSelf", False)
    
    # Determine sender name
    if is_self:
        sender_name = "Bạn"
    else:
        sender_name = msg.get("senderName") or msg.get("fromName") or msg.get("displayName") or f"Sinh viên {sender_id[-4:]}"
    
    parsed_msg = {
        "id": msg_id,
        "sender_name": sender_name,
        "content": content[:50] + "..." if len(content) > 50 else content,
        "message_type": msg_type,
        "is_from_student": not is_self,
        "created_at": datetime.fromtimestamp(int(timestamp) / 1000).isoformat() if timestamp else datetime.now().isoformat()
    }
    
    print(f"\nMessage {idx}:")
    print(f"  ID: {msg_id}")
    print(f"  Sender: {sender_name}")
    print(f"  Content: {content[:50]}")
    print(f"  isSelf: {is_self}")
    print(f"  is_from_student: {not is_self}")
    
    result.append(parsed_msg)

print(f"\n\nFinal result: {len(result)} messages")
print(json.dumps(result, indent=2, ensure_ascii=False))
