# Tài liệu Triển khai (Deployment / DevOps)
**Dự án: Hệ thống Cố vấn Học tập thông minh tích hợp AI Agent**

## 1. Môi trường triển khai (Environments)
Hệ thống hỗ trợ 2 môi trường chính:
- **Development (Local Machine)**: Chạy qua `uvicorn` (FastAPI) và `vite` (React) kết nối với SQLite. Cho phép de-bug và reload nhanh.
- **Production (Server / VM)**: Container hóa bằng Docker/Docker Compose hoặc cài đặt dịch vụ Systemd trực tiếp với Nginx Reverse Proxy. Chạy bằng Gunicorn + Uvicorn workers.

## 2. Server Architecture
Kiến trúc Máy chủ Production Khuyến nghị:
- Ubuntu Server 22.04 LTS (RAM >= 8GB, CPU >= 4 cores) lý tưởng cho vector database lưu trên Memory/Disk.
- Proxy Pass Nginx cổng 80/443 (Let’s Encrypt Certbot) trỏ về Backend (`localhost:8000`) và trỏ root thư mục tĩnh Frontend Build.

## 3. Deployment Guide (Cơ bản - Trực tiếp)

### 3.1 Cài đặt Backend
```bash
# Clone source code
git clone <repo_url> /var/www/student_advisor
cd /var/www/student_advisor/backend

# Tạo môi trường Python
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Tạo DB và thư mục uploads
python init_db.py
mkdir uploads
```

### 3.2 Systemd Service (Chạy ngầm Backend)
Tạo file `/etc/systemd/system/advisor_backend.service`:
```ini
[Unit]
Description=Gunicorn daemon for Student Advisor Backend
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/var/www/student_advisor/backend
Environment="PATH=/var/www/student_advisor/backend/venv/bin"
ExecStart=/var/www/student_advisor/backend/venv/bin/gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker -b 127.0.0.1:8000

[Install]
WantedBy=multi-user.target
```
Bật service:
```bash
sudo systemctl enable advisor_backend
sudo systemctl start advisor_backend
```

### 3.3 Deploy Frontend
```bash
cd ../frontend
npm install
npm run build
# Copy thư mục dist sang cấu hình Nginx
cp -r dist/ /var/www/html/student_advisor_front
```

### 3.4 Nginx Config
```nginx
server {
    listen 80;
    server_name example.com;

    # Frontend rules
    location / {
        root /var/www/html/student_advisor_front;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # API Backend rules
    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;

        # WebSocket support nếu có (Zalo/AI chat)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## 4. CI/CD Pipeline (Tham khảo)
Cấu trúc cho CI/CD (GitHub Actions / GitLab CI):
- **Test Stage**: Chạy `pytest` test backend, `npm run lint` tự động.
- **Build Stage**: React Vite chạy `npm run build` nén JS/CSS. Docker build Image backend FastAPI.
- **Deploy Stage**: Đẩy sang môi trường Staging/Production qua SSH (hoặc ArgoCD/Helm).

## 5. Monitoring (Giám sát)
- **Log Backend**: Kiểm tra lỗi bằng `journalctl -u advisor_backend -f`. Các logs của Agent (LLM response, token count, latency) được lưu thẳng vào DB SQLite (bảng `audit_logs`).
- **Dashboard Admin**: Admin có công cụ giao diện React tích hợp Recharts giám sát CPU, Ram Server (nếu kết nối API metrics), hoặc số lượt Agent Tasks thành công/thất bại hàng ngày tại trang **Admin System Config** và **AI Monitoring**.
