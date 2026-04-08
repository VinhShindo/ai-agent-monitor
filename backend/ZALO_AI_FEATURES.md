# Zalo AI Features - Tính năng AI cho Quản lý Zalo

## 🎯 Tổng quan

Hệ thống AI tự động cho Zalo Management với 2 tính năng chính:

1. **AI Event Extractor** - Trích xuất lịch hẹn từ tin nhắn
2. **Reminder Worker** - Gửi tin nhắn nhắc nhở tự động

---

## 📅 1. AI Event Extractor

### Chức năng
- Quét tin nhắn trong nhóm Zalo
- Sử dụng Gemini AI để phân tích ngữ nghĩa tiếng Việt
- Tự động tạo sự kiện/deadline từ tin nhắn

### Các loại sự kiện được nhận diện
- ⏰ **Deadline**: Hạn nộp bài, deadline dự án
- 📝 **Exam**: Lịch thi, kiểm tra
- 📅 **Schedule**: Lịch học, buổi học
- 👥 **Meeting**: Cuộc họp, gặp mặt

### Ví dụ tin nhắn được nhận diện

```
"Nhắc nhở: Deadline nộp bài tập lớn là 25/3 lúc 23:59 nhé các bạn!"
→ Tạo event: Nộp bài tập lớn, 25/03/2026, 23:59, type=deadline

"Tuần sau thứ 2 có thi giữa kỳ môn IoT"
→ Tạo event: Thi giữa kỳ IoT, [thứ 2 tuần sau], type=exam

"Mai 9h họp nhóm ở phòng 301"
→ Tạo event: Họp nhóm, [ngày mai], 09:00, type=meeting
```

### Xử lý ngày thông minh
- "mai" → ngày mai
- "tuần sau" → +7 ngày
- "thứ 2" → thứ 2 tuần này/sau
- "cuối tháng" → ngày cuối tháng
- "15/3" → 15/3 năm nay

### API Endpoint

```http
POST /lecturers/zalo/groups/{group_id}/scan-events
```

**Response:**
```json
{
  "success": true,
  "events_found": 3,
  "events": [
    {
      "id": 1,
      "title": "Nộp bài tập lớn",
      "event_type": "deadline",
      "event_date": "2026-03-25",
      "event_time": "23:59"
    }
  ],
  "message": "Đã quét và tìm thấy 3 sự kiện từ tin nhắn"
}
```

### Cách sử dụng

**Từ Frontend:**
1. Vào chi tiết nhóm Zalo
2. Tab "Lịch hẹn"
3. Click nút "✨ Quét AI"
4. Hệ thống sẽ quét 100 tin nhắn gần nhất

**Từ Code:**
```python
from app.services.event_extractor import event_extractor

# Quét một nhóm
events = await event_extractor.process_group_messages(db, group_id, limit=100)

# Quét tất cả nhóm
results = await event_extractor.scan_all_groups(db)
```

---

## 🔔 2. Reminder Worker

### Chức năng
- Chạy background liên tục (mỗi 5 phút)
- Tạo reminder cho sự kiện mới
- Gửi tin nhắn nhắc nhở vào nhóm Zalo đúng thời gian

### Cấu hình nhắc nhở
- **Nhắc trước**: 15 phút → 1 tuần
- **Tần xuất**: Một lần, hàng ngày, hàng tuần, hàng tháng

### Format tin nhắn nhắc nhở

```
📝 NHẮC NHỞ SỰ KIỆN

📌 Nộp bài tập lớn

🗓️ Ngày: 25/03/2026
🕐 Giờ: 23:59
⏱️ CÒN 2 GIỜ NỮA

📝 Chi tiết:
Nộp bài tập lớn môn Lập trình IoT

⚠️ Đừng quên nhé!
```

### Chạy Worker

**Cách 1: Chạy thủ công**
```bash
cd backend
python run_reminder_worker.py
```

**Cách 2: Chạy như service (Windows)**
```powershell
# Tạo scheduled task chạy khi khởi động
# Hoặc dùng NSSM để tạo Windows Service
```

**Cách 3: Trigger thủ công từ API**
```http
POST /lecturers/zalo/send-reminders
```

### Workflow

```
1. Mỗi 5 phút:
   ├─ Tạo reminder cho event mới
   ├─ Kiểm tra reminder đến hạn
   └─ Gửi tin nhắn vào Zalo

2. Khi tạo event:
   ├─ Tính thời gian nhắc = event_time - remind_before_minutes
   ├─ Tạo ZaloReminder record
   └─ Worker sẽ tự động gửi khi đến giờ

3. Khi gửi reminder:
   ├─ Format tin nhắn đẹp
   ├─ Gửi qua zalo-agent CLI
   ├─ Đánh dấu đã gửi
   └─ Log kết quả
```

