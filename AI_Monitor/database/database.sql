-- 1. Bảng sinh_vien (Thông tin cá nhân)
CREATE TABLE sinh_vien (
    ma_sv text PRIMARY KEY,
    ten text NOT NULL,
    lop text,
    gpa_tich_luy float8,
    tong_tc_tich_luy int4,
    tong_tc_no int4,
    email text UNIQUE,
    mat_khau text
);

-- 2. Bảng hoc_phan (Danh mục Học phần)
CREATE TABLE hoc_phan (
    ma_hp text PRIMARY KEY,
    ten_hp text NOT NULL,
    so_tc int4 NOT NULL
);

-- 3. Bảng Diem (Thông tin điểm)
CREATE TABLE diem (
    id serial PRIMARY KEY,
    sv_ma_sv text REFERENCES sinh_vien(ma_sv) ON DELETE CASCADE,
    hp_ma_hp text REFERENCES hoc_phan(ma_hp) ON DELETE CASCADE,
    gv_day text,
    diem_cc float8,
    diem_kt1 float8,
    diem_kt2 float8,
    diem_thi float8,
    ky int4,
    nam_hoc text
);

-- 4. Bảng Nohoc_phan (Danh sách nợ)
CREATE TABLE no_hoc_phan (
    sv_ma_sv text REFERENCES sinh_vien(ma_sv) ON DELETE CASCADE,
    hp_ma_hp text REFERENCES hoc_phan(ma_hp) ON DELETE CASCADE,
    ngay_no date,
    PRIMARY KEY (sv_ma_sv, hp_ma_hp)
);

-- 5. Bảng LichHoc (Lịch học)
CREATE TABLE lich_hoc (
    id serial PRIMARY KEY,
    sv_ma_sv text REFERENCES sinh_vien(ma_sv) ON DELETE CASCADE,
    hp_ma_hp text REFERENCES hoc_phan(ma_hp) ON DELETE CASCADE,
    gv_day text,
    thoi_gian_bat_dau timestamp with time zone,
    so_tiet int4,
    ky int4,
    nam_hoc text,
    phong_hoc text
);

-- 6. Bảng LichThi (Lịch thi)
CREATE TABLE lich_thi (
    id serial PRIMARY KEY,
    sv_ma_sv text REFERENCES sinh_vien(ma_sv) ON DELETE CASCADE,
    hp_ma_hp text REFERENCES hoc_phan(ma_hp) ON DELETE CASCADE,
    thoi_gian_thi timestamp with time zone,
    so_phut int4;
    hinh_thuc_thi text,
    phong_thi text
);

INSERT INTO sinh_vien (ma_sv, ten, lop, gpa_tich_luy, tong_tc_tich_luy, tong_tc_no, email, mat_khau) VALUES
('1771020760', 'Nguyễn Quang Vinh', 'CNTT 17-01', 3.64, 83, 0, '1771020760@gmail.com', '123456');

