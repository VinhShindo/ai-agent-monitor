# Cách Sử Dụng Đúng zalo-agent-cli

## Phát Hiện Quan Trọng

Sau khi kiểm tra CLI thực tế, tôi phát hiện:

### ❌ Lệnh SAI (Không Tồn Tại)
```bash
zalo-agent create-group --name "..." --description "..." --output json
zalo-agent add-members --group-id "..." --phones "..." --output json
```

### ✅ Lệnh ĐÚNG (Theo Documentation)
```bash
# Tạo nhóm với user IDs (KHÔNG phải phone numbers!)
zalo-agent group create "<name>" <userId1> <userId2> <userId3> ...

# Thêm members vào nhóm
zalo-agent group add-member <groupId> <userId1> <userId2> ...

# Gửi tin nhắn vào nhóm
zalo-agent msg send <groupId> "<message>"
```

## Workflow Đúng Để Tạo Nhóm Zalo

### Bước 1: Lấy User IDs Từ Số Điện Thoại

```bash
# Tìm user IDs từ danh sách số điện thoại
zalo-agent friend find-phones 0987654321 0123456789 0912345678 --json
```

**Output mẫu:**
```json
{
  "success": true,
  "users": [
    {
      "phone": "0987654321",
      "userId": "1234567890123456789",
      "displayName": "Nguyễn Văn A",
      "avatar": "..."
    },
    {
      "phone": "0123456789",
      "userId": "9876543210987654321",
      "displayName": "Trần Thị B",
      "avatar": "..."
    }
  ]
}
```

### Bước 2: Tạo Nhóm Với User IDs

```bash
# Tạo nhóm với danh sách user IDs
zalo-agent group create "Lập trình IoT - D16CNTT1" 1234567890123456789 9876543210987654321 ... --json
```

**Output mẫu:**
```json
{
  "success": true,
  "groupId": "5555555555555555555",
  "name": "Lập trình IoT - D16CNTT1",
  "memberCount": 44
}
```

### Bước 3: Gửi Tin Nhắn Chào Mừng

```bash
# Gửi tin nhắn vào nhóm
zalo-agent msg send 5555555555555555555 "Chào mừng các bạn đến với nhóm Lập trình IoT!" --json
```

## Các Lệnh Hữu Ích Khác

### Xem Danh Sách Nhóm
```bash
zalo-agent group list --json
```

### Xem Thông Tin Nhóm
```bash
zalo-agent group info <groupId> --json
```

### Xem Danh Sách Members
```bash
zalo-agent group members <groupId> --json
```

### Đổi Tên Nhóm
```bash
zalo-agent group rename <groupId> "Tên mới" --json
```

### Thêm Members Sau
```bash
zalo-agent group add-member <groupId> <userId1> <userId2> ... --json
```

### Xóa Members
```bash
zalo-agent group remove-member <groupId> <userId1> <userId2> ... --json
```

## Vấn Đề Với Implementation Hiện Tại

### 1. Không Thể Dùng Số Điện Thoại Trực Tiếp

CLI yêu cầu **Zalo User IDs**, không phải số điện thoại. Workflow phải là:

1. Lấy danh sách số điện thoại từ database
2. Gọi `zalo-agent friend find-phones` để convert sang user IDs
3. Gọi `zalo-agent group create` với user IDs

### 2. Cần Xử Lý Async

Việc tìm user IDs cho 44 sinh viên có thể mất thời gian. Cần:
- Batch processing (tìm 10-20 số một lúc)
- Timeout handling
- Error handling cho số không tìm thấy

### 3. Cần Lưu User ID Mapping

Nên lưu mapping giữa phone number và Zalo user ID để:
- Không phải tìm lại mỗi lần
- Tăng tốc độ xử lý
- Giảm số lần gọi CLI

## Đề Xuất Implementation Mới

### Database Schema Update

Thêm trường `zalo_user_id` vào bảng `users`:

```sql
ALTER TABLE users ADD COLUMN zalo_user_id VARCHAR(255);
CREATE INDEX idx_users_zalo_user_id ON users(zalo_user_id);
```

