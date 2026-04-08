"""
Seed course sections for term_id=11 (Học kỳ 2 năm học 2025-2026)
Adds realistic sections for all important courses missing from this term.
Run: python3 seed_term11_sections.py
"""
import sqlite3
from datetime import date

DB_PATH = "student_advisor.db"
TERM_ID = 11

# Lecturers available: id 1-9
# Rooms available: A103, A108, A113, A117, A121, A125, A128, A133, A137, A139
ROOMS = ["A103", "A108", "A113", "A117", "A121", "A125", "A128", "A133", "A137", "A139",
         "B201", "B202", "B203", "B204", "B205", "B301", "B302", "B303"]

# day_of_week: 0=Mon, 1=Tue, 2=Wed, 3=Thu, 4=Fri, 5=Sat
# Periods: 1-5 = sáng, 6-10 = chiều

# (course_id, code_suffix, day, start_period, end_period, lecturer_id, room, max_students)
# Multiple sections per course with different cohorts/majors
SECTIONS_TO_SEED = [
    # INT1001 - Nhập môn lập trình (3TC) — id=1
    (1, "K19-CNTT-T01", 0, 1, 5, 1, "A121", 40),
    (1, "K19-CNTT-T02", 2, 1, 5, 2, "A128", 40),
    (1, "K19-KHMT-T01", 0, 6, 10, 3, "A133", 35),
    (1, "K19-HTTT-T01", 3, 1, 5, 4, "A108", 35),

    # INT1002 - Cấu trúc dữ liệu và giải thuật (3TC) — id=2
    (2, "K19-CNTT-T01", 1, 1, 5, 2, "A125", 40),
    (2, "K19-CNTT-T02", 3, 6, 10, 3, "A117", 40),
    (2, "K19-KHMT-T01", 4, 1, 5, 1, "A139", 35),

    # INT1003 - Cơ sở dữ liệu (3TC) — id=3
    (3, "K19-CNTT-T01", 2, 6, 10, 4, "A103", 40),
    (3, "K19-CNTT-T02", 4, 6, 10, 5, "A108", 40),
    (3, "K19-KHMT-T01", 1, 6, 10, 6, "A113", 35),

    # INT1008 - Trí tuệ nhân tạo (3TC) — id=8
    (8, "K18-CNTT-T01", 0, 1, 5, 1, "A121", 45),
    (8, "K18-CNTT-T02", 2, 1, 5, 2, "A128", 45),
    (8, "K18-KHMT-T01", 4, 1, 5, 3, "A133", 40),
    (8, "K18-HTTT-T01", 1, 6, 10, 4, "A117", 40),

    # INT1009 - Machine Learning (3TC) — id=9
    (9, "K18-CNTT-T01", 3, 1, 5, 5, "A125", 45),
    (9, "K18-CNTT-T02", 5, 1, 5, 6, "A139", 40),
    (9, "K18-KHMT-T01", 2, 6, 10, 1, "A103", 40),

    # INT1011 - Toán rời rạc (3TC) — id=11
    (11, "K19-CNTT-T01", 1, 1, 5, 7, "A108", 45),
    (11, "K19-CNTT-T02", 3, 1, 5, 8, "A113", 45),
    (11, "K19-KHMT-T01", 4, 6, 10, 1, "A121", 40),

    # INT1012 - Giải tích (3TC) — id=12
    (12, "K19-CNTT-T01", 2, 1, 5, 2, "A125", 45),
    (12, "K19-CNTT-T02", 4, 1, 5, 3, "A128", 45),
    (12, "K19-KHMT-T01", 0, 6, 10, 7, "A133", 40),
    (12, "K19-HTTT-T01", 5, 1, 5, 8, "A137", 40),

    # INT1015 - Kiến trúc máy tính (3TC) — id=15
    (15, "K19-CNTT-T01", 0, 6, 10, 4, "A103", 45),
    (15, "K19-CNTT-T02", 2, 6, 10, 5, "A108", 45),
    (15, "K18-CNTT-T03", 4, 1, 5, 6, "A113", 40),

    # INT1016 - Kỹ nghệ phần mềm (3TC) — id=16
    (16, "K18-CNTT-T01", 1, 1, 5, 1, "A117", 45),
    (16, "K18-CNTT-T02", 3, 6, 10, 2, "A121", 45),
    (16, "K18-KHMT-T01", 5, 6, 10, 3, "A125", 40),

    # INT1019 - An toàn thông tin (3TC) — id=17
    (17, "K18-CNTT-T01", 0, 1, 5, 5, "A128", 45),
    (17, "K18-CNTT-T02", 2, 1, 5, 6, "A133", 45),
    (17, "K18-KHMT-T01", 4, 6, 10, 7, "A139", 40),
    (17, "K18-HTTT-T01", 1, 1, 5, 8, "A103", 40),

    # INT1020 - Tương tác người-máy HCI (2TC) — id=18
    (18, "K18-CNTT-T01", 3, 1, 3, 1, "A108", 50),
    (18, "K18-CNTT-T02", 5, 1, 3, 2, "A113", 50),
    (18, "K18-KHMT-T01", 2, 6, 8, 3, "A117", 45),

    # INT1021 - Phân tích & thiết kế hệ thống (3TC) — id=19
    (19, "K18-CNTT-T01", 0, 6, 10, 4, "A121", 45),
    (19, "K18-CNTT-T02", 2, 1, 5, 5, "A125", 45),
    (19, "K18-HTTT-T01", 4, 1, 5, 6, "A128", 40),

    # INT1024 - DevOps cơ bản (3TC) — id=22
    (22, "K18-CNTT-T01", 1, 6, 10, 7, "B201", 40),
    (22, "K18-CNTT-T02", 3, 1, 5, 8, "B202", 40),

    # INT1025 - Khai phá dữ liệu (3TC) — id=23
    (23, "K18-CNTT-T01", 0, 1, 5, 1, "B203", 45),
    (23, "K18-CNTT-T02", 2, 1, 5, 2, "B204", 45),
    (23, "K18-KHMT-T01", 4, 6, 10, 3, "B205", 40),
    (23, "K18-HTTT-T01", 1, 1, 5, 4, "B301", 40),

    # INT1030 - Kiểm thử phần mềm (3TC) — id=28
    (28, "K18-CNTT-T01", 3, 6, 10, 5, "B302", 45),
    (28, "K18-CNTT-T02", 5, 1, 5, 6, "B303", 45),
    (28, "K18-KHMT-T01", 2, 6, 10, 7, "A137", 40),

    # INT1034 - Bảo mật ứng dụng Web (3TC) — id=31
    (31, "K17-CNTT-T01", 0, 6, 10, 8, "A103", 40),
    (31, "K17-CNTT-T02", 2, 6, 10, 1, "A108", 40),

    # ENG1001 - Tiếng Anh 1 (2TC) — id=36
    (36, "K19-CNTT-T01", 1, 1, 3, 9, "A113", 50),
    (36, "K19-CNTT-T02", 3, 1, 3, 8, "A117", 50),
    (36, "K19-CNTT-T03", 5, 1, 3, 7, "A121", 50),
    (36, "K19-KHMT-T01", 0, 1, 3, 6, "A125", 45),
    (36, "K19-HTTT-T01", 2, 6, 8, 5, "A128", 45),

    # ENG1003 - Tiếng Anh 3 (2TC) — id=38
    (38, "K18-CNTT-T01", 4, 1, 3, 9, "A133", 50),
    (38, "K18-CNTT-T02", 1, 6, 8, 8, "A139", 50),
    (38, "K18-KHMT-T01", 3, 6, 8, 7, "A103", 45),

    # SKL1001 - Kỹ năng mềm & học tập đại học (2TC) — id=39
    (39, "K19-CNTT-T01", 2, 1, 3, 9, "A108", 55),
    (39, "K19-CNTT-T02", 4, 1, 3, 8, "A113", 55),
    (39, "K19-KHMT-T01", 0, 1, 3, 7, "A117", 50),
    (39, "K19-HTTT-T01", 5, 6, 8, 6, "A121", 50),

    # POL1001 - Triết học Mác–Lênin (3TC) — id=41
    (41, "K19-ALL-T01",  1, 1, 5, 9, "B201", 80),
    (41, "K19-ALL-T02",  3, 1, 5, 8, "B202", 80),
    (41, "K18-ALL-T01",  0, 6, 10, 9, "B203", 80),

    # POL1003 - Chủ nghĩa xã hội khoa học (2TC) — id=42
    (42, "K18-ALL-T01", 2, 1, 3, 9, "B204", 80),
    (42, "K18-ALL-T02", 4, 1, 3, 8, "B205", 80),

    # POL1004 - Lịch sử Đảng (2TC) — id=43
    (43, "K18-ALL-T01", 1, 6, 8, 9, "B301", 80),
    (43, "K17-ALL-T01", 3, 6, 8, 8, "B302", 80),

    # POL1005 - Tư tưởng Hồ Chí Minh (2TC) — id=44
    (44, "K17-ALL-T01", 0, 1, 3, 9, "B303", 80),
    (44, "K17-ALL-T02", 2, 1, 3, 8, "A137", 80),

    # LAW1001 - Đạo đức & pháp luật CNTT (2TC) — id=45
    (45, "K18-CNTT-T01", 4, 6, 8, 1, "A103", 55),
    (45, "K18-CNTT-T02", 0, 6, 8, 2, "A108", 55),
    (45, "K17-CNTT-T01", 2, 6, 8, 3, "A113", 50),

    # PE1001 - Giáo dục thể chất 1 (1TC) — id=48
    (48, "K19-T01", 5, 1, 2, 9, "Sân TT", 60),
    (48, "K19-T02", 6, 1, 2, 8, "Sân TT", 60),

    # SE2002 - Kỹ thuật yêu cầu (2TC) — id=51
    (51, "K18-CNTT-T01", 1, 1, 3, 5, "B201", 45),
    (51, "K18-CNTT-T02", 3, 1, 3, 6, "B202", 45),

    # SE2003 - Agile/Scrum (2TC) — id=52
    (52, "K18-CNTT-T01", 2, 1, 3, 7, "B203", 45),
    (52, "K18-CNTT-T02", 4, 1, 3, 8, "B204", 45),

    # INT2001 - Thực tập doanh nghiệp (5TC) — id=32
    (32, "K17-CNTT-T01", 1, 1, 5, 1, "B205", 30),
    (32, "K17-CNTT-T02", 3, 6, 10, 2, "B301", 30),

    # IS2002 - ERP & hệ thống thông tin doanh nghiệp (3TC) — id=54
    (54, "K17-CNTT-T01", 0, 1, 5, 3, "B302", 40),
    (54, "K18-HTTT-T01", 2, 1, 5, 4, "B303", 40),

    # CS2001 - Thuật toán nâng cao (3TC) — id=55
    (55, "K17-CNTT-T01", 4, 1, 5, 5, "A137", 40),
    (55, "K17-KHMT-T01", 1, 6, 10, 6, "A103", 40),

    # UI2001 - Thiết kế UI/UX (2TC) — id=59
    (59, "K18-CNTT-T01", 3, 1, 3, 7, "A108", 45),
    (59, "K18-CNTT-T02", 5, 6, 8, 8, "A113", 45),

    # AI2001 - Học tăng cường (3TC) — id=57
    (57, "K17-CNTT-T01", 2, 1, 5, 1, "A117", 40),

    # INT1016 - Kỹ nghệ phần mềm (already added above)
    # DS2001 - Phân tích dữ liệu nâng cao (2TC) — id=60
    (60, "K18-CNTT-T01", 1, 1, 3, 2, "A121", 45),
    (60, "K18-CNTT-T02", 3, 6, 8, 3, "A125", 45),

    # CAP2001 - Chuyên đề tốt nghiệp (2TC) — id=34
    (34, "K17-CNTT-T01", 4, 1, 3, 4, "A128", 30),
    (34, "K17-KHMT-T01", 0, 1, 3, 5, "A133", 30),
]