INSERT INTO hoc_phan (ma_hp, ten_hp, so_tc) VALUES
('DNU1006', 'Kỹ năng mềm cơ bản', 3),
('FIT4001', 'Nhập môn công nghệ thông tin', 2),
('FIT4003', 'Lập trình cơ bản', 3),
('FIT4013', 'Hệ thống máy tính', 3),
('ENG2001', 'Tiếng Anh 1', 3),
('FIT3002', 'Đại số tuyến tính và tối ưu', 3),
('FIT4002', 'Kiến trúc và hệ điều hành máy tính', 3),
('FIT4014', 'Thiết kế và triển khai hệ thống phần mềm', 3),
('ENG2002', 'Tiếng Anh 2', 3),
('FIT3001', 'Giải tích', 3),
('FIT4004', 'Cấu trúc dữ liệu và giải thuật', 3),
('FIT4015', 'Thiết kế, lập trình Front-End', 3),
('ENG2003', 'Tiếng Anh 3', 3),
('FIT3003', 'Toán rời rạc', 3),
('FIT4005', 'Cơ sở dữ liệu', 3),
('FIT4007', 'Lập trình hướng đối tượng', 3),
('FIT4018', 'Lập trình Python', 2),
('DNU1015', 'Lý luận và phương pháp giáo dục thể chất', 1),
('ENG2004', 'Tiếng Anh 4', 3),
('FIT3004', 'Xác suất thống kê và phân tích dữ liệu', 3),
('FIT4006', 'Mạng máy tính', 2),
('FIT4008', 'Hệ quản trị cơ sở dữ liệu', 3),
('FIT4011', 'Trí tuệ nhân tạo', 3),
('DNU1001', 'Triết học Mác-Lênin', 3),
('DNU1002', 'Kinh tế chính trị Mác-Lênin', 2),
('DNU1007', 'Kỹ năng mềm nâng cao', 3),
('FIT4009', 'Phân tích, thiết kế hệ thống thông tin', 3),
('FIT4012', 'Nhập môn an toàn, bảo mật thông tin', 3),
('FIT4016', 'Thiết kế, lập trình Back-End', 3),
('247C02eYoG2', 'Yoga (Chuyên sâu)', 0),
('247C02eYoG1', 'Yoga (Cơ bản)', 0),
('DNU1003', 'Chủ nghĩa xã hội khoa học', 2),
('DNU1004', 'Lịch sử Đảng Cộng sản Việt Nam', 2),
('ECM2001', 'Phương pháp nghiên cứu khoa học', 3),
('FIT4201', 'Hệ thống nhúng', 2),
('FIT4202', 'Tổng quan về IoT và Lập trình nhúng', 2),
('FIT4010', 'Công nghệ phần mềm', 3),
('BBA3004', 'Khởi nghiệp và Đổi mới sáng tạo', 3),
('FIT4103', 'Nhập môn học máy', 2),
('FIT4203', 'Lập trình IoT', 3),
('FIT4210', 'An toàn thông tin trong hệ thống IoT', 2),
('LAW2001', 'Pháp luật đại cương', 2);

INSERT INTO diem (sv_ma_sv, hp_ma_hp, gv_day, so_tiet_vang, diem_cc, diem_kt1, diem_kt2, diem_thi, ky, nam_hoc) VALUES
('1771020760', 'DNU1006', 'GV A', 0, 10.0, 8.5, 10.0, 8.5, 1, 'Năm 1'),
('1771020760', 'FIT4001', 'GV B', 0, 10.0, 8.0, 8.0, 8.0, 1, 'Năm 1'),
('1771020760', 'FIT4003', 'GV C', 0, 10.0, 10.0, 10.0, 10.0, 1, 'Năm 1'),
('1771020760', 'FIT4013', 'GV D', 0, 10.0, 10.0, 9.0, 9.5, 1, 'Năm 1'),

('1771020760', 'ENG2001', 'GV E', 0, 10.0, NULL, 7.0, 7.5, 2, 'Năm 1'),
('1771020760', 'FIT3002', 'GV F', 0, 10.0, 10.0, 10.0, 7.5, 2, 'Năm 1'),
('1771020760', 'FIT4002', 'GV G', 0, 10.0, 8.0, 10.0, 9.0, 2, 'Năm 1'),
('1771020760', 'FIT4014', 'GV H', 0, 10.0, 10.0, 10.0, 10.0, 2, 'Năm 1'),

('1771020760', 'ENG2002', 'GV I', 0, 10.0, NULL, 9.0, 9.0, 3, 'Năm 1'),
('1771020760', 'FIT3001', 'GV K', 0, 10.0, 10.0, 9.0, 10.0, 3, 'Năm 1'),
('1771020760', 'FIT4004', 'GV L', 0, 10.0, 8.0, 8.0, 8.0, 3, 'Năm 1'),
('1771020760', 'FIT4015', 'GV M', 0, 10.0, 9.5, 9.5, 9.5, 3, 'Năm 1'),

('1771020760', '247C02eYoG2', 'GV N', 0, 10.0, 10.0, NULL, 10.0, 4, 'Năm 2'),
('1771020760', '247C02eYoG1', 'GV O', 0, 10.0, 8.0, NULL, 9.0, 4, 'Năm 2'),
('1771020760', 'ENG2003', 'GV P', 0, 10.0, 7.5, 8.5, 9.7, 4, 'Năm 2'),
('1771020760', 'FIT3003', 'GV Q', 0, 10.0, 9.0, 9.5, 10.0, 4, 'Năm 2'),
('1771020760', 'FIT4005', 'GV R', 0, 10.0, 9.0, 10.0, 9.0, 4, 'Năm 2'),
('1771020760', 'FIT4007', 'GV S', 0, 10.0, 10.0, 8.0, 9.0, 4, 'Năm 2'),
('1771020760', 'FIT4018', 'GV T', 0, 10.0, 9.5, NULL, 9.5, 4, 'Năm 2'),

