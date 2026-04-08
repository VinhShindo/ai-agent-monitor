# BÁO CÁO PHÂN TÍCH: ỨNG DỤNG VÀ CẢI TIẾN MÔ HÌNH REACT TRONG HỆ THỐNG DNU-AIMAS

Tài liệu này trình bày sự so sánh giữa mô hình gốc trong bài báo học thuật **"ReAct: Synergizing Reasoning and Acting in Language Models" (2022)** và cách thức hệ thống **Hệ thống Cố vấn Học tập (Student Advisor System)** đã áp dụng cũng như mở rộng, cải tiến để phù hợp với môi trường phần mềm thực tế.

---

## 1. Tóm tắt Mô hình gốc: ReAct (2022) là gì?

Trước ReAct, các mô hình AI ngôn ngữ (LLM) thường gặp hai vấn đề:
- Chỉ suy luận (Reasoning) mà không hành động được (dẫn đến bị "ảo giác" - nói sai sự thật).
- Chỉ hành động (Acting) mà không suy nghĩ kỹ kế hoạch.

**Giải pháp của ReAct:** Gộp cả hai lại thành một vòng lặp liên tục:
1. **[Thought] (Suy nghĩ):** AI phân tích vấn đề và quyết định cần làm gì tiếp theo.
2. **[Action] (Hành động):** AI gọi một công cụ bên ngoài (ví dụ: tìm kiếm Wikipedia).
3. **[Observation] (Quan sát):** AI nhận kết quả từ công cụ trả về.
4. Lặp lại quá trình trên cho đến khi tự tin đưa ra câu trả lời cuối cùng **[Finish]**.

---

## 2. Hệ thống DNU-AIMAS đã ÁP DỤNG ReAct như thế nào?

Hệ thống của bạn đã kế thừa hoàn hảo mô hình lý thuyết này vào thực tiễn quản lý giáo dục đại học:

*   **Vòng lặp Suy luận - Hành động (ReAct Loop):** Kế thừa đúng mô hình `ITERATION`. Khi sinh viên hỏi *"Tôi có bị cấm thi không?"*, AI chạy chuỗi Thought ➡️ Gọi Tool (Action) ➡️ Lấy Data (Observation) ➡️ Trả lời.
*   **Môi trường tương tác (External Knowledge):** Nếu bài báo ReAct chỉ tìm kiếm trên Wikipedia, hệ thống của bạn sở hữu một **Tool Registry (Kho công cụ)** đồ sộ bao gồm: các hàm SQL đọc Database (điểm, lịch học), các hàm tính toán GPA, và hệ thống truy xuất RAG (ChromaDB) để đọc quy chế nhà trường.
*   **Tính Diễn giải & Minh bạch:** Kế thừa tinh thần "Hiển thị luồng suy nghĩ cho con người xem". Giao diện Frontend (`StreamingReActDisplay`) hiển thị rõ ràng từng bước AI đang xử lý (Ví dụ: *"Đang gọi công cụ: quản lý dữ liệu..."*).

---

## 3. Những bước CẢI TIẾN VƯỢT TRỘI của hệ thống

Hệ thống của bạn không chỉ dừng lại quy mô "thử nghiệm" của bài báo, mà đã nâng cấp thành một hệ thống **Enterprise (Sản phẩm thực tế)** với 5 cải tiến lớn:

### 🌟 3.1. Chuyển từ "Đơn tác tử" sang "Đa tác tử" (Multi-Agent)
*   **Bản gốc:** Chỉ dùng một AI duy nhất cáng đáng mọi việc, dẫn đến dễ bị bối rối khi có quá nhiều công cụ.
*   **Cải tiến:** Sử dụng **Router Agent (Người điều phối)** đứng ngoài. Khi có câu hỏi, Router sẽ điều tiết về các khoang chuyên biệt: *Analytics Agent (Phân tích), Academic Agent (Học thuật), Schedule Agent (Xếp lịch)*. Cách này thu hẹp ngữ cảnh, giúp AI ít lỗi và xử lý thần tốc hơn.

