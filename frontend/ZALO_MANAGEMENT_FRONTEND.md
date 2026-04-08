# Zalo Management Frontend - Hướng dẫn sử dụng

## Tổng quan
Hệ thống quản lý Zalo cho giảng viên đã được implement hoàn chỉnh với đầy đủ tính năng.

## Files đã tạo

### 1. Service Layer
**File:** `src/services/zalo.service.ts`
- Xử lý tất cả API calls liên quan đến Zalo
- Interfaces cho ZaloGroup, ZaloMember, ZaloMessage, ZaloEvent
- Methods: getGroups, getGroupDetail, getGroupMembers, getGroupMessages, sendMessage, getGroupEvents, createEvent, getStats

### 2. Pages

#### a. Danh sách nhóm Zalo
**File:** `src/pages/lecturer/LecturerZaloManagement.tsx`
**Route:** `/lecturer/zalo`

**Features:**
- Hiển thị thống kê tổng quan (4 cards)
- Danh sách nhóm Zalo dạng grid cards
- Click vào card để xem chi tiết
- Button "Tạo nhóm mới" (redirect đến AI Assistant)

#### b. Chi tiết nhóm Zalo
**File:** `src/pages/lecturer/LecturerZaloDetail.tsx`
**Route:** `/lecturer/zalo/:groupId`

**Features:**
- 4 tabs: Tổng quan, Chat, Thành viên, Lịch hẹn
- **Tab Tổng quan:** Thông tin nhóm + thống kê
- **Tab Chat:** Lịch sử chat + form gửi tin nhắn
- **Tab Thành viên:** Danh sách sinh viên trong nhóm
- **Tab Lịch hẹn:** Danh sách events + form tạo event mới

### 3. Routes
**File:** `src/App.tsx`
- Added imports cho LecturerZaloManagement và LecturerZaloDetail
- Added routes:
  - `/lecturer/zalo` → LecturerZaloManagement
  - `/lecturer/zalo/:groupId` → LecturerZaloDetail

### 4. Navigation
**File:** `src/components/layout/AppSidebar.tsx`
- Added "Quản lý Zalo" menu item trong section "Hỗ trợ"
- Icon: MessageSquareText

---

## Cách sử dụng

### 1. Khởi động
```bash
cd frontend
npm install  # Nếu cần
npm run dev
```

### 2. Truy cập
1. Login với tài khoản giảng viên
2. Vào menu "Hỗ trợ" → "Quản lý Zalo"
3. Xem danh sách nhóm hoặc tạo nhóm mới

### 3. Tạo nhóm mới
- Click "Tạo nhóm mới" → Redirect đến AI Assistant
- Nói với AI: "Tạo nhóm Zalo cho môn [Tên môn] cho lớp [Mã lớp]"
- AI sẽ tạo nhóm và hiển thị kết quả

### 4. Quản lý nhóm
- Click vào card nhóm để xem chi tiết
- Chuyển giữa các tabs để xem thông tin khác nhau
- Gửi tin nhắn trong tab Chat
- Tạo lịch hẹn trong tab Lịch hẹn

---

## UI Components sử dụng

### shadcn/ui components
- Card, CardContent, CardDescription, CardHeader, CardTitle
- Button
- Badge
- Tabs, TabsContent, TabsList, TabsTrigger
- Textarea
- Input
- Label
- Select, SelectContent, SelectItem, SelectTrigger, SelectValue
- Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger
- useToast hook

### Icons (lucide-react)
- Loader2, Users, MessageSquare, Calendar, Plus, Send, ArrowLeft

---

## API Integration

