# Tài liệu Phân tích & Thiết kế (Design Docs)
**Dự án: Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent**

## 1. Mở đầu chung (Introduction)
Tài liệu định nghĩa rõ các yêu cầu về nghiệp vụ (SRS) và các lựa chọn thiết kế kỹ thuật, luồng xử lý (flows), kiến trúc cơ sở dữ liệu.

## 2. Software Requirements Specification (SRS)
### Functional Requirements (Yêu cầu chức năng)
- **FR_01 (Xác thực)**: Hệ thống phải hỗ trợ đăng nhập qua Username/Password. Phân quyền chặt chẽ Role (Student, Lecturer, Advisor, Staff, Admin).
- **FR_02 (Quản lý Học vụ)**: Phải nhập được CTĐT, Quản lý điểm môn học, Tính chuẩn GPA tích lũy, Hiển thị TKB.
- **FR_03 (Trí tuệ nhân tạo)**: Text-chat & Voice-chat. Hỗ trợ RAG để truy vấn sổ tay sinh viên. Tự động nhắc nhở Zalo / TKB.
- **FR_04 (Dự đoán Học thuật)**: Dự tính khả năng rớt, khả năng đạt tốt nghiệp, phân loại sinh viên "At-Risk".

### Non-Functional Requirements (Yêu cầu phi chức năng)
- **Performance**: API phản hồi dưới 200ms (ngoại trừ Call AI/LLM phụ thuộc bên thứ 3). Trang web Frontend render không chặn (React Query caching).
- **Security**: Mật khẩu mã hóa Hash bcrypt. Các API nhạy cảm yêu cầu valid JWT Token, phân quyền theo decorators. Chống AI Agent Injection.
- **Reliability**: Hệ thống AI Workers phải phục hồi tự động (Task Runner) nếu LLM Provider bị sập.

---

## 3. System Design Document

### 3.1 Cấu trúc chung
Hệ thống phân tách SPA (Single Page Application) frontend và REST API backend. Các background task (Agent Plan/Goal) chạy song song với Main Event Loop của ASGI (FastAPI).

### 3.2 Database Design (Entity Relationship)
Các thực thể chính:
- **Users**: Admin, Staff, Lecturer, Advisor, Student.
- **Curriculum (Chương trình đào tạo)**: Major (Ngành), Cohort (Khóa), Course (Môn học), CoursePrerequisite (Môn tiên quyết).
- **Academic**: Term (Học kỳ), Class (Lớp sinh hoạt), Section (Lớp học phần), Enrollment (Đăng ký học), Grade (Điểm).
- **Agent Intelligence**: Goal, Plan, Action, Memory, AuditLog.
- **Social/Communications**: ChatMessage, ZaloGroup, Notification.

### 3.3 Flow xử lý AI Agent (Multi-Agent v3.0)
1. **Goal Tracker Worker**: Định kỳ (ví dụ mỗi đêm 2h sáng), Worker quét Database tìm sinh viên GPA < 2.0. Nó sinh ra một mục tiêu `Improve_GPA`.
2. **Plan Executor Worker**: Nhận `Improve_GPA` goal, gọi **Planning Agent** (LLM) để chia ra thành steps: [1] Cảnh báo sinh viên, [2] Báo cáo cố vấn, [3] Tạo lịch học lại.
3. **Action Executor Worker**: Thực thi từng step. Nếu là nhắn Zalo, nó gọi Zalo API trigger. Nếu là hiển thị thông báo, nó write vào bảng `Notification`.

### 3.4 API Design
- Thiết kế chuẩn RESTful với routing phân tầng:
  - `/api/students/{id}/grades` (GET: Lấy điểm)
  - `/api/v2/goals/{id}` (GET: Lấy AI Goal)
- Chuẩn giao tiếp:
  - Request format: `application/json` (Multipart form-data cho files).
  - Response format chuẩn: `{"data": {...}, "message": "Success", "status_code": 200}` hoặc lỗi 4xx/5xx rõ ràng.

---

## 4. UI/UX Design

### 4.1 Triết lý thiết kế (Design Philosophy)
- Sử dụng shadcn-ui + TailwindCSS tạo vẻ ngoài Minimalist, Clean, High Contrast.
- Darkmode/Lightmode first class citizen.
- Animation: Framer Motion dùng cho các page transition và UI components như sidebar expand/collapse.

### 4.2 User Flow tiêu biểu (Sinh viên chat với AI / Roadmap)
1. User click "AI Advisor" widget.
2. Sidebar chat mở ra (socket/polling fetch previous messages).
3. User gửi text, hiển thị "AI is typing...".
4. Dưới Backend: `Semantic Router` nhận dạng Intent -> Nếu hỏi về CTĐT, route qua `RAG Tool`. Nếu hỏi điểm cá nhân, route qua `SQL Tool`.
5. LLM trả về JSON + Markdown Text.
6. Frontend dùng `react-markdown` để render bảng, highlight keywords.
