# AI-Powered Student Advisor System (NCKH 2026)

Đây là tài liệu tổng quan toàn bộ dự án **Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent (Student Advisor System)**. Dự án bao gồm hệ thống Backend mạnh mẽ với kiến trúc AI Agent (phiên bản v3.0) và hệ thống Web Frontend hiện đại.

---

## Tổng quan hệ thống
<img width="1590" height="859" alt="image" src="https://github.com/user-attachments/assets/0d7e1b28-869b-4aca-8cb5-98270e258f24" />

---

## 🌟 Tổng quan Dự án

Dự án cung cấp một hệ thống quản lý học tập và lịch trình cho sinh viên, giảng viên và cố vấn học tập, được hỗ trợ đắc lực bởi một hệ thống AI Multi-Agent. AI có khả năng quản lý mục tiêu tự động, nhận diện rủi ro từ kết quả học tập, đưa ra các gợi ý chủ động, ghi nhớ ngữ cảnh trò chuyện, cũng như làm việc liên tục 24/7 để hỗ trợ người dùng.

---

## 🏗 Kiến trúc & Công nghệ sử dụng

Dự án được chia làm 2 phần chính: **Backend** (FastAPI) và **Frontend** (React + Vite).

### 1. BACKEND (Phần xử lý logic & AI Agent)

Thư mục: `backend/`

Backend được xây dựng dựa trên kiến trúc Micro-services thu nhỏ bằng Python, cung cấp các API RESTful và quản lý hệ thống AI Agent phức tạp (Agentic v3.0).