### 🌟 3.2. Từ "Thụ động" (Reactive) lên "Chủ động" (Proactive)
*   **Bản gốc:** Chỉ hoạt động khi người dùng đặt câu hỏi.
*   **Cải tiến:** Tích hợp các **Background Workers (Tác tử chạy ngầm)** như `GoalTracker`, `OpportunityDetector`. AI tự động rà quét dữ liệu sinh viên 24/7. Nếu phát hiện sinh viên rớt môn, AI tự động kích hoạt vòng lặp ReAct và đẩy thông báo cảnh báo qua Zalo mà không cần ai hỏi.

### 🌟 3.3. Tích hợp Cơ chế Bộ nhớ (Hybrid Memory)
*   **Bản gốc:** Không có bộ nhớ dài hạn qua nhiều phiên chat, AI sẽ "quên" ngay rào cản cá nhân.
*   **Cải tiến:** Sở hữu `MemoryExtractor` tự động lọc ra các sở thích/tình trạng người dùng (Ví dụ: *"Chỉ học buổi chiều"*). Lần trò chuyện sau, dữ liệu này lập tức được nạp lại giúp AI cá nhân hóa lịch trình học ngay từ đầu.

### 🌟 3.4. Rào chắn An toàn (Human-in-the-Loop)
*   **Bản gốc:** Hành động được thực thi trực tiếp, dễ nguy hiểm nếu AI làm sai.
*   **Cải tiến:** Cài tool `queue_action` (Hàng đợi phê duyệt). Khi AI muốn làm hành động thay đổi DB (Hủy môn học, gửi SMS trừ tiền), nó chỉ tạo ra yêu cầu chờ. **Cố vấn hoặc Giảng viên phải bấm nút [Duyệt] trên giao diện** thì tiến trình mới chạy. An toàn tuyệt đối.

### 🌟 3.5. Biến "Text" thành "UI Dynamic Widgets" (Giao diện động)
*   **Bản gốc:** Trả về văn bản đơn thuần chữ.
*   **Cải tiến:** Trả payload JSON cho Frontend. Bất kỳ suy luận nào của Agent cũng kích hoạt vẽ ra các **Widgets trực quan**: *Thẻ mục tiêu, Biểu đồ tiến độ, Checklist kế hoạch, hoặc Trích dẫn nguồn (Citations)*. 

---

## 4. Góp ý Kiến trúc Kỹ thuật (Định hướng nâng cấp)

Mặc dù ý tưởng kiến trúc rất tân tiến, nhưng phần **code vận hành ReAct hiện tại đang bám chặt cách làm thủ công của năm 2022**, dẫn đến rủi ro về kỹ thuật. Các điểm cần cấu trúc lại trong tương lai:

| Vấn đề hiện tại trong Code backend | Giải pháp khắc phục đề xuất |
| :--- | :--- |
| **Parsing bằng Regex dễ lỗi:** Bóc tách `Thought:`, `Action:` bằng chuỗi regex dễ làm AI sập nếu nói thiếu dấu hay sinh sai cấu trúc. | ➡️ **Native Tool Calling:** Sử dụng chuẩn *Function Calling* cung cấp sẵn từ OpenAI/Gemini API, AI sẽ trả về thẳng file JSON chuẩn xác chuẩn bị sẵn cho function. |
| **Token Explosion (Phình to chuỗi lệnh):** Nhồi lại chuỗi quan sát của vòng lặp cũ theo dạng text thô nối đuôi nhau khiến Prompt quá dài, làm AI bị nhiễu. | ➡️ **Message Roles:** Đẩy kết quả Tool vào mảng Message History bằng cấu trúc `role: "tool"` riêng biệt thay vì ghép chuỗi thủ công. |
| **Lỗ hổng IDOR (Truy cập chéo thẻ):** Logic đang cho phép LLM truyền `student_id` và gọi DB nếu thiếu bảo vệ. | ➡️ **Cưỡng chế ghi đè (Force Override):** Ở tầng gọi hàm (Tool Execution), hãy luôn ưu tiên viết đè `user_id` hiện tại của phiên Login vào trước khi chạy hàm để ngăn việc hacker ép LLM tra cứu điểm người khác. |

---
*Tài liệu tóm tắt phục vụ cho việc làm Báo cáo Nghiên cứu Khoa học / Đồ án Tốt nghiệp (NCKH 2026).*
