# Hướng dẫn Import Dữ liệu Sinh viên

## Tổng quan

Script `import_student_data.py` được thiết kế để import dữ liệu sinh viên từ các file Excel có cấu trúc phức tạp (như file điểm tổng hợp toàn khóa) vào database.

## Cấu trúc File Excel

File Excel cần có định dạng:
- Tên file: `{MAJOR_CODE}. K{COHORT_YEAR}.xlsx` (VD: `KHMT. K19.xlsx`, `CNTT. K19.xlsx`)
- Header bắt đầu từ dòng 6 (index 5)
- Các cột chính:
  - Mã SV
  - Họ và tên
  - Lớp
  - Ngày sinh
  - TT Học (Trạng thái học)
  - TBCHT H10 (GPA hệ 10)
  - Số.TC HT (Số tín chỉ hoàn thành)
  - Các cột điểm môn học...

## Cài đặt

```bash
cd backend
pip install openpyxl pandas passlib
```

## Sử dụng

### 1. Dry Run (Kiểm tra không commit vào DB)

```bash
# Test với một file cụ thể
python import_student_data.py --file "KHMT. K19.xlsx" --dry-run

# Test với tất cả các file
python import_student_data.py --dry-run
```

### 2. Import thực tế

```bash
# Import một file cụ thể
python import_student_data.py --file "KHMT. K19.xlsx"

# Import tất cả các file trong folder
python import_student_data.py

# Chỉ định folder khác
python import_student_data.py --data-folder "C:\path\to\data"
```

## Các tham số

- `--file`: Tên file cụ thể cần import (optional)
- `--data-folder`: Đường dẫn đến folder chứa file Excel (mặc định: `C:\Users\vieth\Desktop\NCKH2026\data`)
- `--dry-run`: Chạy thử không commit vào database

## Dữ liệu được import

### 1. Thông tin sinh viên (Student)
- Mã sinh viên
- Họ tên
- Ngày sinh
- Lớp hành chính
- GPA hệ 10
- Số tín chỉ đã hoàn thành
- Trạng thái học tập (Đang học, Tốt nghiệp, Bảo lưu, Thôi học)

### 2. Thông tin User
- Email: `{student_code}@test.dnu.edu`
- Password mặc định: `123456` (đã hash)
- Role: student

### 3. Dữ liệu liên quan
- Major (Ngành): KHMT, CNTT, HTTT
- Cohort (Khóa): K16, K17, K18, K19
- ClassAdmin (Lớp hành chính): KHMT 19 - 01, CNTT 19 - 04, etc.

## Xử lý dữ liệu trùng lặp

- Nếu sinh viên đã tồn tại (theo student_code), script sẽ UPDATE thông tin
- Nếu chưa tồn tại, script sẽ CREATE mới

## Lưu ý quan trọng

1. **Backup database trước khi import**: Luôn backup database trước khi chạy import thực tế
2. **Chạy dry-run trước**: Luôn test với `--dry-run` để kiểm tra dữ liệu
3. **Kiểm tra log**: Xem log để biết số lượng sinh viên imported/failed
4. **Password mặc định**: Tất cả sinh viên được tạo với password `123456`

## Ví dụ Output

```
INFO:__main__:Processing file: KHMT. K19.xlsx
INFO:__main__:Created major: KHMT
INFO:__main__:Created cohort: K19
INFO:__main__:Found 35 rows in file
INFO:__main__:Created class admin: KHMT 19 - 01
INFO:__main__:Created student: 1971040002 - Phạm Đức Anh
INFO:__main__:Created student: 1971040003 - Lê Huy Bảo
...
INFO:__main__:✓ Committed changes to database
INFO:__main__:Summary: 35 imported, 0 failed
```

## Troubleshooting

### Lỗi: "File not found"
- Kiểm tra đường dẫn folder với `--data-folder`
- Kiểm tra tên file có đúng không

### Lỗi: "Cannot parse filename"
- Tên file phải theo format: `{MAJOR}. K{YEAR}.xlsx`
- VD đúng: `KHMT. K19.xlsx`
- VD sai: `KHMT K19.xlsx`, `KHMT.K19.xlsx`

### Lỗi database
- Kiểm tra connection string trong `app/database.py`
- Đảm bảo database đã được tạo và migrate

## Mở rộng

Để import thêm dữ liệu điểm chi tiết cho từng môn học, cần:
1. Parse thông tin môn học từ header (row 3-4)
2. Tạo CourseSection và Term tương ứng
3. Tạo Enrollment và Grade cho từng sinh viên

Xem method `extract_course_columns()` trong code để bắt đầu.
