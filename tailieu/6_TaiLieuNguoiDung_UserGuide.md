# Tài liệu Người dùng (User Docs)
**Dự án: Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent**

## 1. Giới thiệu chung
Hệ thống Student Advisor giúp số hóa việc học tập tại trường Đại học. Để bắt đầu, chọn phân quyền phù hợp tại trang đăng nhập.
Địa chỉ mặc định trên local: `http://localhost:5173`. Tên miền Production: Phụ thuộc vào Quản trị viên cấp.
Mỗi vai trò (Student, Lecturer, Advisor, Staff, Admin) có một màn hình (Dashboard) riêng.

---

## 2. Hướng dẫn sử dụng cho Sinh viên (Student)
1. **Xem điểm & Môn học**: Mở mục "Học tập" -> "Kết quả học tập" để xem bảng điểm theo tín chỉ tích lũy (GPA). Mở mục "Chương trình chuẩn" để xem roadmap các kỳ.
2. **AI Cố vấn (AI Chat / Voice Chat)**:
   - Click "AI Advisor" trên Sidebar.
   - Nhập tin nhắn hỏi: "Trường hợp nào bị buộc thôi học?". Hệ thống sẽ dò trong quy chế và trả lời.
   - Hỏi cá nhân: "Tôi đang nợ môn nào?". AI sẽ truy xuất CSDL (Database) để trả lời bạn ngay lập tức.
   - Tính năng Voice: Bật Microphone và nói chuyện với trợ lý như con người (dùng công nghệ Text-to-Speech và Speech-to-Text).
3. **Theo dõi Cảnh báo Nguy cơ**: Hệ thống sẽ tự gửi các kế hoạch (Plans) báo hiệu nếu bạn vắng mặt nhiều, nợ học phí quá hạn, hoặc có nguy cơ điểm thấp.

---

## 3. Hướng dẫn sử dụng cho Giảng viên (Lecturer)
1. **Lớp chuyên môn**: Truy cập "Quản lý lớp học phần" để lấy danh sách sinh viên. Thực hiện nhập điểm danh hoặc ghi nhận vi phạm.
2. **AI Hỗ trợ & Zalo Tool**: Giảng viên có thể vào "Zalo Management". AI sẽ hỗ trợ "Auto Create Zalo Group" dựa trên danh sách SĐT khai báo của lớp, cấp Link Zalo/Mã QR cho sinh viên gia nhập không cần kết bạn thủ công.
3. **Tạo Bài Kiểm tra (Quiz) tự động**: Giảng viên upload Slide PDF bài giảng. Nhấn tính năng "Tạo đề bằng AI". Máy học sẽ sinh ra n câu hỏi trắc nghiệm (A,B,C,D) kèm đáp án để dùng online thay vì giảng viên phải biên soạn.

---

## 4. Hướng dẫn sử dụng cho Cố vấn học tập (Advisor)
1. **Quản lý Lớp sinh hoạt**: Chọn Lớp quản lý (VD: D21A).
2. **Dashboard nguy cơ (At-Risk)**: Xem thống kê các bạn có GPA < 1.0 (Bị cảnh cáo học vụ), Vắng mặt > 20% thông qua biểu đồ tự động.
3. **Ghi chép Advising Session**: Khi tư vấn 1:1, cố vấn gọi sinh viên lên và note lại nội dung tư vấn vào hệ thống làm bằng chứng (Evidence) gửi đến Khoa/Trường.

---

## 5. Hướng dẫn sử dụng cho Giáo vụ & Admin (Staff / Admin)
1. **Chương trình Đào tạo**: Tạo bộ chương trình chuẩn (Import Excel các môn tiên quyết).
2. **Data Import (Admin)**: Upload file danh sách điểm Excel, danh sách sinh viên nhập học từ phòng đào tạo vào hệ thống bằng 1-Click.
3. **Vector / RAG Knowledge**: Up các văn bản mới nhất của nhà trường (tăng học phí, luật mới) vào `Vector Index` để AI "học" ngay tài liệu mới.

---

## 6. FAQ (Câu hỏi thường gặp)
- **Q: Tại sao tôi hỏi AI nhưng AI không trả lời?**
  - A: Có thể API Key (Gemini/OpenRouter) của hệ thống đã quá giới hạn yêu cầu (Rate Limit). Vui lòng gửi khiếu nại tới Admin để nạp thêm hạn mức.
- **Q: Sai sót điểm trên trang hệ thống so với website gốc trường?**
  - A: Hệ thống dựa trên các đợt Import của Phòng Đào Tạo. Điểm sẽ update muộn hơn trường 1-2 ngày, nếu cần gấp liên hệ Giáo vụ.
- **Q: Mật khẩu bị quên làm sao lấy lại?**
  - A: Chọn "Quên mật khẩu" ở trang Login. Khuyến cáo kiểm tra SĐT đã đăng ký để nhận mã OTP khôi phục.
