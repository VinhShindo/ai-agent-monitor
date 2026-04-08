# Tài liệu Tổng quan Sản phẩm (Product Overview)
**Dự án: Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent (Student Advisor System)**
**Phiên bản:** NCKH 2026

## 1. Product Overview (Tổng quan Hệ thống)
Hệ thống Cố vấn Học tập thông minh là một nền tảng chuyển đổi số toàn diện dành cho các trường đại học, kết hợp giữa quản lý học vụ truyền thống (SIS - Student Information System) và công nghệ Trí tuệ Nhân tạo hiện đại (Multi-Agent System v3.0, RAG, Machine Learning). Hệ thống giúp tự động hóa quá trình tư vấn học tập, dự báo nguy cơ nghỉ học/trượt môn, lập kế hoạch học tập, và quản lý lịch trình cho hàng ngàn sinh viên cùng lúc, hoạt động 24/7.

### Mục tiêu hệ thống
- **Cá nhân hóa lộ trình học tập**: Cung cấp cố vấn AI riêng biệt cho từng sinh viên, giúp lên kế hoạch đăng ký môn học và theo dõi tiến độ tốt nghiệp.
- **Phát hiện sớm rủi ro (Early Warning System)**: Dự đoán sinh viên có nguy cơ rớt môn hoặc bị buộc thôi học thông qua ML Model, từ đó báo động cho Cố vấn học tập (Advisor).
- **Tự động hóa tác vụ**: Giảm tải khối lượng công việc cho giảng viên, cố vấn (nhắc nhở lịch, giải đáp quy chế, quản lý lớp qua Zalo).
- **Kết nối tập trung**: Tạo một không gian giao tiếp đồng nhất giữa Sinh viên, Giảng viên, Cố vấn, Giáo vụ và Admin.

### Đối tượng sử dụng
Hệ thống hỗ trợ 5 phân quyền (Role) chính:
1. **Sinh viên (Student)**: Xem điểm, TKB, hỏi đáp AI, lập kế hoạch, nhận cảnh báo.
2. **Giảng viên (Lecturer)**: Xem TKB, quản lý lớp/điểm/điểm danh, dùng AI tạo quiz, nhắc nhở Zalo, nhận phân tích lớp.
3. **Cố vấn học tập (Advisor)**: Quản lý danh sách sinh viên rủi ro, theo dõi tiến độ toàn lớp, họp tư vấn.
4. **Giáo vụ (Staff)**: Quản lý chương trình đào tạo, môn học, phân công giảng dạy, học phí.
5. **Quản trị viên (Admin)**: Quản lý accounts, phân quyền, cấu hình AI/Vector Database, giám sát hệ thống agent.

### Use case chính
- Sinh viên chat với AI qua text/voice để hỏi về học vụ, luật lệ.
- Hệ thống tự động quét dữ liệu sinh viên ban đêm (GoalTracker, OpportunityDetector) để sinh ra lời khuyên.
- AI tự động tương tác qua Zalo (nhắc lịch, thông báo điểm).
- Giáo vụ import file excel từ hệ thống trường, import chương trình đào tạo.

---

## 2. System Architecture (Kiến trúc hệ thống)

Hệ thống được thiết kế theo mô hình **Client-Server kiến trúc Micro-services thu nhỏ** kết hợp với **Event-Driven cho AI Workers**.

```text
[ Người dùng (Sinh viên, Giảng viên...) ]
        |
        +-- (Zalo App) --> Zalo OA API --> [ Backend ]
        |
    [ Frontend (React + Vite) ] --> REST API --> [ Backend (FastAPI) ]
                                                     |
    +------------------------------------------------+
    |
    +-- [ PostgreSQL / SQLite ] (Dữ liệu chính)
    |
    +-- [ ChromaDB ] (Vector DB cho RAG)
    |
    +-- [ Background Workers ] (Goal, Plan, Memory, Zalo Reminder)
            |
            +-- [ LangGraph / LangChain ] --> [ LLM (Gemini, OpenRouter) ]
            +-- [ ML Models (XGBoost/TensorFlow) ] --> Dự đoán học thuật
```

---

## 3. Tech Stack
- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS, shadcn-ui, React Router, React Query, Recharts, React Flow.
- **Backend**: Python 3.x, FastAPI, Uvicorn, SQLAlchemy (ORM), Alembic.
- **Database**: SQLite (Async) / PostgreSQL, ChromaDB (Vector DB).
- **AI/ML Core**: LangGraph, LangChain, Google Generative AI (Gemini APIs), HuggingFace Transformers, scikit-learn, XGBoost, TensorFlow.
- **Integrations**: Google Workspace (Calendar, Docs, Sheets, Gmail), Zalo OA API.

---

## 4. Feature List (Danh sách toàn bộ chức năng)

1. **Sinh viên (Student)**
   - Dashboard: TKB, Điểm, Tổng quan tín chỉ.
   - Học tập: Kết quả học tập chi tiết, Chương trình chuẩn, Đăng ký môn.
   - Tài chính: Xem học phí, Lịch sử đóng.
   - AI Advisor: Chatbot text/voice (Hybrid Memory), Đề xuất kế hoạch học tập, Dự đoán học thuật.
   - Xã hội: Social Chat, Group Chat.
2. **Giảng viên (Lecturer)**
   - Quản lý giảng dạy: Danh sách lớp học phần, Điểm danh, Nhập điểm.
   - Tiện ích AI: AI tạo Quiz tự động từ PDF, Quản lý nhóm Zalo tự động cho lớp.
3. **Cố vấn học tập (Advisor)**
   - Quản lý lớp: Cảnh báo sinh viên rủi ro, Xem phổ điểm toàn lớp, Đặt lịch hẹn cố vấn.
   - Trợ lý AI: Tổng hợp báo cáo sinh viên rủi ro qua AI, Đề xuất phương án hỗ trợ.
4. **Giáo vụ (Staff)**
   - Quản lý đào tạo: Import/Export dữ liệu CTĐT, Khóa học, Môn học, Điểm.
   - Quản lý lớp & Lịch: Phân công giảng viên, Quản lý TKB, Học phí.
5. **Quản trị viên (Admin)**
   - User Management: Quản lý người dùng và Roles.
   - AI Monitoring: Quản lý System Prompt, Vector Indexing (Upload tài liệu RAG), Monitor Agent Workers (Log, metrics).
