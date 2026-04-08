# Tài liệu AI / ML (Hệ thống Thông minh)
**Dự án: Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent**

## 1. Ngôn ngữ & Nền tảng
- Hệ thống AI lõi không dùng ChatGPT (OpenAI) mặc định (để tiết kiệm chi phí cho sinh viên) mà tối ưu mạnh mẽ trên Google Generative AI (Gemini 1.5 Pro / Flash).
- Framework điều phối luồng: **LangGraph** (xây dựng Multi-Agent State Machine có khả năng vòng lặp, kiểm lỗi).

## 2. Kiến trúc AI Multi-Agent (Agentic Architecture v3.0)

Hệ thống Advisor không chỉ là một Chatbot thông thường (Hỏi - Đáp thụ động), mà là Hệ thống Đại lý đa nhiệm (Multi-Agent System) có tính chủ động.

### 2.1 Các Agent Core Tasks
- **Orchestrator Agent**: Đóng vai trò làm Router (Người điều phối), nắm giữ Semantic Router để định tuyến câu hỏi của người dùng tới các Agent con phù hợp.
- **RAG Agent (Document Processor)**: Trích xuất Context từ quy chế đào tạo đại học, quy chế học vụ qua cơ sở dữ liệu véc-tơ.
- **Data Analyst Agent (SQL/Tool Caller)**: Chịu trách nhiệm gọi Tool (FastAPI Services) để đọc điểm, đọc thời khóa biểu, tài chính của người dùng từ CSDL SQL.

### 2.2 ReAct Pattern (Reasoning and Acting)
Quá trình suy luận và hành động tuân thủ LangGraph `create_react_agent`, bao gồm:
1. **Thought**: LLM tư duy về câu hỏi.
2. **Action**: LLM quyết định cần gọi Tool `get_student_grades`.
3. **Observation**: Kết quả Tool trả về điểm là 1.5 (Cảnh báo).
4. **Final Answer**: LLM xây dựng câu trả lời cảnh báo về điểm số và tư vấn cách gỡ điểm.

### 2.3 Background AI Workers (Chủ động 24/7)
- **Goal Tracker**: Chạy ngầm định kỳ đánh giá xem user nào đang vi phạm mục tiêu học tập.
- **Memory Extractor**: Khai phá các cuộc hội thoại quá khứ để lưu Entity nhớ (Sở thích, Lịch sử sức khỏe sinh viên) lưu vào Core Memory DB.
- **Zalo Agent**: Tự sinh caption, message tóm tắt báo cáo gửi lên Zalo Group dành cho Giảng viên thông qua Zalo OA.

## 3. RAG Pipeline (Retrieval-Augmented Generation)

- **Vector Database**: `ChromaDB` nhúng (embedded).
- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2` (chạy local trên CPU) hoặc Gemini Embedding API cho tốc độ và khả năng ngữ nghĩa tốt hơn với Tiếng Việt.
- **Quy trình Load Dữ liệu (Admin Vector Index)**:
  1. Admin Upload `SoTaySinhVien.pdf`
  2. Hệ thống Parsing (`PyPDF2`), tóm lược.
  3. Chunking (chia nhỏ 1000 tokens/chunk).
  4. Vector hóa và Insert vào ChromaDB collection.
  5. Khi Chat, sinh viên hỏi "Quy định học lại", RAG Pipeline sẽ query ChromaDB top k (k=3), bơm vào Prompt System trước khi gởi LLM.

## 4. Machine Learning & Predictive Analytics

Hệ thống tích hợp model máy học dự báo học thuật hỗ trợ "Advising at risk".
- **Bài toán**: Phân loại nhị phân / Hồi quy (Sinh viên có nguy cơ rớt môn / mức điểm môn kế tiếp).
- **Models**: `RandomForest`, `XGBoost`, hoặc `Deep Neural Net (Keras/TensorFlow)` huấn luyện trên tập dữ liệu điểm quá khứ (GPA, Số tín chỉ nợ, Tần suất vắng mặt).
- **Inference Pipeline**: Tích hợp trực tiếp vào FastAPI endpoint `/academic_prediction/predict-risk`, trả về score %. Frontend trực quan hóa bằng Recharts hoặc Gauge Chart.