### Endpoints được sử dụng
```typescript
// Get all groups
GET /lecturers/zalo/groups

// Get group detail
GET /lecturers/zalo/groups/{id}

// Get members
GET /lecturers/zalo/groups/{id}/members

// Get messages
GET /lecturers/zalo/groups/{id}/messages?limit=50&offset=0

// Send message
POST /lecturers/zalo/groups/{id}/messages
Body: { message: string }

// Get events
GET /lecturers/zalo/groups/{id}/events?upcoming_only=true

// Create event
POST /lecturers/zalo/groups/{id}/events
Body: {
  title: string,
  event_type: 'schedule' | 'deadline' | 'exam' | 'meeting',
  event_date: string,
  event_time?: string,
  description?: string,
  remind_before_days?: number
}

// Get stats
GET /lecturers/zalo/stats
```

---

## Styling

### Tailwind Classes
- Container: `container mx-auto p-6 space-y-6`
- Grid: `grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4`
- Flex: `flex items-center justify-between`
- Text: `text-3xl font-bold`, `text-muted-foreground`
- Hover: `hover:shadow-lg transition-shadow`
- Cursor: `cursor-pointer`

### Color Scheme
- Primary: Tin nhắn từ giảng viên
- Muted: Tin nhắn từ sinh viên
- Event types:
  - Schedule: `bg-blue-500`
  - Deadline: `bg-red-500`
  - Exam: `bg-orange-500`
  - Meeting: `bg-green-500`

---

## Features đã implement

### ✅ Hoàn thành
1. Danh sách nhóm Zalo với stats
2. Chi tiết nhóm với 4 tabs
3. Lịch sử chat với scroll
4. Gửi tin nhắn real-time
5. Danh sách thành viên
6. Quản lý lịch hẹn/deadline
7. Tạo event với form đầy đủ
8. Responsive design
9. Loading states
10. Error handling với toast

### ⏳ Có thể mở rộng
1. Real-time message sync (WebSocket)
2. Push notifications
3. File upload trong chat
4. Emoji picker
5. Message reactions
6. Search messages
7. Filter events by type
8. Export chat history
9. Analytics dashboard
10. Bulk message sending

---

## Testing

### Manual Testing Checklist
- [ ] Login với tài khoản giảng viên
- [ ] Xem danh sách nhóm Zalo
- [ ] Click vào nhóm để xem chi tiết
- [ ] Chuyển giữa các tabs
- [ ] Gửi tin nhắn trong tab Chat
- [ ] Xem danh sách thành viên
- [ ] Tạo event mới
- [ ] Kiểm tra responsive trên mobile
- [ ] Kiểm tra error handling (network error)
- [ ] Kiểm tra loading states

---

## Troubleshooting

### Lỗi thường gặp

1. **"Cannot read property 'map' of undefined"**
   - Nguyên nhân: Data chưa load xong
   - Giải pháp: Đã có loading state và null checks

2. **"Network Error"**
   - Nguyên nhân: Backend chưa chạy hoặc CORS
   - Giải pháp: Kiểm tra backend đang chạy ở port 11620

3. **"Unauthorized"**
   - Nguyên nhân: Token hết hạn
   - Giải pháp: Login lại

4. **Tin nhắn không hiển thị**
   - Nguyên nhân: Chưa reverse messages array
   - Giải pháp: Đã reverse trong code

---

## Next Steps

### Phase 1: Polish (Hiện tại)
- ✅ Basic UI/UX
- ✅ Core features
- ✅ Error handling

### Phase 2: Enhancement
- [ ] Real-time sync
- [ ] Better chat UI (bubbles, timestamps)
- [ ] File attachments
- [ ] Rich text editor

### Phase 3: Advanced
- [ ] Analytics & insights
- [ ] AI-powered features
- [ ] Integration với calendar
- [ ] Export reports

---

## Support
Nếu có vấn đề, kiểm tra:
1. Backend đang chạy: `http://localhost:11620/docs`
2. Frontend đang chạy: `http://localhost:5173`
3. Browser console cho errors
4. Network tab cho API calls

---

## Conclusion
Hệ thống Zalo Management đã hoàn chỉnh và sẵn sàng sử dụng! 🎉
