# Tài liệu Kỹ thuật (Technical Docs)
**Dự án: Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent**

## 1. Cấu trúc Source Code (Code Structure)

### 1.1 Backend (`/backend/`)
- `app/api/`: Các router chuyên sâu cho hệ thống AI Agent mới (goals, plans, memory, rules...).
- `app/routers/`: APIs liên quan đến User và nghiệp vụ học vụ truyền thống.
- `app/models/`: Định nghĩa các bảng Database bằng SQLAlchemy ORM.
- `app/schemas/`: Định nghĩa Pydantic Models để validate dữ liệu vào/ra.
- `app/services/`: Chứa toàn bộ Business Logic và AI Workers lõi (LangGraph React Agents, Zalo Services, RAG pipeline).
- `app/agents/`: Định nghĩa cấu trúc, graph, tools, schema của LangGraph/Langchain (phiên bản v3).
- `app/database.py`: Kết nối DB và khởi tạo session SQLAlchemy.
- `app/config.py`: Parser environment variables Pydantic Settings.
- `main.py`: Entrypoint của ứng dụng (Khởi tạo FastAPI, Lifespan Workers).

### 1.2 Frontend (`/frontend/`)
- `src/components/`: Reusable components (ui, layout). Dùng `shadcn-ui`.
- `src/contexts/`: Shared global state (AuthContext, ThemeContext).
- `src/hooks/`: Custom React Hooks.
- `src/lib/`: Config của utils, Axios instance, tailwind (`utils.ts`).
- `src/pages/`: Các View/Trang phân theo Role (student, lecturer, admin,...).
- `src/services/`: Centralized API calls (dùng axios).
- `App.tsx`: Routing System qua `react-router-dom`.

---

## 2. API Documentation (Endpoint)

> Danh sách API đầy đủ và tương tác trực tiếp qua Swagger UI theo địa chỉ `http://localhost:11620/docs`.

**Một số API quan trọng (Core Endpoints):**
- **Auth**: `POST /auth/login` (Returns `access_token` JWT).
- **Core AI**:
  - `POST /api/chat`: Gửi tin nhắn đến hệ thống Agentic.
  - `POST /api/voice/transcribe`: STT, gửi âm thanh (WebM) biến thành text.
  - `GET /api/v2/plans`: Retrieve background AI Plans đang chạy.
- **Bussiness Logic**:
  - `GET /students/me/grades`: Lấy điểm sinh viên đang đăng nhập.
  - `GET /lecturers/sections`: Lấy lớp giảng dạy của giảng viên.
  - `POST /zalo/oa/webhooks`: Hứng tin nhắn webhook từ Zalo OA.

---

## 3. Xác thực & Bảo mật (Auth / JWT)
- Flow chuẩn OAuth2 với form data gửi `username` và `password`.
- FastAPI trả về Token định dạng: `{"access_token": "eyJ...", "token_type": "bearer", "role": "student"}`
- Frontend lưu Token vào `localStorage` và bổ sung HTTP Header `Authorization: Bearer <token>` vào tất cả các request axios tiếp theo.
- Backend dùng middleware `Depends(get_current_user)` để check validate token và role.

---

## 4. Setup Guide (Hướng dẫn chạy Local)

### Yêu cầu
- Python 3.10+
- Node.js 18+

### Setup Backend
1. `cd backend`
2. Tạo môi trường ảo: `python -m venv venv`
3. Kích hoạt môi trường:
   - Windows: `venv\Scripts\activate`
   - Linux: `source venv/bin/activate`
4. Cài thư viện: `pip install -r requirements.txt`
5. Khởi tạo DB (SQLite): `python init_db.py`
6. Sinh dữ liệu mẫu (Tùy chọn): `python gen_db.py`
7. Cấu hình `.env`:
   ```env
   DATABASE_URL=sqlite+aiosqlite:///./student_advisor.db
   SECRET_KEY=yoursecret
   GEMINI_API_KEY=AIza...
   ```
8. Chạy server: `uvicorn main:app --reload --port 11620`

### Setup Frontend
1. `cd frontend`
2. Cài thư viện: `npm install` hoặc `bun install`
3. Cấu hình `.env`:
   ```env
   VITE_API_URL=http://localhost:11620
   ```
4. Chạy dev server: `npm run dev` (sẽ chạy ở `localhost:5173`).