---

## 🔧 Cấu hình

### Database Schema

**ZaloEvent** - Bảng sự kiện
```sql
- id: INTEGER PRIMARY KEY
- group_id: INTEGER (FK)
- title: VARCHAR(255)
- event_type: VARCHAR(50)
- event_date: DATE
- event_time: VARCHAR(20)
- description: TEXT
- remind_before_minutes: INTEGER (60 = 1 giờ)
- recurrence: VARCHAR(20) (once/daily/weekly/monthly)
- created_at: DATETIME
```

**ZaloReminder** - Bảng nhắc nhở
```sql
- id: INTEGER PRIMARY KEY
- group_id: INTEGER (FK)
- event_id: INTEGER (FK)
- title: VARCHAR(255)
- remind_at: DATETIME
- message: TEXT
- sent: BOOLEAN
- sent_at: DATETIME
- created_at: DATETIME
```

**ZaloMessage** - Bảng tin nhắn
```sql
- extracted_events: JSON (lưu kết quả AI extract)
```

### Environment Variables

```env
# Gemini AI (cho event extraction)
GEMINI_API_KEY=your_gemini_api_key

# Zalo Agent CLI phải được cài đặt
# Kiểm tra: zalo-agent --version
```

---

## 📊 Monitoring & Logs

### Logs quan trọng

```python
# Event Extractor
"Extracted {n} events from message"
"Created event: {title} on {date}"
"Event already exists: {title}"

# Reminder Worker
"🔄 Running reminder worker..."
"✅ Worker completed: {created} reminders created, {sent} sent"
"✅ Sent reminder to group {group_id}"
"❌ Failed to send to group {group_id}"
```

### Kiểm tra hoạt động

```bash
# Xem log worker
tail -f backend/logs/reminder_worker.log

# Test gửi reminder thủ công
curl -X POST http://localhost:11620/lecturers/zalo/send-reminders \
  -H "Authorization: Bearer YOUR_TOKEN"

# Test quét events
curl -X POST http://localhost:11620/lecturers/zalo/groups/1/scan-events \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 🎯 Best Practices

### 1. Event Extraction
- Quét định kỳ (1 lần/ngày) để không bỏ sót
- Quét sau khi có nhiều tin nhắn mới
- Review events được tạo tự động

### 2. Reminders
- Đặt thời gian nhắc hợp lý (1-2 giờ trước)
- Không spam - chỉ nhắc 1 lần
- Kiểm tra worker đang chạy

### 3. Performance
- Limit số tin nhắn quét (50-100)
- Cache kết quả AI trong message.extracted_events
- Không quét lại tin nhắn đã xử lý

---

## 🐛 Troubleshooting

### Vấn đề: AI không trích xuất được event

**Nguyên nhân:**
- Tin nhắn không có từ khóa liên quan
- Ngày tháng không rõ ràng
- Gemini API key không hợp lệ

**Giải pháp:**
- Kiểm tra GEMINI_API_KEY
- Viết tin nhắn rõ ràng hơn: "Deadline 25/3 lúc 23:59"
- Xem log để debug

### Vấn đề: Reminder không được gửi

**Nguyên nhân:**
- Worker không chạy
- zalo-agent CLI không hoạt động
- Thời gian nhắc đã qua

**Giải pháp:**
- Kiểm tra worker: `ps aux | grep reminder_worker`
- Test CLI: `zalo-agent msg send -t 1 GROUP_ID "test"`
- Xem bảng zalo_reminders

### Vấn đề: Tin nhắn bị trùng

**Nguyên nhân:**
- Quét nhiều lần
- Không check event đã tồn tại

**Giải pháp:**
- Hệ thống đã check duplicate
- Nếu vẫn trùng, xóa trong DB

---

## 📈 Future Improvements

1. **Smart Scheduling**
   - Học pattern từ lịch sử
   - Gợi ý thời gian tốt nhất

2. **Multi-language**
   - Hỗ trợ tiếng Anh
   - Detect ngôn ngữ tự động

3. **Advanced AI**
   - Phân loại độ ưu tiên
   - Gợi ý deadline dựa trên workload

4. **Integration**
   - Sync với Google Calendar
   - Export to iCal

---

## 📞 Support

Nếu có vấn đề, check:
1. Logs trong `backend/logs/`
2. Database tables: `zalo_events`, `zalo_reminders`
3. Gemini AI quota
4. Zalo CLI connection

**Happy automating! 🚀**
