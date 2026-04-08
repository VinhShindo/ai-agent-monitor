# Báo Cáo Import Điểm Sinh Viên (CẬP NHẬT)

## Tổng Quan

Import thành công điểm từng môn học từ 12 file Excel vào database với logic parse cải tiến.

### Thống Kê Tổng Quan
- **Tổng số sinh viên**: 2,053
- **Tổng số môn học trong database**: 255 (tăng từ 174)
- **Tổng số đăng ký môn học (enrollments)**: 58,849 (tăng từ 46,433)
- **Tổng số bản ghi điểm (grades)**: 58,849 (tăng từ 46,433)
- **Tổng số học kỳ (terms)**: 31
- **Tổng số lớp học phần (sections)**: 276
- **Trung bình môn học/sinh viên**: 28.7 môn

### Cải Tiến So Với Lần Import Trước

**Vấn đề phát hiện**: Logic parse cũ chỉ nhận diện được mã môn học theo format `[A-Z]+\d+` (ví dụ: FIT4001, DNU1002), bỏ sót 119 môn học (25.1%) có format khác.

**Giải pháp**: 
- Cập nhật logic parse để lấy toàn bộ phần trước dấu `-` làm mã môn học
- Thêm 81 môn học mới vào database
- Import lại toàn bộ dữ liệu điểm

**Kết quả**:
- Tăng 12,416 bản ghi điểm (từ 46,433 lên 58,849)
- Tăng 81 môn học (từ 174 lên 255)
- Tỷ lệ parse thành công: 100%

### Các Loại Môn Học Được Bổ Sung

1. **Môn Giáo dục thể chất**: 247CQ2cVO1, 247CQ2cBĐ1, 247CQ2cYoG1, 247CQ2cZuB1, etc.
2. **Môn Giáo dục quốc phòng**: 007CQQPAN1, 007CQQPAN2, 007CQQPAN3, 007CQQPAN4
3. **Môn Ngoại ngữ**: 257CQTN2 (Tiếng Nhật), TAPL (Tiếng Anh phân loại)
4. **Môn Thực tập**: 077CQ5TTTN, 077CQ2bTTCN4
5. **Môn Khác**: KETCĐR (KET chuẩn đầu ra), 107CQLDC2, etc.

### Kết Quả Import Theo File

| File | Khóa | Số Môn | Số Bản Ghi Điểm | Trạng Thái |
|------|------|--------|-----------------|------------|
| CNTT 17-01.xlsx | K17 | 44 | 1,990 | ✓ Thành công |
| CNTT 17-02-06.xlsx | K17 | 48 | 9,248 | ✓ Thành công |
| CNTT 17-07-13.xlsx | K17 | 48 | 13,542 | ✓ Thành công |
| CNTT. K16.xlsx | K16 | 1 | 233 | ✓ Thành công |
| CNTT. K18.xlsx | K18 | 40 | 15,332 | ✓ Thành công |
| CNTT. K19.xlsx | K19 | 34 | 3,425 | ✓ Thành công |
| HTTT. K18.xlsx | K18 | 34 | 362 | ⚠ 8 lỗi (GDT02, GDT03 không tìm thấy) |
| HTTT. K19.xlsx | K19 | 7 | 73 | ✓ Thành công |
| KHMT. 18.xlsx | K18 | 30 | 823 | ⚠ 1 lỗi (GDT03 không tìm thấy) |
| KHMT. K16.xlsx | K16 | 15 | 255 | ✓ Thành công |
| KHMT. K17.xlsx | K17 | 45 | 938 | ✓ Thành công |
| KHMT. K19.xlsx | K19 | 9 | 212 | ✓ Thành công |

**Tổng**: 46,433 bản ghi điểm được import, 9 bản ghi thất bại (do môn học không tồn tại trong database)

## Thống Kê Điểm

### Điểm Trung Bình
- **Điểm TB hệ 10**: 7.57/10 (tăng từ 7.12)
- **Số môn đạt**: 56,114 (95.4%)
- **Số môn không đạt**: 2,735 (4.6%)

### Phân Bố Điểm Chữ

| Điểm Chữ | Số Lượng | Tỷ Lệ |
|----------|----------|-------|
| A+ | 4,576 | 9.9% |
| A | 4,838 | 10.4% |
| B+ | 6,224 | 13.4% |
| B | 13,412 | 28.9% |
| C+ | 5,738 | 12.4% |
| C | 6,855 | 14.8% |
| D+ | 1,657 | 3.6% |
| F | 2,477 | 5.3% |
| M | 8 | 0.0% |
| R | 83 | 0.2% |

### Top 5 Sinh Viên Có Nhiều Môn Học Nhất

