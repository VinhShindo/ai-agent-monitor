# Báo Cáo Gán Giảng Viên và Cố Vấn

## Vấn Đề Ban Đầu

Sau khi import dữ liệu điểm, phát hiện các role không thể thấy dữ liệu của họ:
- **Giảng viên**: Không thấy danh sách lớp học phần và sinh viên
- **Cố vấn học tập**: Không thấy danh sách lớp hành chính và sinh viên

## Nguyên Nhân

1. **Course Sections không có lecturer**: Khi import grades, script tạo CourseSection mới nhưng không gán `lecturer_id`
2. **Class Admins không có advisor**: Dữ liệu lớp hành chính không có `advisor_id` được gán

## Giải Pháp

Tạo 2 scripts để gán ngẫu nhiên (cho mục đích testing):

### 1. Gán Giảng Viên cho Lớp Học Phần
Script: `assign_lecturers_to_sections.py`

- Lấy tất cả users có role "lecturer"
- Tìm Lecturer records tương ứng
- Gán ngẫu nhiên lecturer_id cho tất cả CourseSection

**Kết quả**: 276/276 sections có lecturer

### 2. Gán Cố Vấn cho Lớp Hành Chính
Script: `assign_advisors_to_classes.py`

- Lấy tất cả users có role "advisor"
- Tìm Lecturer records tương ứng (advisors cũng trong bảng Lecturer)
- Gán ngẫu nhiên advisor_id cho tất cả ClassAdmin

**Kết quả**: 48/48 class admins có advisor

## Kết Quả Cuối Cùng

### Giảng Viên (4 người)

| Tên | Email | Số Lớp | Số Sinh Viên |
|-----|-------|--------|--------------|
| Phạm Minh Dũng | giangvien.ai@test.fitdnu.edu.vn | 61 | 10,820 |
| Hoàng Thị Mai | giangvien.se@test.fitdnu.edu.vn | 73 | 17,527 |
| Đặng Văn Trung | giangvien.is@test.fitdnu.edu.vn | 88 | 17,511 |
| Giảng Viên Mặc Định | gv.default@test.dnu.edu.vn | 54 | 12,991 |

**Tổng**: 276 lớp học phần, 58,849 enrollments

### Cố Vấn Học Tập (5 người)

| Tên | Email | Số Lớp | Số Sinh Viên |
|-----|-------|--------|--------------|
| Ngô Thị Lan | cvht.cntt@test.fitdnu.edu.vn | 7 | 295 |
| Bùi Văn Sơn | cvht.ktpm@test.fitdnu.edu.vn | 13 | 557 |
| Dương Thị Ngân | cvht.htt@test.fitdnu.edu.vn | 10 | 435 |
| Đỗ Minh Quân | cvht.khmt@test.fitdnu.edu.vn | 10 | 395 |
| Nguyễn Thị Lan Hương | cvht.k16cntt@test.dnu.edu.vn | 8 | 371 |

**Tổng**: 48 lớp hành chính, 2,053 sinh viên

## Lưu Ý

1. **Dữ liệu test**: Việc gán này là ngẫu nhiên cho mục đích testing. Trong production, cần gán dựa trên dữ liệu thực tế.

2. **Lecturer vs Advisor**: 
   - Cả lecturer và advisor đều được lưu trong bảng `lecturers`
   - Phân biệt bằng `role` trong bảng `users`
   - Lecturer: Dạy các lớp học phần (CourseSection)
   - Advisor: Quản lý các lớp hành chính (ClassAdmin)

3. **Số lượng sinh viên**: 
   - Mỗi giảng viên có thể dạy nhiều sections
   - Mỗi section có nhiều enrollments
   - Tổng enrollments (58,849) > tổng sinh viên (2,053) vì mỗi sinh viên đăng ký nhiều môn

4. **Cập nhật trong tương lai**: Khi có dữ liệu thực về phân công giảng dạy, cần:
   - Import dữ liệu phân công từ Excel/CSV
   - Cập nhật `lecturer_id` trong CourseSection
   - Cập nhật `advisor_id` trong ClassAdmin

## Scripts Liên Quan

- `assign_lecturers_to_sections.py`: Gán lecturer cho sections
- `assign_advisors_to_classes.py`: Gán advisor cho class admins
- `check_all_roles.py`: Kiểm tra tổng quan tất cả roles
- `verify_lecturer_students.py`: Xác minh lecturer/advisor có thể thấy sinh viên
- `check_lecturers_detail.py`: Kiểm tra chi tiết lecturer records

## Cách Sử Dụng

### Gán lại lecturers (nếu cần)
```bash
python assign_lecturers_to_sections.py
```

### Gán lại advisors (nếu cần)
```bash
python assign_advisors_to_classes.py
```

### Kiểm tra kết quả
```bash
python check_all_roles.py
python verify_lecturer_students.py
```