### Service Method Mới

```python
async def find_zalo_user_ids(phone_numbers: List[str]) -> Dict[str, str]:
    """
    Find Zalo user IDs from phone numbers
    Returns: {phone: userId}
    """
    # Batch process: 20 phones at a time
    batch_size = 20
    results = {}
    
    for i in range(0, len(phone_numbers), batch_size):
        batch = phone_numbers[i:i+batch_size]
        
        cmd = ["zalo-agent", "friend", "find-phones"] + batch + ["--json"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            for user in data.get("users", []):
                results[user["phone"]] = user["userId"]
    
    return results

async def create_real_zalo_group(
    group_name: str,
    user_ids: List[str]
) -> Optional[str]:
    """
    Create real Zalo group with user IDs
    Returns: groupId or None
    """
    cmd = ["zalo-agent", "group", "create", group_name] + user_ids + ["--json"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    
    if result.returncode == 0:
        data = json.loads(result.stdout)
        return data.get("groupId")
    
    return None
```

### Full Workflow

```python
async def create_group_with_students_real(
    db: Session,
    lecturer_id: int,
    course_name: str,
    class_code: str,
    class_admin_id: int
):
    # 1. Get students
    students = db.query(Student).filter(
        Student.class_admin_id == class_admin_id
    ).all()
    
    # 2. Get phone numbers
    phone_numbers = []
    for student in students:
        if student.user and student.user.zalo_phone:
            phone_numbers.append(student.user.zalo_phone)
    
    # 3. Find Zalo user IDs
    phone_to_userid = await find_zalo_user_ids(phone_numbers)
    
    # 4. Update database with user IDs
    for student in students:
        if student.user and student.user.zalo_phone in phone_to_userid:
            student.user.zalo_user_id = phone_to_userid[student.user.zalo_phone]
    db.commit()
    
    # 5. Create Zalo group
    user_ids = list(phone_to_userid.values())
    group_name = f"{course_name} - {class_code}"
    zalo_group_id = await create_real_zalo_group(group_name, user_ids)
    
    # 6. Create in database
    zalo_group = ZaloGroup(
        zalo_group_id=zalo_group_id or f"zalo_group_{uuid.uuid4().hex[:12]}",
        name=group_name,
        lecturer_id=lecturer_id,
        # ...
    )
    db.add(zalo_group)
    db.commit()
    
    return zalo_group
```

## Test Commands

### Test 1: Tìm User ID Từ Số Điện Thoại

```bash
# Thử với số điện thoại của bạn
zalo-agent friend find-phones 0987654321 --json
```

### Test 2: Tạo Nhóm Test

```bash
# Lấy user ID từ test 1, sau đó tạo nhóm
zalo-agent group create "Test Group" <yourUserId> --json
```

### Test 3: Gửi Tin Nhắn

```bash
# Lấy group ID từ test 2, sau đó gửi tin nhắn
zalo-agent msg send <groupId> "Hello from CLI!" --json
```

### Test 4: Xem Danh Sách Nhóm

```bash
zalo-agent group list --json
```

## Kết Luận

Để tích hợp đúng với zalo-agent-cli, cần:

1. ✅ CLI đã được cài đặt và login
2. ❌ Cần refactor code để dùng đúng lệnh
3. ❌ Cần thêm trường `zalo_user_id` vào database
4. ❌ Cần implement workflow: phone → user ID → create group
5. ❌ Cần xử lý batch processing và error handling

**Hiện tại:** Hệ thống chỉ lưu vào database, không tạo nhóm Zalo thật.

**Để hoạt động đầy đủ:** Cần implement lại theo workflow trên.

## Tài Liệu Tham Khảo

- Repository: https://github.com/PhucMPham/zalo-agent-cli
- Xem tất cả lệnh: `zalo-agent --help`
- Xem chi tiết group: `zalo-agent group --help`
- Xem chi tiết friend: `zalo-agent friend --help`
- Xem chi tiết msg: `zalo-agent msg --help`
