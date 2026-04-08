# Zalo Management API Documentation

## Overview
Hệ thống quản lý Zalo hoàn chỉnh cho giảng viên, bao gồm:
- Quản lý danh sách nhóm Zalo
- Xem lịch sử chat
- Gửi tin nhắn vào nhóm
- Quản lý lịch hẹn/deadline
- Theo dõi thành viên
- Thống kê tổng quan

## Base URL
```
/lecturers/zalo
```

## Authentication
Tất cả endpoints yêu cầu JWT token của giảng viên trong header:
```
Authorization: Bearer <token>
```

---

## Endpoints

### 1. Lấy danh sách nhóm Zalo
**GET** `/lecturers/zalo/groups`

**Response:**
```json
[
  {
    "id": 1,
    "zalo_group_id": "1234567890",
    "name": "Lập trình Python - D16CNTT1",
    "course_code": "CS101",
    "class_code": "D16CNTT1",
    "description": "Nhóm Zalo môn Lập trình Python",
    "is_active": true,
    "member_count": 45,
    "created_at": "2026-03-21T08:00:00"
  }
]
```

---

### 2. Lấy chi tiết nhóm
**GET** `/lecturers/zalo/groups/{group_id}`

**Response:**
```json
{
  "id": 1,
  "zalo_group_id": "1234567890",
  "name": "Lập trình Python - D16CNTT1",
  "course_code": "CS101",
  "class_code": "D16CNTT1",
  "description": "Nhóm Zalo môn Lập trình Python",
  "is_active": true,
  "member_count": 45,
  "created_at": "2026-03-21T08:00:00"
}
```

---

### 3. Lấy danh sách thành viên
**GET** `/lecturers/zalo/groups/{group_id}/members`

**Response:**
```json
[
  {
    "id": 1,
    "student_code": "16T1020001",
    "full_name": "Nguyễn Văn A",
    "zalo_phone": "0901234567",
    "role": "member",
    "joined_at": "2026-03-21T08:00:00"
  }
]
```

---

### 4. Lấy lịch sử chat
**GET** `/lecturers/zalo/groups/{group_id}/messages`

**Query Parameters:**
- `limit` (optional, default=50, max=200): Số lượng tin nhắn
- `offset` (optional, default=0): Vị trí bắt đầu

**Response:**
```json
[
  {
    "id": 1,
    "sender_name": "Nguyễn Văn A",
    "content": "Thầy ơi, em có câu hỏi về bài tập",
    "message_type": "text",
    "is_from_student": true,
    "created_at": "2026-03-21T08:00:00"
  }
]
```

---

### 5. Gửi tin nhắn vào nhóm
**POST** `/lecturers/zalo/groups/{group_id}/messages`

**Request Body:**
```json
{
  "message": "Chào các em! Hôm nay chúng ta sẽ học về..."
}
```

**Response:**
```json
{
  "success": true,
  "message_id": 123,
  "message": "Message sent successfully"
}
```

---

### 6. Lấy danh sách sự kiện/deadline
**GET** `/lecturers/zalo/groups/{group_id}/events`

**Query Parameters:**
- `upcoming_only` (optional, default=true): Chỉ lấy sự kiện sắp tới

**Response:**
```json
[
  {
    "id": 1,
    "title": "Nộp bài tập lớn",
    "event_type": "deadline",
    "event_date": "2026-03-25",
    "event_time": "23:59",
    "description": "Deadline nộp bài tập lớn môn Python",
    "created_at": "2026-03-21T08:00:00"
  }
]
```

**Event Types:**
- `schedule`: Lịch học
- `deadline`: Deadline nộp bài
- `exam`: Lịch thi
- `meeting`: Cuộc họp

---

### 7. Tạo sự kiện/deadline mới
**POST** `/lecturers/zalo/groups/{group_id}/events`

**Request Body:**
```json
{
  "title": "Nộp bài tập lớn",
  "event_type": "deadline",
  "event_date": "2026-03-25",
  "event_time": "23:59",
  "description": "Deadline nộp bài tập lớn môn Python",
  "remind_before_days": 1
}
```

**Response:**
```json
{
  "success": true,
  "event_id": 1,
  "message": "Event created successfully"
}
```

---

### 8. Lấy thống kê tổng quan
**GET** `/lecturers/zalo/stats`

**Response:**
```json
{
  "total_groups": 5,
  "total_members": 225,
  "total_messages": 1543,
  "upcoming_events": 12
}
```

---

## Frontend Implementation Guide

### 1. Trang danh sách nhóm Zalo
**Route:** `/lecturer/zalo-management`

**Features:**
- Hiển thị danh sách nhóm dạng card/table
- Mỗi card hiển thị: tên nhóm, số thành viên, số tin nhắn mới
- Click vào card để xem chi tiết

