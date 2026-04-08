from flask import Flask, render_template, redirect, url_for, session, request, jsonify
from database.auth_data import verify_student_login
from database.student_data import get_dashboard_summary
from services.email_sender import send_email

# --- TÍCH HỢP AGENT ---
from advisor_agent import app as advisor_graph
from langchain_core.messages import HumanMessage, AIMessage
import uuid

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_session' 
app.config['TEMPLATES_AUTO_RELOAD'] = True

@app.before_request
def check_login():
    if request.endpoint not in ['login', 'static', 'student_login', 'send_notification_api'] and 'ma_sv' not in session:
        return redirect(url_for('login'))
    

# ----------------------------------------------------
# 1. Routes Đăng nhập / Đăng xuất
# ----------------------------------------------------

@app.route('/login', methods=['GET'])
def login():
    return render_template('login.html')

@app.route('/student_login', methods=['POST'])
def student_login():
    ma_sv = request.form.get('ma_sv')
    password = request.form.get('password')
    
    student_info = verify_student_login(ma_sv, password)
    
    if student_info:
        session['ma_sv'] = student_info['ma_sv']
        session['ten'] = student_info['ten']
        session['chat_thread_id'] = str(uuid.uuid4())
        return redirect(url_for('dashboard'))
    else:
        return render_template('login.html', error="Mã SV hoặc Mật khẩu không đúng")

@app.route('/logout')
def logout():
    session.pop('ma_sv', None)
    session.pop('ten', None)
    return redirect(url_for('login'))

# ----------------------------------------------------
# 2. Route Chính: Dashboard (Yêu cầu đăng nhập)
# ----------------------------------------------------

@app.route('/')
def dashboard():
    check_login()
    ma_sv = session.get('ma_sv')
    
    summary = get_dashboard_summary(ma_sv)
    
    if summary is None:
        summary = {"student_name": session.get('ten', 'Bạn'), "error": "Không tìm thấy hồ sơ học tập."}

    return render_template('index.html', summary=summary)

# ----------------------------------------------------
# 3. Routes Dịch vụ (Chat Agent & Email API)
# ----------------------------------------------------

@app.route('/api/chat', methods=['POST'])
def chat_agent():
    ma_sv = session.get('ma_sv')
    data = request.json
    question = data.get('question')

    if not question:
        return jsonify({"advice": "Em hãy nhập câu hỏi để Thầy tư vấn nhé."})
    
    try:
        # 1. Chuẩn bị đầu vào cho Graph
        # Chúng ta gửi tin nhắn mới và mã SV để các Node ML có thể truy vấn DB
        inputs = {
            "messages": [HumanMessage(content=question)],
            "ma_sv": ma_sv,
            "completed_steps": [],
            "observations": [],
            "warnings": []
        }

        # 2. Cấu hình Thread để Agent giữ trí nhớ (Memory)
        # Nếu bạn có cài đặt checkpointer trong advisor_agent, dùng thread_id
        config = {"configurable": {"thread_id": session.get('chat_thread_id', ma_sv)}}

        # 3. Chạy Agent (Sử dụng .invoke để lấy kết quả cuối cùng)
        result = advisor_graph.invoke(inputs, config=config)

        # 4. Trích xuất câu trả lời cuối cùng từ node 'final_advisor'
        # Trong MessagesState, câu trả lời cuối thường là message cuối cùng
        final_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
        
        if final_messages:
            # Lấy nội dung từ message cuối cùng của chuỗi tin nhắn
            advice = final_messages[-1].content
        else:
            advice = "Thầy xin lỗi, hệ thống đang gặp chút trục trặc khi phân tích dữ liệu. Em thử lại sau nhé."

        return jsonify({"advice": advice})

    except Exception as e:
        print(f"Lỗi Agent: {str(e)}")
        return jsonify({"advice": f"Thầy chưa thể trả lời ngay lúc này do lỗi hệ thống (AI Error)."}), 500

@app.route('/api/send_notification', methods=['POST'])
def send_notification_api():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "Dữ liệu JSON không hợp lệ."}), 400

        receiver = data.get('email')
        subject = data.get('subject', 'Thông báo từ Hệ thống Cố vấn Học tập')
        body = data.get('body', 'Đây là một thông báo tự động.')
        
        if not receiver:
            return jsonify({"message": "Thiếu địa chỉ email người nhận (trường 'email')."}), 400
        
        # Hàm send_alert_email đã được import từ model/email_sender
        if send_email(receiver, subject, body):
            return jsonify({"message": "Email thông báo đã được gửi thành công"}), 200
        else:
            return jsonify({"message": "Gửi email thất bại. Lỗi SMTP/Cấu hình."}), 500

    except Exception as e:
        print(f"Lỗi xử lý API gửi email: {e}")
        return jsonify({"message": f"Đã xảy ra lỗi hệ thống: {str(e)}"}), 500

if __name__ == '__main__':
    print("Ứng dụng Cố vấn Học tập đang chạy...")
    app.run(debug=True, host='0.0.0.0', port='8080')