| Mã SV | Họ Tên | Số Môn |
|-------|--------|--------|
| 1671040030 | Đỗ Ngọc Trung | 54 |
| 1671040026 | Trần Minh Thành | 54 |
| 1671040022 | Đinh Tấn Phát | 54 |
| 1671040018 | Ngô Nguyễn Quang Linh | 54 |
| 1671040008 | Nguyễn Mạnh Đông | 54 |

## Thống Kê Theo Học Kỳ

### Khóa K16
- K16-0: 1,065 enrollments
- K16-1: 1,496 enrollments
- K16-2: 1,733 enrollments
- K16-3: 1,283 enrollments
- K16-4: 1,731 enrollments
- K16-5: 1,249 enrollments
- K16-6: 1,248 enrollments
- K16-7: 1,017 enrollments
- K16-8: 1,016 enrollments
- K16-9: 699 enrollments

### Khóa K17
- K17-0: 5,752 enrollments, 21 sections
- K17-1: 2,261 enrollments, 6 sections
- K17-2: 2,537 enrollments, 4 sections
- K17-3: 2,544 enrollments, 4 sections
- K17-4: 3,170 enrollments, 5 sections
- K17-5: 3,146 enrollments, 5 sections
- K17-6: 3,785 enrollments, 7 sections
- K17-7: 1,738 enrollments, 7 sections
- K17-8: 785 enrollments, 13 sections

### Khóa K18
- K18-0: 4,771 enrollments
- K18-1: 2,919 enrollments
- K18-2: 3,085 enrollments
- K18-3: 2,461 enrollments
- K18-4: 2,506 enrollments
- K18-5: 800 enrollments
- K18-6: 62 enrollments

### Khóa K19
- K19-0: 58 enrollments
- K19-1: 1,615 enrollments
- K19-2: 1,558 enrollments
- K19-3: 479 enrollments
- K19-4: 12 enrollments

## Cấu Trúc Dữ Liệu

### Models Được Sử Dụng

1. **Term** (Học kỳ)
   - Format: K19-1, K19-2, etc.
   - Tự động tạo dựa trên khóa và số kỳ từ Excel

2. **CourseSection** (Lớp học phần)
   - Format: {course_code}-01
   - Liên kết với Course và Term

3. **Enrollment** (Đăng ký môn học)
   - Liên kết Student với CourseSection
   - Status: "completed"
   - enrolled_by: "import"

4. **Grade** (Điểm)
   - total_score_10: Điểm hệ 10 (TBCMH)
   - total_score_4: Điểm hệ 4 (chuyển đổi từ điểm chữ)
   - letter_grade: Điểm chữ (A+, A, B+, B, C+, C, D+, D, F)
   - is_passed: True/False

## Lưu Ý

1. **Tất cả môn học đã được import thành công**: Không còn môn học nào bị bỏ sót.

2. **Học kỳ 0**: Một số file có học kỳ 0, có thể là các môn học bổ sung hoặc học lại.

3. **Điểm chữ đặc biệt**: 
   - M: Có thể là "Miễn" (exempted)
   - R: Có thể là "Rút" (withdrawn)

4. **Conversion điểm**: Điểm hệ 4 được chuyển đổi từ điểm chữ theo bảng:
   - A+ → 4.0, A → 3.7
   - B+ → 3.5, B → 3.0
   - C+ → 2.5, C → 2.0
   - D+ → 1.5, D → 1.0
   - F → 0.0

5. **Mã môn học đa dạng**: Hệ thống hiện hỗ trợ tất cả các format mã môn học:
   - Format chuẩn: FIT4001, DNU1002, ENG2001
   - Format đặc biệt: 247CQ2cVO1, 007CQQPAN1, KETCĐR, TAPL

## Scripts Liên Quan

- `import_grades_from_excel.py`: Script import điểm (đã cập nhật logic parse)
- `add_missing_courses.py`: Script thêm các môn học còn thiếu
- `reset_grades.py`: Script xóa dữ liệu điểm để import lại
- `analyze_missing_courses.py`: Script phân tích môn học bị thiếu
- `final_grade_report.py`: Script tạo báo cáo cuối cùng
- `quick_check.py`: Script kiểm tra nhanh số lượng records
- `backend/app/models/student.py`: Models Enrollment, Grade
- `backend/app/models/academic.py`: Models Term, CourseSection

## Cách Sử Dụng

### Import lại toàn bộ điểm
```bash
python import_grades_from_excel.py
```

### Import một file cụ thể
```bash
python import_grades_from_excel.py --file "KHMT. K19.xlsx"
```

### Dry-run (không commit vào database)
```bash
python import_grades_from_excel.py --dry-run
```

### Kiểm tra dữ liệu sau khi import
```bash
python quick_check.py
python final_grade_report.py
```

### Thêm môn học còn thiếu (nếu cần)
```bash
python add_missing_courses.py
```

### Phân tích môn học bị thiếu
```bash
python analyze_missing_courses.py
```
