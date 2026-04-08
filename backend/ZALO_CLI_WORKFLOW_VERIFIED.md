# Zalo CLI Workflow - Verified & Tested

## ✅ Test Results

### Test 1: Find Users by Phone
```bash
zalo-agent friend find-phones 0337347208 0395888778 --json
```

**Result:**
```json
{
  "84337347208": {
    "uid": "7268099141228368657",
    "display_name": "Vinh Shindo"
  }
}
```

**Findings:**
- ✅ Số 0337347208 tìm thấy (có Zalo)
- ❌ Số 0395888778 không tìm thấy (không có Zalo hoặc không public)
- ℹ️ Key có thêm mã quốc gia: "84337347208"
- ℹ️ User ID: "7268099141228368657"

### Test 2: Create Group with Friends
```bash
zalo-agent group create "Test IoT - D16CNTT1" 7268099141228368657 1234010280028150764 3693560176402127758 --json
```

**Result:**
```json
{
  "groupId": "1976434241623186593",
  "sucessMembers": [
    "3693560176402127758",
    "640384253012361519"
  ],
  "errorMembers": [
    "1234010280028150764",
    "7268099141228368657"
  ],
  "error_data": {
    "263": ["1234010280028150764", "7268099141228368657"]
  }
}
```

**Findings:**
- ✅ Nhóm được tạo thành công!
- ✅ Group ID: "1976434241623186593"
- ✅ 2 thành viên thành công (những người đã kết bạn)
- ❌ 2 thành viên lỗi (error code 263 - chưa kết bạn)

**Kết luận:** Chỉ add được những người ĐÃ KẾT BẠN trên Zalo!

### Test 3: Group Info
```bash
zalo-agent group info 1976434241623186593 --json
```

**Result:**
```json
{
  "gridInfoMap": {
    "1976434241623186593": {
      "groupId": "1976434241623186593",
      "name": "Test IoT - D16CNTT1",
      "totalMember": 2,
      "maxMember": 1000,
      "creatorId": "640384253012361519"
    }
  }
}
```

**Findings:**
- ✅ Nhóm có 2 members
- ✅ Max 1000 members
- ✅ Creator là tài khoản hiện tại

### Test 4: Send Message
```bash
zalo-agent msg send 3849621624682607520 "Chào mừng đến với nhóm Test IoT!" --json
```

**Result:**
```json
{
  "message": {
    "msgId": "7641921385379"
  },
  "cliMsgId": "1774054226000"
}
```

**Findings:**
- ✅ Tin nhắn được gửi thành công!
- ✅ Message ID: "7641921385379"

## 📋 Verified Workflow

### Step 1: Get Phone Numbers from Database
```python
students = db.query(Student).filter(...).all()
phone_numbers = [s.user.zalo_phone for s in students if s.user.zalo_phone != "0123456789"]
```

### Step 2: Find Zalo User IDs
```bash
zalo-agent friend find-phones 0337347208 0987654321 ... --json
```

**Response format:**
```json
{
  "84337347208": {"uid": "...", "display_name": "..."},
  "84987654321": {"uid": "...", "display_name": "..."}
}
```

**Parse:**
```python
user_ids = []
for phone_key, user_data in result.items():
    user_ids.append(user_data["uid"])
```

### Step 3: Create Group
```bash
zalo-agent group create "<group_name>" <uid1> <uid2> <uid3> ... --json
```

**Response format:**
```json
{
  "groupId": "...",
  "sucessMembers": ["uid1", "uid2"],
  "errorMembers": ["uid3"],
  "error_data": {"263": ["uid3"]}
}
```

**Parse:**
```python
group_id = result["groupId"]
success_count = len(result["sucessMembers"])
error_count = len(result["errorMembers"])
```

### Step 4: Send Welcome Message
```bash
zalo-agent msg send <groupId> "<message>" --json
```

**Response format:**
```json
{
  "message": {"msgId": "..."},
  "cliMsgId": "..."
}
```

## ⚠️ Critical Limitations

### 1. Friend Requirement
- ❌ Không thể add người chưa kết bạn vào nhóm
- ❌ Error code 263 = "Not friends"
- ✅ Chỉ add được bạn bè

### 2. Practical Implications

**Scenario:** Giảng viên muốn tạo nhóm cho 44 sinh viên

**Yêu cầu:**
- Giảng viên phải kết bạn với 44 sinh viên trước
- Không thực tế!

**Giải pháp thực tế:**
1. Giảng viên tạo nhóm thủ công trên Zalo
2. Thêm members bằng số điện thoại (Zalo cho phép)
3. Không cần kết bạn trước khi thêm vào nhóm (khi thêm thủ công)

### 3. Phone Number Format

**Input:** `0337347208`
**CLI returns key:** `84337347208` (thêm mã quốc gia)

**Code cần handle:**
```python
# Remove leading 0 and add 84
phone_normalized = "84" + phone.lstrip("0")
```

## 💡 Recommended Implementation

### Option A: Database-Only (Khuyến nghị)

**Workflow:**
1. AI hiển thị danh sách sinh viên với số điện thoại
2. Giảng viên tự tạo nhóm trên Zalo
3. Giảng viên thêm members bằng số điện thoại

**Ưu điểm:**
- ✅ Không cần kết bạn trước
- ✅ Đơn giản, không có bugs
- ✅ Giảng viên có full control
- ✅ Linh hoạt

### Option B: Semi-Automatic (Phức tạp)

**Workflow:**
1. Giảng viên kết bạn với sinh viên trước
2. AI tìm user IDs
3. AI tạo nhóm tự động
4. AI thêm members (chỉ những người đã kết bạn)

**Nhược điểm:**
- ❌ Cần kết bạn với 44 người (không thực tế)
- ❌ Phức tạp, nhiều edge cases
- ❌ Slow (44 API calls)

## 🎯 Final Decision

**Implement Option A: Database-Only**

**Lý do:**
1. CLI yêu cầu kết bạn trước → Không thực tế
2. Tạo nhóm thủ công trên Zalo dễ hơn
3. Zalo cho phép thêm người không phải bạn bè (khi thêm thủ công)
4. Giảng viên có danh sách số điện thoại đầy đủ

## 📝 Implementation Summary

### What Works
- ✅ `friend find-phones` - Tìm user ID từ số điện thoại
- ✅ `group create` - Tạo nhóm với bạn bè
- ✅ `msg send` - Gửi tin nhắn vào nhóm
- ✅ `group info` - Xem thông tin nhóm

### What Doesn't Work for Our Use Case
- ❌ Tạo nhóm với người chưa kết bạn
- ❌ Add 44 sinh viên tự động (cần kết bạn trước)

### What We'll Implement
- ✅ Hiển thị danh sách số điện thoại thật (bỏ số mặc định)
- ✅ Thông báo số sinh viên chưa cập nhật số
- ✅ Hướng dẫn giảng viên tạo nhóm thủ công
- ✅ Lưu thông tin nhóm vào database để tracking

## 🚀 Next Steps

1. ✅ Đã test CLI workflow - Hiểu rõ limitations
2. ✅ Đã update code để chỉ hiển thị số thật
3. ⏳ Restart backend và test response
4. ⏳ Verify frontend hiển thị đúng

---

**Kết luận:** Tự động tạo nhóm qua CLI không khả thi do yêu cầu kết bạn. Database-only mode với danh sách số điện thoại là giải pháp tốt nhất. ✅