**API Call:**
```javascript
const response = await fetch('/lecturers/zalo/groups', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});
const groups = await response.json();
```

---

### 2. Trang chi tiết nhóm
**Route:** `/lecturer/zalo-management/{group_id}`

**Tabs:**
1. **Tổng quan**: Thông tin nhóm, số thành viên, thống kê
2. **Chat**: Lịch sử chat + form gửi tin nhắn
3. **Thành viên**: Danh sách sinh viên trong nhóm
4. **Lịch hẹn**: Danh sách events/deadlines + form tạo mới

---

### 3. Tab Chat
**Features:**
- Hiển thị lịch sử chat (scroll để load more)
- Form gửi tin nhắn mới
- Phân biệt tin nhắn từ giảng viên vs sinh viên

**API Calls:**
```javascript
// Load messages
const messages = await fetch(`/lecturers/zalo/groups/${groupId}/messages?limit=50&offset=0`);

// Send message
await fetch(`/lecturers/zalo/groups/${groupId}/messages`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({ message: 'Hello!' })
});
```

---

### 4. Tab Lịch hẹn
**Features:**
- Hiển thị danh sách events dạng timeline/calendar
- Form tạo event mới với các trường:
  - Tiêu đề
  - Loại (schedule/deadline/exam/meeting)
  - Ngày
  - Giờ (optional)
  - Mô tả
  - Nhắc trước bao nhiêu ngày

**API Calls:**
```javascript
// Load events
const events = await fetch(`/lecturers/zalo/groups/${groupId}/events?upcoming_only=true`);

// Create event
await fetch(`/lecturers/zalo/groups/${groupId}/events`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({
    title: 'Nộp bài tập',
    event_type: 'deadline',
    event_date: '2026-03-25',
    event_time: '23:59',
    description: 'Deadline nộp bài tập lớn',
    remind_before_days: 1
  })
});
```

---

### 5. Dashboard Widget
Thêm widget vào dashboard giảng viên hiển thị:
- Số nhóm Zalo đang quản lý
- Số tin nhắn mới chưa đọc
- Số sự kiện sắp tới trong 7 ngày

**API Call:**
```javascript
const stats = await fetch('/lecturers/zalo/stats');
```

---

## UI/UX Recommendations

### Layout
```
┌─────────────────────────────────────────┐
│  Quản lý Zalo                    [+Tạo] │
├─────────────────────────────────────────┤
│                                         │
│  ┌──────────┐  ┌──────────┐           │
│  │ Python   │  │ IoT      │           │
│  │ D16CNTT1 │  │ D16CNTT2 │           │
│  │ 45 SV    │  │ 37 SV    │           │
│  │ 12 msg   │  │ 5 msg    │           │
│  └──────────┘  └──────────┘           │
│                                         │
└─────────────────────────────────────────┘
```

### Chi tiết nhóm
```
┌─────────────────────────────────────────┐
│  ← Lập trình Python - D16CNTT1          │
├─────────────────────────────────────────┤
│  [Tổng quan] [Chat] [Thành viên] [Lịch]│
├─────────────────────────────────────────┤
│                                         │
│  Chat History:                          │
│  ┌───────────────────────────────────┐ │
│  │ Giảng viên: Chào các em!         │ │
│  │ Nguyễn Văn A: Thầy ơi...         │ │
│  └───────────────────────────────────┘ │
│                                         │
│  [Nhập tin nhắn...]          [Gửi]    │
│                                         │
└─────────────────────────────────────────┘
```

---

## Auto-sync Messages (Future Enhancement)
Để đồng bộ tin nhắn từ Zalo thật về database, cần:
1. Webhook từ Zalo (nếu có API chính thức)
2. Hoặc polling định kỳ qua `zalo-agent group history`
3. Worker background để sync messages

**Planned API:**
```
POST /lecturers/zalo/sync-messages
```

---

## Reminder System
Hệ thống tự động nhắc nhở đã được implement trong `zalo_workers.py`:
- `zalo_reminder_worker`: Tự động gửi nhắc nhở khi đến thời gian
- `zalo_event_extractor_worker`: Trích xuất events từ tin nhắn

Workers này đã được start trong `main.py` lifespan.

---

## Testing
1. Restart backend: `python main.py`
2. Test APIs qua Swagger UI: `http://localhost:11620/docs`
3. Hoặc dùng curl:
```bash
# Get groups
curl -H "Authorization: Bearer <token>" http://localhost:11620/lecturers/zalo/groups

# Send message
curl -X POST -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello!"}' \
  http://localhost:11620/lecturers/zalo/groups/1/messages
```

---

## Next Steps
1. ✅ Backend APIs hoàn tất
2. ⏳ Frontend implementation
3. ⏳ Real-time sync messages
4. ⏳ Push notifications cho tin nhắn mới
5. ⏳ Analytics & insights
