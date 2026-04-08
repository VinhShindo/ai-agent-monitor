# Hướng Dẫn Cài Đặt Zalo Agent

## Tổng Quan

Hệ thống đã được tích hợp với `zalo-agent-cli` để tạo nhóm Zalo thật và thêm thành viên tự động.

## Đã Hoàn Thành

1. ✅ **Thêm trường `zalo_phone`** vào bảng `users`
   - Mặc định: "0123456789"
   - Sinh viên có thể cập nhật số điện thoại Zalo của mình

2. ✅ **Tích hợp với zalo-agent-cli**
   - `create_group`: Tạo nhóm Zalo thật
   - `add_members`: Thêm thành viên bằng số điện thoại

3. ✅ **Fallback graceful**
   - Nếu CLI không có, vẫn lưu vào database
   - Log rõ ràng để debug

## Cài Đặt zalo-agent-cli

### Bước 1: Clone Repository

```bash
git clone https://github.com/PhucMPham/zalo-agent-cli.git
cd zalo-agent-cli
```

### Bước 2: Cài Đặt Dependencies

```bash
npm install
# hoặc
yarn install
```

### Bước 3: Build & Link

```bash
npm run build
npm link
# hoặc
yarn build
yarn link
```

### Bước 4: Login Zalo

```bash
zalo-agent login
```

Làm theo hướng dẫn để đăng nhập tài khoản Zalo của bạn.

### Bước 5: Kiểm Tra

```bash
zalo-agent --version
zalo-agent --help
```

## Cách Sử Dụng

### Tạo Nhóm Zalo Từ AI

Trong giao diện AI Trợ giảng, giảng viên có thể nói:

```
"Tạo nhóm Zalo cho môn Lập trình IoT cho lớp D16CNTT1"
```

Hệ thống sẽ:
1. Parse intent và entities
2. Tìm lớp D16CNTT1 trong database
3. Lấy danh sách sinh viên
4. Gọi `zalo-agent create-group` để tạo nhóm thật
5. Gọi `zalo-agent add-members` với danh sách số điện thoại
6. Lưu thông tin vào database
7. Trả về kết quả chi tiết

### API Endpoints

#### Xem Danh Sách Nhóm
```
GET /api/zalo-agent/groups
```

#### Xem Chi Tiết Nhóm (bao gồm danh sách thành viên)
```
GET /api/zalo-agent/groups/{group_id}
```

Response:
```json
{
  "group": {
    "id": 1,
    "name": "Lập trình IoT - D16CNTT1",
    "zalo_group_id": "...",
    "member_count": 44
  },
  "members": [
    {
      "student_code": "1671040001",
      "full_name": "Nguyễn Văn A",
      "zalo_phone": "0123456789"
    },
    ...
  ]
}
```

#### Gửi Tin Nhắn Vào Nhóm
```
POST /api/zalo-agent/groups/{group_id}/message
{
  "message": "Chào các bạn!"
}
```

## Cập Nhật Số Điện thoại Zalo

### Cho Sinh Viên

Sinh viên có thể cập nhật số Zalo của mình qua API:

```
PUT /students/profile
{
  "zalo_phone": "0987654321"
}
```

### Import Hàng Loạt

Nếu có file Excel chứa số điện thoại, tạo script import:

```python
import pandas as pd
from app.database import SessionLocal
from app.models.user import User
from app.models.student import Student

df = pd.read_excel("students_with_phone.xlsx")

db = SessionLocal()

for _, row in df.iterrows():
    student_code = row['Mã SV']
    zalo_phone = row['Số Zalo']
    
    student = db.query(Student).filter(Student.student_code == student_code).first()
    if student and student.user:
        user = db.query(User).filter(User.id == student.user_id).first()
        if user:
            user.zalo_phone = zalo_phone

db.commit()
db.close()
```

## Troubleshooting

### CLI Không Tìm Thấy

Nếu thấy log: `zalo-agent-cli not found, group created in database only`

**Giải pháp:**
1. Kiểm tra CLI đã được cài đặt: `which zalo-agent`
2. Thêm vào PATH nếu cần
3. Restart backend server

### Không Thể Thêm Thành Viên

**Nguyên nhân:**
- Số điện thoại không đúng
- Số điện thoại chưa đăng ký Zalo
- Tài khoản Zalo chưa login

**Giải pháp:**
1. Kiểm tra số điện thoại trong database
2. Đảm bảo đã login Zalo: `zalo-agent login`
3. Xem log chi tiết trong console

### Group ID Không Khớp

Nếu tạo nhóm thành công nhưng không add được members:

**Nguyên nhân:** `zalo_group_id` trong database không khớp với ID thật trên Zalo

**Giải pháp:**
1. Xem response từ `zalo-agent create-group`
2. Cập nhật `zalo_group_id` trong database nếu cần

## Logs

Xem logs để debug:

```bash
# Backend logs
tail -f backend.log

# Tìm logs liên quan đến Zalo
grep "zalo" backend.log
grep "ZaloAgent" backend.log
```

## Tính Năng Tương Lai

- [ ] Tự động sync members từ Zalo về database
- [ ] Webhook để nhận tin nhắn từ Zalo
- [ ] Gửi tin nhắn tự động (deadline, nhắc nhở)
- [ ] Thống kê tương tác trong nhóm
- [ ] Export danh sách thành viên ra Excel

## Liên Hệ

Nếu gặp vấn đề với zalo-agent-cli, xem:
- Repository: https://github.com/PhucMPham/zalo-agent-cli
- Issues: https://github.com/PhucMPham/zalo-agent-cli/issues