# Exam dates
MIDTERM_DATE = "2026-03-20"
MIDTERM_TIME = "07:00-09:00"
FINAL_DATE = "2026-05-15"
FINAL_TIME = "07:00-09:00"


def seed():
    db = sqlite3.connect(DB_PATH)
    cur = db.cursor()

    # Get current max id
    max_id = cur.execute("SELECT MAX(id) FROM course_sections").fetchone()[0] or 0
    next_id = max_id + 1

    # Get existing sections to avoid duplicates
    existing = {
        (r[0], r[1]) for r in cur.execute(
            "SELECT course_id, code FROM course_sections WHERE term_id=?", (TERM_ID,)
        ).fetchall()
    }

    inserted = 0
    skipped = 0

    for (course_id, suffix, day, sp, ep, lecturer_id, room, max_stu) in SECTIONS_TO_SEED:
        # Look up course code
        course_row = cur.execute("SELECT code FROM courses WHERE id=?", (course_id,)).fetchone()
        if not course_row:
            print(f"  ⚠️  Course id={course_id} not found, skipping")
            skipped += 1
            continue

        course_code = course_row[0]
        section_code = f"{course_code}-{suffix}"

        if (course_id, section_code) in existing:
            print(f"  ⏭️  {section_code} already exists, skipping")
            skipped += 1
            continue

        current_students = 0
        exam_room = room

        cur.execute("""
            INSERT INTO course_sections (
                id, code, course_id, term_id, lecturer_id,
                max_students, current_students, room,
                day_of_week, start_period, end_period, shift, status,
                midterm_exam_date, midterm_exam_time, midterm_exam_room,
                final_exam_date, final_exam_time, final_exam_room
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            next_id, section_code, course_id, TERM_ID, lecturer_id,
            max_stu, current_students, room,
            day, sp, ep, "morning" if sp < 6 else "afternoon", "active",
            MIDTERM_DATE, MIDTERM_TIME, exam_room,
            FINAL_DATE, FINAL_TIME, exam_room
        ))

        print(f"  ✅ Inserted {section_code} (id={next_id}) day={day} periods={sp}-{ep} room={room}")
        existing.add((course_id, section_code))
        next_id += 1
        inserted += 1

    db.commit()
    db.close()

    print(f"\n🎉 Done! Inserted {inserted} sections, skipped {skipped}")
    print(f"   Term {TERM_ID} now has more diverse course offerings.")


if __name__ == "__main__":
    print(f"Seeding course sections for term_id={TERM_ID}...\n")
    seed()
