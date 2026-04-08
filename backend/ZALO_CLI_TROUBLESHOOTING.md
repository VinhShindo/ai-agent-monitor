# Hướng Dẫn Khắc Phục Lỗi zalo-agent-cli

## Vấn Đề: Backend Không Tìm Thấy zalo-agent-cli

Nếu bạn thấy log như sau:
```
2026-03-21 07:25:51,116 - app.services.zalo_group_service - WARNING - zalo-agent-cli not found, group created in database only
```

Điều này có nghĩa là backend không thể tìm thấy lệnh `zalo-agent` trong PATH.

## Các Bước Khắc Phục

### Bước 1: Kiểm Tra zalo-agent Đã Được Cài Đặt

**Trên Linux/Mac:**
```bash
which zalo-agent
```

**Trên Windows:**
```cmd
where zalo-agent
```

Nếu không có kết quả, zalo-agent chưa được cài đặt hoặc chưa có trong PATH.

### Bước 2: Cài Đặt zalo-agent-cli

#### Option 1: Cài Đặt Global (Khuyến Nghị)

```bash
# Clone repository
git clone https://github.com/PhucMPham/zalo-agent-cli.git
cd zalo-agent-cli

# Cài đặt dependencies
npm install

# Build
npm run build

# Link globally
npm link
```

Sau khi `npm link`, kiểm tra lại:
```bash
which zalo-agent  # Linux/Mac
where zalo-agent  # Windows
```

#### Option 2: Cài Đặt Từ NPM (Nếu Package Đã Publish)

```bash
npm install -g zalo-agent-cli
```

### Bước 3: Đăng Nhập Zalo

```bash
zalo-agent login
```

Làm theo hướng dẫn để đăng nhập tài khoản Zalo của bạn.

### Bước 4: Kiểm Tra Hoạt Động

```bash
# Kiểm tra version
zalo-agent --version

# Xem help
zalo-agent --help
```

### Bước 5: QUAN TRỌNG - Restart Backend Server

Sau khi cài đặt và login zalo-agent, bạn PHẢI restart backend server:

```bash
# Dừng server hiện tại (Ctrl+C)
# Sau đó chạy lại:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Lý do:** Backend chỉ tìm kiếm `zalo-agent` trong PATH khi khởi động. Nếu bạn cài đặt CLI sau khi backend đã chạy, backend sẽ không biết CLI đã có.

## Kiểm Tra Lại

Sau khi restart backend, thử tạo nhóm Zalo lại:

```
"Tạo nhóm Zalo cho môn Lập trình IoT cho lớp D16CNTT1"
```

Xem log backend, bạn sẽ thấy:
```
✅ Found zalo-agent at: /usr/local/bin/zalo-agent
Using zalo-agent from: /usr/local/bin/zalo-agent
Executing: zalo-agent create-group --name "Lập trình IoT - D16CNTT1" ...
✅ Created REAL Zalo group: Lập trình IoT - D16CNTT1 (Zalo ID: ...)
```

## Các Vấn Đề Thường Gặp

### 1. "command not found: zalo-agent"

**Nguyên nhân:** CLI chưa được cài đặt hoặc chưa có trong PATH.

**Giải pháp:**
- Kiểm tra lại bước cài đặt
- Đảm bảo đã chạy `npm link`
- Thử thêm vào PATH thủ công:
  ```bash
  export PATH="$PATH:$(npm bin -g)"
  ```

### 2. "zalo-agent-cli not found, group created in database only"

**Nguyên nhân:** Backend chưa được restart sau khi cài đặt CLI.

**Giải pháp:** Restart backend server (xem Bước 5).

### 3. "zalo-agent-cli failed (exit code 1)"

**Nguyên nhân:** CLI gặp lỗi khi thực thi (có thể chưa login Zalo).

**Giải pháp:**
- Chạy `zalo-agent login` để đăng nhập
- Kiểm tra log chi tiết trong backend console
- Thử chạy lệnh thủ công để debug:
  ```bash
  zalo-agent create-group --name "Test Group" --description "Test" --output json
  ```

### 4. Không Thể Thêm Thành Viên

**Nguyên nhân:**
- Số điện thoại không đúng định dạng
- Số điện thoại chưa đăng ký Zalo
- Tài khoản Zalo chưa có quyền tạo nhóm

**Giải pháp:**
- Kiểm tra số điện thoại trong database
- Đảm bảo sinh viên đã cập nhật số Zalo đúng
- Thử thêm thủ công trên Zalo để kiểm tra

## Cấu Trúc Thư Mục

Nếu bạn cài đặt local (không global), đảm bảo cấu trúc như sau:

```
project/
├── backend/
│   ├── main.py
│   └── ...
└── zalo-agent-cli/
    ├── package.json
    ├── dist/
    └── node_modules/
```

Và thêm vào PATH:
```bash
export PATH="$PATH:$(pwd)/zalo-agent-cli/dist"
```

## Logs Để Debug

Xem logs backend để debug:

```bash
# Xem tất cả logs liên quan đến Zalo
grep -i "zalo" backend.log

# Xem logs về CLI detection
grep "zalo-agent" backend.log

# Xem logs về group creation
grep "Created.*group" backend.log
```

## Tính Năng Mới Sau Khi Fix

Sau khi fix, hệ thống sẽ:

1. ✅ Hiển thị danh sách sinh viên VÀ số điện thoại TRƯỚC khi tạo nhóm
2. ✅ Tạo nhóm Zalo THẬT trên ứng dụng Zalo (không chỉ trong database)
3. ✅ Thêm thành viên vào nhóm bằng số điện thoại
4. ✅ Cảnh báo nếu có sinh viên chưa cập nhật số điện thoại

## Ví Dụ Response Sau Khi Fix

```
✅ Đã tạo nhóm Zalo 'Lập trình IoT - D16CNTT1' với 44 sinh viên!

📋 Chi tiết nhóm:
• Tên nhóm: Lập trình IoT - D16CNTT1
• Số thành viên: 44
• ID nhóm: 2

👥 Danh sách sinh viên (44 người):
1. Nguyễn Văn A (1671040001) - SĐT: 0987654321
2. Trần Thị B (1671040002) - SĐT: 0123456789
3. Lê Văn C (1671040003) - SĐT: 0912345678
...
10. Phạm Thị J (1671040010) - SĐT: 0909090909
... và 34 sinh viên khác

⚠️ Lưu ý: 5 sinh viên chưa cập nhật số điện thoại Zalo.

💡 Bạn có thể kiểm tra nhóm trên Zalo để xem danh sách thành viên chi tiết.
```

## Liên Hệ

Nếu vẫn gặp vấn đề:
- Repository: https://github.com/PhucMPham/zalo-agent-cli
- Issues: https://github.com/PhucMPham/zalo-agent-cli/issues