#### Công nghệ lõi
- **Ngôn ngữ:** Python 3.x
- **Web Framework:** [FastAPI](https://fastapi.tiangolo.com/) - High-performance framework cho việc xây dựng API.
- **Server:** Uvicorn (ASGI web server).

#### Database & ORM
- **Database Mặc định:** SQLite (thông qua `aiosqlite` để hỗ trợ async). (Cũng hỗ trợ PostgreSQL/MySQL thông qua `psycopg2`, `pymysql`).
- **ORM:** [SQLAlchemy](https://www.sqlalchemy.org/) (phiên bản 2.0).
- **Migration:** Alembic - Quản lý version kiểm soát các schema database.

#### AI & Machine Learning / RAG (Retrieval-Augmented Generation)
- **Cốt lõi AI:** [Google Generative AI](https://pypi.org/project/google-generativeai/) (Tích hợp Gemini API) làm não bộ cho Multi-Agent v3.0.
- **Vector Database:** [ChromaDB](https://www.trychroma.com/) - Quản lý và truy xuất vector embeddings.
- **Mô hình nhúng (Embeddings):** `sentence-transformers`, `transformers`, `huggingface-hub`.
- **Machine Learning & Data Science:** `numpy`, `pandas`, `scikit-learn`, `xgboost`, `tensorflow` (Keras), `pytorch` (Dự đoán điểm số, phân tích nguy cơ).

#### Xử lý tài liệu (Document Parsing)
- Xử lý các loại file đầu vào cho RAG: `PyPDF2` (PDF), `python-docx` (Word), `python-pptx` (PowerPoint).

#### Tích hợp hệ sinh thái Google (Workspace)
- Giao tiếp với các Google API thông qua `google-api-python-client`, `google-auth` để đồng bộ dữ liệu: **Google Sheets**, **Google Calendar**, **Gmail**, **Google Docs**.

#### Xác thực & Bảo mật (Auth / Security)
- **JWT (JSON Web Tokens):** `python-jose` với backend thuật toán mã hóa tùy chỉnh.
- **Hashing Mật khẩu:** `passlib` (dùng thuật toán bcrypt).
- **Multipart Form:** `python-multipart` phục vụ file upload và form data login.
- **Validation & Settings:** `pydantic` và `pydantic-settings` (v2.x).

---

### 2. FRONTEND (Giao diện người dùng)

Thư mục: `frontend/`

Frontend được xây dựng với kho công nghệ hiện đại nhất của hệ sinh thái React, sử dụng kiến trúc Component-based và hệ thống styling tiện lợi.

#### Công nghệ lõi
- **Ngôn ngữ:** TypeScript
- **Framework UI:** [React 18](https://react.dev/)
- **Build Tool:** [Vite](https://vitejs.dev/) - Trình đóng gói siêu tốc độ.
- **Routing:** `react-router-dom` - Xử lý điều hướng đa trang (SPA).

#### Giao diện & Styling (UI/UX)
- **CSS Framework:** [Tailwind CSS](https://tailwindcss.com/) - Tiện lợi cho việc responsive và customize utility-classes.
- **UI Components:** [shadcn-ui](https://ui.shadcn.com/) (Dựa trên thiết kế Radix UI: `@radix-ui/react-*`). Cung cấp các component có thể tùy chỉnh cao, accessibility tốt (Dialog, Select, Dropdown, Menu, Accordion, Checkbox, Slider, Toggle, v.v.).
- **Tiện ích Class CSS:** `clsx`, `tailwind-merge`, `class-variance-authority`.
- **Animation & Transitions:** `framer-motion` (hiệu ứng mượt mà), `tailwindcss-animate`.
- **Icons:** `lucide-react`.

#### Quản lý trạng thái & Data Fetching
- **API Fetching & Caching:** `@tanstack/react-query` (hoặc React Query) phục vụ gọi API từ backend với caching tối ưu, re-fetching thông minh.

#### Forms & Validation
- **Form Management:** `react-hook-form` - Trình quản lý biểu mẫu hiệu suất cao.
- **Schema Validation:** `zod` kết hợp với `@hookform/resolvers` để xác thực form chặt chẽ theo type-safe.

#### Tiện ích mở rộng (Mô phỏng, Biểu đồ, PDF)
- **Biểu đồ (Charts):** `recharts` - Trực quan hóa dữ liệu học tập và thống kê.
- **Xử lý ngày tháng:** `date-fns`, tính toán lịch hẹn, xem thời khóa biểu (`react-day-picker`).
- **Markdown & Render Text:** `react-markdown`, `remark-gfm` (dùng để hiển thị câu trả lời markdown của LLM AI chatbot).
- **Luồng dữ liệu (Flow rendering):** `reactflow` (hiển thị sơ đồ môn học, tiến trình học).
- **Xuất PDF:** `jspdf`, `jspdf-autotable`, `html2canvas` (lưu báo cáo, thời khóa biểu xuống máy).
- **Khác:** `embla-carousel-react` (tạo thanh trượt UI).

---

## 🚀 Tính năng nổi bật của hệ thống

1. **Autonomous AI Agent 24/7:** Frontend dễ dàng gọi các tính năng AI Advisor. Dưới backend, 6 Agent Workers chạy ngầm (GoalTracker, OpportunityDetector, PlanExecutor, MemoryExtractor, v.v.) hoạt động tự động track mục tiêu và nguy cơ mà không cần người dùng hỏi trước.
2. **Hybrid Memory:** Hệ thống ghi nhớ dài hạn cuộc hội thoại và thuộc tính người dùng. RAG giúp sinh viên hỏi nội dung cụ thể trong tài liệu môn học, khóa học.
3. **Phân quyền đa cấp:** Student, Lecturer, Advisor (Cố vấn học tập), Staff, và Admin. Role-based Access Control (RBAC) nghiêm ngặt trên cả backend và frontend.
4. **Phân tích học tập và cảnh báo:** Quản lý điểm, thời khóa biểu, tài chính, tích hợp cùng model Machine Learning đưa ra cảnh báo sớm cho CVHT.
5. **Giao diện hiện đại (Superb UX):** Tối ưu trải nghiệm với theme tối/sáng, biểu đồ theo dõi mượt mà, layout gọn gàng (shadcn).

---

## 🛠 Hướng dẫn khởi chạy nhanh

### Backend
Mở terminal và trỏ vào thư mục `backend/`:
```bash
cd backend
pip install -r requirements.txt
python init_db.py  # Khởi tạo DB nếu chưa có
uvicorn main:app --reload  # Chạy server ở http://localhost:8000
```
*(Tham khảo thêm chi tiết trong `backend/README.md` để bật Agent Memory Migrate, Setup Google API, ...)*

### Frontend
Mở terminal khác và trỏ vào thư mục `frontend/`:
```bash
cd frontend
npm install
npm run dev        # Chạy server Frontend ở http://localhost:5173
```
*(Tham khảo `frontend/README.md` để biết thêm cách chỉnh sửa hoặc deploy qua Lovable)*

---
*Dự án NCKH Đại học - 2026*