('1771020760', 'DNU1015', 'GV U', 0, 10.0, 8.0, NULL, 8.0, 5, 'Năm 2'),
('1771020760', 'ENG2004', 'GV V', 0, 10.0, 9.0, 9.0, 8.6, 5, 'Năm 2'),
('1771020760', 'FIT3004', 'GV W', 0, 10.0, 10.0, 9.5, 9.5, 5, 'Năm 2'),
('1771020760', 'FIT4006', 'GV X', 0, 10.0, 9.0, NULL, 9.0, 5, 'Năm 2'),
('1771020760', 'FIT4008', 'GV Y', 0, 10.0, 10.0, 10.0, 9.5, 5, 'Năm 2'),
('1771020760', 'FIT4011', 'GV Z', 0, 10.0, 10.0, 10.0, 10.0, 5, 'Năm 2'),

('1771020760', 'DNU1001', 'GV A2', 0, 8.0, NULL, 9.5, 5.2, 6, 'Năm 2'),
('1771020760', 'DNU1002', 'GV B2', 0, 8.0, 9.0, NULL, 6.6, 6, 'Năm 2'),
('1771020760', 'DNU1007', 'GV C2', 0, 10.0, 10.0, 10.0, 10.0, 6, 'Năm 2'),
('1771020760', 'FIT4009', 'GV D2', 0, 10.0, 8.0, 9.0, 9.0, 6, 'Năm 2'),
('1771020760', 'FIT4012', 'GV E2', 0, 10.0, 10.0, 9.5, 10.0, 6, 'Năm 2'),
('1771020760', 'FIT4016', 'GV F2', 0, 10.0, 7.5, 9.5, 9.5, 6, 'Năm 2'),

('1771020760', 'DNU1003', 'GV Tự Do 1', 0, 0, 0, 0, 0, 7, 'Năm 3'),
('1771020760', 'DNU1004', 'GV Tự Do 1', 0, 0, 0, 0, 0, 7, 'Năm 3'),
('1771020760', 'ECM2001', 'GV Tự Do 2', 0, 10.0, 8.0, 8.0, 0, 7, 'Năm 3'),
('1771020760', 'FIT4201', 'GV Tự Do 3', 0, 10.0, 10.0, NULL, 0, 7, 'Năm 3'),
('1771020760', 'FIT4202', 'GV Tự Do 4', 0, 10.0, 10.0, NULL, 0, 7, 'Năm 3'),
('1771020760', 'FIT4010', 'GV Tự Do 9', 0, 10.0, 9.0, 9.5, 9.5, 7, 'Năm 3'),

('1771020760', 'BBA3004', 'GV Tự Do 5', 0, 0, 0, 0, 0, 8, 'Năm 3'),
('1771020760', 'FIT4103', 'GV Tự Do 6', 0, 0, 0, 0, 0, 8, 'Năm 3'),
('1771020760', 'FIT4203', 'GV Tự Do 7', 0, 0, 0, 0, 0, 8, 'Năm 3'),
('1771020760', 'FIT4210', 'GV Tự Do 8', 0, 0, 0, 0, 0, 8, 'Năm 3'),
('1771020760', 'LAW2001', 'GV Tự Do 9', 0, 0, 0, 0, 0, 8, 'Năm 3');

INSERT INTO lich_hoc (sv_ma_sv, hp_ma_hp, gv_day, thoi_gian_bat_dau, so_tiet, ky, nam_hoc) VALUES
('1771020760', 'DNU1001', 'GV Tự Do', '2025-11-20 14:00:00+07', 3, 7, 'Năm 4', 'P301_GD2');

INSERT INTO lich_thi (sv_ma_sv, hp_ma_hp, thoi_gian_thi, so_phut) VALUES
('1771020760', 'FIT4009', '2025-12-15 08:00:00+07', 90, 'Trắc nghiệm máy'),
('1771020760', 'DNU1003', '2025-11-18 14:00:00+07', 90, 'Trắc nghiệm máy'),
('1771020760', 'DNU1004', '2025-11-24 10:00:00+07', 90, 'Trắc nghiệm máy');

