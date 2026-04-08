"""
init_db.py — Realistic mock seed for FIT-DNU Academic Advisor & Class Management

Run:
  python init_db.py --reset
  python init_db.py

Key realism:
- 1 academic year = 3 terms (HK1, HK2, HK3)
- Curriculum uses 12 program-terms (4 years * 3 terms/year)
  -> stored in Curriculum.semester = 1..12
- Cohort progression:
    K19 ~ term 1 (new intake)
    K18 ~ term 4
    K17 ~ term 7
    K16 ~ term 10 (year 4)
- Credits per cohort:
    K16: 141
    K17: 165
    K18: 166
    K19: 165
- 2 credits = 30 periods => 1 credit = 15 periods
- Schedule: 1 day 1 course, 1 shift (morning/afternoon), 5 periods each class day

This script is defensive:
- It uses "safe_create" with SQLAlchemy introspection
- Grade/Attendance/AdvisingSession seeding will auto-skip if your models require different FK fields.
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import inspect
from sqlalchemy.sql.sqltypes import String, Text, Integer, Float, Numeric, Boolean, Date, DateTime

from app.database import engine, SessionLocal, Base
from app.models.user import User, Role
from app.models.academic import (
    Cohort, Major, CohortMajor, Course, CoursePrerequisite,
    Curriculum, Term, ClassAdmin, CourseSection
)
from app.models.student import Student, Enrollment, Grade, Attendance
from app.models.lecturer import Lecturer
from app.models.finance import StudentFinanceSummary, FinanceTransaction
from app.models.document import Document, DocumentTag
from app.models.advising import AdvisingSession, Notification
from app.services.auth import get_password_hash


# -----------------------------
# Constants
# -----------------------------
CREDIT_TO_PERIODS = 15   # 1 tín = 15 tiết (vì 2 tín = 30 tiết)
DAYS = [0, 1, 2, 3, 4, 5]  # Mon..Sat (đủ để 1 ngày 1 môn)

COHORT_DEFS = [
    {"code": "K16", "name": "Khóa 16", "total_credits": 141},
    {"code": "K17", "name": "Khóa 17", "total_credits": 165},
    {"code": "K18", "name": "Khóa 18", "total_credits": 166},
    {"code": "K19", "name": "Khóa 19", "total_credits": 165},
]

MAJOR_DEFS = [
    {"code": "CNTT", "name": "Công nghệ thông tin", "description": "Ngành Công nghệ thông tin"},
    {"code": "HTTT", "name": "Hệ thống thông tin", "description": "Ngành Hệ thống thông tin"},
    {"code": "KHMT", "name": "Khoa học máy tính", "description": "Ngành Khoa học máy tính"},
    {"code": "KTPM", "name": "Kỹ thuật phần mềm", "description": "Ngành Kỹ thuật phần mềm"},
]

# "chuyên ngành thay đổi theo khóa" (mapping khác nhau)
COHORT_MAJOR_MAP = {
    "K16": ["CNTT", "HTTT"],
    "K17": ["CNTT", "KTPM"],
    "K18": ["CNTT", "KHMT", "HTTT"],
    "K19": ["CNTT", "KTPM", "KHMT", "HTTT"],
}


# -----------------------------
# Vietnamese name generator (tên "thật" kiểu Việt)
# -----------------------------
VN_LAST = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng",
    "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý", "Đinh", "Đào", "Đoàn", "Hà"
]
VN_MIDDLE = [
    "Văn", "Thị", "Minh", "Quốc", "Thanh", "Tuấn", "Ngọc", "Hữu", "Đức", "Anh",
    "Khánh", "Hồng", "Thu", "Bảo", "Gia", "Hoài", "Tú", "Đình", "Thành", "Kim"
]
VN_GIVEN = [
    "An", "Anh", "Bình", "Chi", "Dũng", "Duy", "Giang", "Hà", "Hải", "Hằng",
    "Hiếu", "Hòa", "Hoàng", "Hùng", "Huy", "Khôi", "Lan", "Linh", "Long", "Mai",
    "Minh", "My", "Nam", "Nga", "Ngân", "Nhung", "Phong", "Phúc", "Quân", "Quỳnh",
    "Sơn", "Tâm", "Thảo", "Thắng", "Thiện", "Thịnh", "Trang", "Trí", "Trung", "Tú",
    "Tùng", "Uyên", "Vi", "Vinh", "Vy", "Xuân", "Yến"
]

def gen_full_name(rng: random.Random) -> str:
    last = rng.choice(VN_LAST)
    mid = rng.choice(VN_MIDDLE)
    given = rng.choice(VN_GIVEN)
    return f"{last} {mid} {given}"


# -----------------------------
# Helpers: SQLAlchemy introspection-safe create
# -----------------------------
def _model_columns(model_cls) -> Dict[str, Any]:
    return {c.name: c for c in model_cls.__table__.columns}

def _default_for_column(col) -> Any:
    if isinstance(col.type, (String, Text)):
        return f"mock_{col.name}"
    if isinstance(col.type, Integer):
        return 0
    if isinstance(col.type, (Float, Numeric)):
        return 0.0
    if isinstance(col.type, Boolean):
        return False
    if isinstance(col.type, Date):
        return date.today()
    if isinstance(col.type, DateTime):
        return datetime.utcnow()
    return None

def safe_create(model_cls, **data):
    """
    - Filter unknown fields
    - Fill NOT NULL non-FK fields with best-effort defaults
    - Raise if required FK is missing (to avoid silent bad data)
    """
    cols = _model_columns(model_cls)
    filtered = {k: v for k, v in data.items() if k in cols}

    for name, col in cols.items():
        if name in filtered:
            continue
        if col.primary_key:
            continue
        has_default = col.default is not None or col.server_default is not None
        if col.nullable is False and not has_default:
            if getattr(col, "foreign_keys", None) and len(col.foreign_keys) > 0:
                raise ValueError(f"Missing required FK: {model_cls.__name__}.{name}")
            filtered[name] = _default_for_column(col)

    return model_cls(**filtered)

def set_first_existing(payload: Dict[str, Any], model_cls, candidates: List[str], value: Any):
    cols = _model_columns(model_cls)
    for k in candidates:
        if k in cols:
            payload[k] = value
            return

def commit(db, label: str):
    try:
        db.commit()
        print(f"✓ {label}")
    except Exception as e:
        db.rollback()
        raise RuntimeError(f"Commit failed at: {label}. Error: {e}") from e


# -----------------------------
# Academic year / term generator
# -----------------------------
def academic_year_start(today: date) -> int:
    # academic year starts in Sep
    return today.year if today.month >= 9 else (today.year - 1)

def build_terms_for_year(start_year: int) -> List[Dict[str, Any]]:
    """
    HK1: 01/09 start_year -> 31/12 start_year
    HK2: 05/01 start_year+1 -> 31/05 start_year+1
    HK3: 10/06 start_year+1 -> 10/08 start_year+1
    """
    y0, y1 = start_year, start_year + 1
    return [
        dict(code=f"{y0}-1", name=f"Học kỳ 1 năm học {y0}-{y1}", academic_year=f"{y0}-{y1}", semester=1,
             start_date=datetime(y0, 9, 1), end_date=datetime(y0, 12, 31)),
        dict(code=f"{y0}-2", name=f"Học kỳ 2 năm học {y0}-{y1}", academic_year=f"{y0}-{y1}", semester=2,
             start_date=datetime(y1, 1, 5), end_date=datetime(y1, 5, 31)),
        dict(code=f"{y0}-3", name=f"Học kỳ hè năm học {y0}-{y1}", academic_year=f"{y0}-{y1}", semester=3,
             start_date=datetime(y1, 6, 10), end_date=datetime(y1, 8, 10)),
    ]

def pick_current_term(terms: List[Term], today: date) -> Term:
    for t in terms:
        if t.start_date.date() <= today <= t.end_date.date():
            return t
    # fallback: latest term by start_date
    return sorted(terms, key=lambda x: x.start_date)[-1]

def term_by_start_and_sem(db, start_year: int, sem: int) -> Optional[Term]:
    code = f"{start_year}-{sem}"
    return db.query(Term).filter(Term.code == code).first()

def program_term_no_for_cohort(cohort_start_year: int, current_term: Term) -> int:
    # term_no = year_offset*3 + within_year_semester
    cur_start = int(current_term.code.split("-")[0])  # code like "2025-1"
    year_offset = cur_start - cohort_start_year
    within = current_term.semester
    return max(1, min(12, year_offset * 3 + within))


# -----------------------------
# Course catalog
# -----------------------------
@dataclass
class CourseDef:
    code: str
    name: str
    credits: int
    kind: str  # "theory" / "practice" / "balanced"

def make_periods(credits: int, kind: str) -> Tuple[int, int]:
    total = credits * CREDIT_TO_PERIODS
    if kind == "practice":
        return (0, total)
    if kind == "theory":
        return (total, 0)
    # balanced
    if total == 30:
        return (15, 15)
    if total == 45:
        return (30, 15)
    return (int(total * 0.6), total - int(total * 0.6))

COURSES: List[CourseDef] = [
    # Core IT
    CourseDef("INT1001", "Nhập môn lập trình", 3, "balanced"),
    CourseDef("INT1002", "Cấu trúc dữ liệu và giải thuật", 3, "balanced"),
    CourseDef("INT1003", "Cơ sở dữ liệu", 3, "balanced"),
    CourseDef("INT1004", "Lập trình hướng đối tượng", 3, "balanced"),
    CourseDef("INT1005", "Mạng máy tính", 3, "balanced"),
    CourseDef("INT1006", "Hệ điều hành", 3, "balanced"),
    CourseDef("INT1007", "Phát triển ứng dụng web", 3, "practice"),
    CourseDef("INT1008", "Trí tuệ nhân tạo", 3, "balanced"),
    CourseDef("INT1009", "Machine Learning", 3, "balanced"),
    CourseDef("INT1010", "Đồ án/Khóa luận tốt nghiệp", 10, "practice"),

    CourseDef("INT1011", "Toán rời rạc", 3, "theory"),
    CourseDef("INT1012", "Giải tích", 3, "theory"),
    CourseDef("INT1013", "Đại số tuyến tính", 3, "theory"),
    CourseDef("INT1014", "Xác suất thống kê", 3, "theory"),
    CourseDef("INT1015", "Kiến trúc máy tính", 3, "theory"),
    CourseDef("INT1016", "Kỹ nghệ phần mềm", 3, "balanced"),
    CourseDef("INT1019", "An toàn thông tin", 3, "balanced"),
    CourseDef("INT1020", "Tương tác người-máy (HCI)", 2, "theory"),
    CourseDef("INT1021", "Phân tích & thiết kế hệ thống", 3, "balanced"),
    CourseDef("INT1022", "Hệ phân tán", 3, "theory"),
    CourseDef("INT1023", "Điện toán đám mây", 3, "balanced"),
    CourseDef("INT1024", "DevOps cơ bản", 3, "practice"),
    CourseDef("INT1025", "Khai phá dữ liệu", 3, "balanced"),
    CourseDef("INT1026", "Học sâu (Deep Learning)", 3, "balanced"),
    CourseDef("INT1027", "Thị giác máy tính", 3, "balanced"),
    CourseDef("INT1028", "Xử lý ngôn ngữ tự nhiên", 3, "balanced"),
    CourseDef("INT1029", "Phát triển ứng dụng di động", 3, "practice"),
    CourseDef("INT1030", "Kiểm thử phần mềm", 3, "balanced"),
    CourseDef("INT1031", "Quản lý dự án CNTT", 2, "theory"),
    CourseDef("INT1033", "Cơ sở dữ liệu nâng cao", 3, "balanced"),
    CourseDef("INT1034", "Bảo mật ứng dụng Web", 3, "practice"),

    # Internship / seminar
    CourseDef("INT2001", "Thực tập doanh nghiệp", 5, "practice"),
    CourseDef("SEM2001", "Seminar nghề nghiệp", 1, "theory"),
    CourseDef("CAP2001", "Chuyên đề tốt nghiệp", 2, "theory"),
    CourseDef("SEM4001", "Seminar nghiên cứu", 1, "theory"),

    # General education
    CourseDef("ENG1001", "Tiếng Anh 1", 2, "theory"),
    CourseDef("ENG1002", "Tiếng Anh 2", 2, "theory"),
    CourseDef("ENG1003", "Tiếng Anh 3", 2, "theory"),
    CourseDef("SKL1001", "Kỹ năng mềm & học tập đại học", 2, "theory"),
    CourseDef("POL0001", "Sinh hoạt công dân", 1, "theory"),

    CourseDef("POL1001", "Triết học Mác–Lênin", 3, "theory"),
    CourseDef("POL1003", "Chủ nghĩa xã hội khoa học", 2, "theory"),
    CourseDef("POL1004", "Lịch sử Đảng Cộng sản Việt Nam", 2, "theory"),
    CourseDef("POL1005", "Tư tưởng Hồ Chí Minh", 2, "theory"),
    CourseDef("LAW1001", "Đạo đức & pháp luật CNTT", 2, "theory"),

    # Defense / PE (K16 old: DEF1001=5, newer: DEF1002=8)
    CourseDef("DEF1001", "Giáo dục quốc phòng–an ninh (chương trình cũ)", 5, "theory"),
    CourseDef("DEF1002", "Giáo dục quốc phòng–an ninh (chương trình mới)", 8, "theory"),
    CourseDef("PE1001", "Giáo dục thể chất 1", 1, "practice"),
    CourseDef("PE1002", "Giáo dục thể chất 2", 1, "practice"),

    # Track electives / new curriculum extras
    CourseDef("SE2001", "Kiến trúc phần mềm", 3, "theory"),
    CourseDef("SE2002", "Kỹ thuật yêu cầu", 2, "theory"),
    CourseDef("SE2003", "Agile/Scrum", 2, "theory"),
    CourseDef("IS2001", "Kho dữ liệu & BI", 3, "balanced"),
    CourseDef("IS2002", "ERP & hệ thống thông tin doanh nghiệp", 3, "theory"),
    CourseDef("CS2001", "Thuật toán nâng cao", 3, "theory"),
    CourseDef("CS2002", "Lập trình song song", 3, "practice"),
    CourseDef("AI2001", "Học tăng cường", 3, "theory"),
    CourseDef("AI2002", "MLOps căn bản", 2, "practice"),
    CourseDef("UI2001", "Thiết kế UI/UX", 2, "practice"),
    CourseDef("DS2001", "Phân tích dữ liệu nâng cao", 2, "theory"),
    CourseDef("CLD2001", "Cloud nâng cao", 3, "balanced"),
    CourseDef("SEC2001", "Web Security", 3, "practice"),

    # Generic electives (để fill đủ tín nếu cần)
    CourseDef("ELEC3001", "Chuyên đề tự chọn 1", 3, "theory"),
    CourseDef("ELEC3002", "Chuyên đề tự chọn 2", 3, "theory"),
    CourseDef("ELEC3003", "Chuyên đề tự chọn 3", 3, "theory"),
    CourseDef("ELEC3004", "Chuyên đề tự chọn 4", 3, "theory"),
]


PREREQUISITES: List[Tuple[str, str]] = [
    ("INT1002", "INT1001"),
    ("INT1004", "INT1001"),
    ("INT1003", "INT1001"),
    ("INT1006", "INT1015"),
    ("INT1005", "INT1015"),
    ("INT1008", "INT1002"),
    ("INT1009", "INT1008"),
    ("INT1026", "INT1009"),
    ("INT1025", "INT1003"),
    ("INT1033", "INT1003"),
    ("INT1034", "INT1007"),
    ("INT1027", "INT1013"),
    ("INT1028", "INT1002"),
]


# -----------------------------
# Curriculum plans
# Curriculum.semester = program_term_no 1..12
# K16 base plan total = 141 credits (exact)
# K17/K19 = 165, K18 = 166 (exact) by adding new-curriculum extras
# -----------------------------
# K16 plan: per program term credit pattern:
#   13, 12, 8, 12, 12, 8, 12, 12, 8, 12, 12, 10  => 141
PLAN_K16_COMMON: Dict[int, List[str]] = {
    1: ["INT1001", "INT1011", "INT1012", "ENG1001", "SKL1001"],                        # 13
    2: ["INT1004", "INT1013", "INT1014", "ENG1002", "POL0001"],                       # 12
    3: ["DEF1001", "ENG1003", "PE1001"],                                              # 8
    4: ["INT1002", "INT1003", "INT1015", "POL1001"],                                  # 12
    5: ["INT1006", "INT1005", "INT1007", "PE1002", "INT1031"],                        # 12 (3+3+3+1+2)
    6: ["INT1016", "INT1021", "POL1003"],                                             # 8
    7: ["INT1019", "INT1030", "INT1020", "POL1004", "LAW1001"],                       # 12 (3+3+2+2+2)
    8: ["INT1023", "INT1022", "INT1029", "INT1033"],                                  # 12
    9: ["INT2001", "POL1005", "SEM2001"],                                             # 8 (5+2+1)
    10: ["INT1008", "INT1009", "INT1025", "INT1034"],                                 # 12
    # term 11: will add 1 major-specific elective (3 credits) to make 12
    11: ["INT1028", "INT1027", "INT1026"],                                            # 9 (+ elective3 => 12)
    12: ["INT1010"],                                                                  # 10
}

# Major-specific elective for K16 term 11 (3 credits)
K16_TERM11_ELECTIVE_BY_MAJOR = {
    "CNTT": "ELEC3001",
    "KTPM": "SE2001",
    "HTTT": "IS2001",
    "KHMT": "CS2001",
}

# For new cohorts: add extras to reach 165/166
# Strategy: start from K16 plan, then:
# - Replace DEF1001 -> DEF1002 (+3 credits)
# - Add CAP2001 (2) + major elective3 (3) into term 12 (+5 credits)
# - Add INT1024 (3) + UI2001 (2) into term 6 (+5 credits)
# - Add SEM4001 (1) into term 9 (+1 credit)
# - Add major-specific 9 credits distributed in terms 8/10/11
NEW_MAJOR_9C_PACK = {
    "CNTT": ["SEC2001", "CLD2001", "IS2001"],                # 3+3+3=9
    "KTPM": ["SE2001", "SEC2001", "DS2001", "SEM2001"],      # 3+3+2+1=9 (SEM2001 already in term9, still ok: will dedup later)
    "HTTT": ["IS2001", "IS2002", "DS2001", "SEM2001"],       # 3+3+2+1=9
    "KHMT": ["CS2001", "CS2002", "AI2001"],                  # 3+3+3=9
}

def build_curriculum_for(cohort_code: str, major_code: str, course_by_code: Dict[str, CourseDef]) -> Dict[int, List[str]]:
    # deep copy
    plan = {k: list(v) for k, v in PLAN_K16_COMMON.items()}

    # add K16 term11 elective
    elec = K16_TERM11_ELECTIVE_BY_MAJOR.get(major_code, "ELEC3001")
    plan[11] = plan[11] + [elec]

    if cohort_code == "K16":
        return plan

    # New program: defense upgrade
    if "DEF1001" in plan[3]:
        plan[3] = [c for c in plan[3] if c != "DEF1001"] + ["DEF1002"]

    # term 12: thesis + capstone + major elective3
    # choose a major elective 3 credits
    major_elec3 = {
        "CNTT": "ELEC3002",
        "KTPM": "ELEC3002",
        "HTTT": "ELEC3002",
        "KHMT": "ELEC3002",
    }[major_code]
    plan[12] = ["INT1010", "CAP2001", major_elec3]  # 10+2+3=15

    # term 6: add DevOps + UI/UX (keep <=6 courses)
    plan[6] = plan[6] + ["INT1024", "UI2001"]

    # term 9: add seminar research (1 credit) (keep internship term realistic)
    plan[9] = plan[9] + ["SEM4001"]

    # add major 9 credits pack distributed:
    pack = list(NEW_MAJOR_9C_PACK.get(major_code, ["ELEC3003", "ELEC3004", "ELEC3001"]))
    # place into term8/10/11 to keep load balanced
    placement = [(8, pack[0]), (10, pack[1] if len(pack) > 1 else "ELEC3003"), (11, pack[2] if len(pack) > 2 else "ELEC3004")]
    for tno, code in placement:
        plan[tno] = plan[tno] + [code]

    # dedup within each term while preserving order
    for tno in range(1, 13):
        seen = set()
        new_list = []
        for c in plan.get(tno, []):
            if c not in seen:
                new_list.append(c)
                seen.add(c)
        plan[tno] = new_list

    # Now adjust total credits exactly for K17/K19=165, K18=166
    target = {"K17": 165, "K18": 166, "K19": 165}[cohort_code]
    total = sum(course_by_code[c].credits for t in plan.values() for c in t if c in course_by_code)

    # If short: add generic electives into term 11 or 12
    filler_pool = ["ELEC3003", "ELEC3004", "ELEC3001"]
    i = 0
    while total < target and i < 20:
        # add 1-credit first if need +1
        if target - total == 1:
            if "SEM4001" not in plan[12]:
                plan[12].append("SEM4001")
                total += course_by_code["SEM4001"].credits
            else:
                # fallback: can't do +1 => add +2 and will trim elsewhere (rare)
                plan[11].append("DS2001")
                total += course_by_code["DS2001"].credits
        else:
            code = filler_pool[i % len(filler_pool)]
            # put to term 11 (usually specialization term)
            if code not in plan[11]:
                plan[11].append(code)
                total += course_by_code[code].credits
        i += 1

    # If exceed (shouldn't happen with our design), remove last electives from term 11
    while total > target and len(plan[11]) > 0:
        last = plan[11][-1]
        if last.startswith("ELEC") or last in ("DS2001", "UI2001", "SEM4001"):
            plan[11].pop()
            total -= course_by_code[last].credits
        else:
            break

    return plan


# -----------------------------
# Lecturer assignment heuristic
# -----------------------------
def pick_lecturer_id_for_course(course_code: str, lecturer_ids: Dict[str, int]) -> int:
    # map topic => lecturer
    ai_codes = {"INT1008", "INT1009", "INT1026", "INT1027", "INT1028", "AI2001", "AI2002", "INT1025"}
    se_codes = {"INT1016", "INT1030", "INT1031", "SE2001", "SE2002", "SE2003", "INT1024", "UI2001"}
    is_codes = {"INT1003", "INT1033", "IS2001", "IS2002", "CLD2001", "INT1023"}
    if course_code in ai_codes:
        return lecturer_ids["AI"]
    if course_code in se_codes:
        return lecturer_ids["SE"]
    if course_code in is_codes:
        return lecturer_ids["IS"]
    return lecturer_ids["GEN"]


# -----------------------------
# Seeding main
# -----------------------------
def init_database(reset: bool, seed: int, students_per_cohort: int):
    rng = random.Random(seed)
    today = date.today()

    if reset:
        print("⚠️  RESET: drop_all + create_all")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    else:
        Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if not reset and db.query(Role).count() > 0:
            print("Database already initialized. Use --reset to reseed.")
            return

        # ---------- Roles ----------
        roles = [
            safe_create(Role, id=1, name="admin", description="Quản trị viên hệ thống"),
            safe_create(Role, id=2, name="staff", description="Cán bộ giáo vụ/phòng đào tạo"),
            safe_create(Role, id=3, name="lecturer", description="Giảng viên"),
            safe_create(Role, id=4, name="advisor", description="Cố vấn học tập/Chủ nhiệm lớp"),
            safe_create(Role, id=5, name="student", description="Sinh viên"),
        ]
        db.add_all(roles)
        commit(db, "Created roles")

        # ---------- Terms: generate last 4 academic years + current year (enough for K16..K19) ----------
        y0 = academic_year_start(today)  # current academic year start
        term_objs: List[Term] = []
        # create academic years from y0-3 .. y0 (4 years)
        for start_year in range(y0 - 3, y0 + 1):
            for t in build_terms_for_year(start_year):
                is_current = (t["start_date"].date() <= today <= t["end_date"].date())
                term_objs.append(
                    safe_create(
                        Term,
                        code=t["code"],
                        name=t["name"],
                        academic_year=t["academic_year"],
                        semester=t["semester"],
                        start_date=t["start_date"],
                        end_date=t["end_date"],
                        is_current=is_current,
                    )
                )
        db.add_all(term_objs)
        commit(db, "Created terms (3 terms/year)")

        terms_db = db.query(Term).all()
        current_term = pick_current_term(terms_db, today)

        # ---------- Cohorts: make K19 start this academic year, K16 older by 3 years ----------
        cohorts: List[Cohort] = []
        # K19 start_year=y0, K18=y0-1, K17=y0-2, K16=y0-3
        cohort_start_year = {"K19": y0, "K18": y0 - 1, "K17": y0 - 2, "K16": y0 - 3}
        for idx, c in enumerate(COHORT_DEFS, start=1):
            cohorts.append(
                safe_create(
                    Cohort,
                    id=idx,
                    code=c["code"],
                    name=c["name"],
                    start_year=cohort_start_year[c["code"]],
                    total_credits=c["total_credits"],
                )
            )
        db.add_all(cohorts)
        commit(db, "Created cohorts")

        cohort_by_code = {c.code: c for c in db.query(Cohort).all()}

        # ---------- Majors ----------
        majors: List[Major] = []
        for idx, m in enumerate(MAJOR_DEFS, start=1):
            majors.append(safe_create(Major, id=idx, code=m["code"], name=m["name"], description=m["description"]))
        db.add_all(majors)
        commit(db, "Created majors")
        major_by_code = {m.code: m for m in db.query(Major).all()}

        # ---------- CohortMajor mapping ----------
        cohort_majors: List[CohortMajor] = []
        cm_id = 1
        for cohort_code, mlist in COHORT_MAJOR_MAP.items():
            for mc in mlist:
                cohort_majors.append(
                    safe_create(
                        CohortMajor,
                        id=cm_id,
                        cohort_id=cohort_by_code[cohort_code].id,
                        major_id=major_by_code[mc].id,
                        total_credits=cohort_by_code[cohort_code].total_credits,
                    )
                )
                cm_id += 1
        db.add_all(cohort_majors)
        commit(db, "Created cohort-major mappings")
        cohort_majors_db = db.query(CohortMajor).all()
        cm_by = {(cm.cohort_id, cm.major_id): cm for cm in cohort_majors_db}

        # ---------- Courses ----------
        # build lookup for credits
        course_def_by_code: Dict[str, CourseDef] = {c.code: c for c in COURSES}

        course_rows: List[Course] = []
        for c in COURSES:
            th, pr = make_periods(c.credits, c.kind)
            course_rows.append(
                safe_create(
                    Course,
                    code=c.code,
                    name=c.name,
                    credits=c.credits,
                    theory_periods=th,
                    practice_periods=pr,
                )
            )
        db.add_all(course_rows)
        commit(db, "Created courses")
        courses_db = db.query(Course).all()
        course_by_code = {c.code: c for c in courses_db}

        # ---------- Prerequisites ----------
        prereq_rows = []
        for course_code, pre_code in PREREQUISITES:
            if course_code in course_by_code and pre_code in course_by_code:
                prereq_rows.append(
                    safe_create(
                        CoursePrerequisite,
                        course_id=course_by_code[course_code].id,
                        prerequisite_id=course_by_code[pre_code].id,
                    )
                )
        db.add_all(prereq_rows)
        commit(db, "Created prerequisites")

        # ---------- Curriculum ----------
        curriculum_rows: List[Curriculum] = []
        for cm in cohort_majors_db:
            cohort_code = next(c.code for c in cohorts_db if c.id == cm.cohort_id) if False else None

        cohorts_db = db.query(Cohort).all()
        majors_db = db.query(Major).all()
        cohort_code_by_id = {c.id: c.code for c in cohorts_db}
        major_code_by_id = {m.id: m.code for m in majors_db}

        for cm in cohort_majors_db:
            ccode = cohort_code_by_id[cm.cohort_id]
            mcode = major_code_by_id[cm.major_id]
            plan = build_curriculum_for(ccode, mcode, course_def_by_code)

            for term_no in range(1, 13):
                for code in plan.get(term_no, []):
                    if code not in course_by_code:
                        continue
                    # required: everything in plan is required (đủ rõ)
                    curriculum_rows.append(
                        safe_create(
                            Curriculum,
                            cohort_major_id=cm.id,
                            course_id=course_by_code[code].id,
                            semester=term_no,      # program-term 1..12
                            is_required=True,
                        )
                    )

        db.add_all(curriculum_rows)
        commit(db, "Created curriculum (12 program-terms per cohort-major)")

        # ---------- Users ----------
        hashed_pw = get_password_hash("password123")

        # Admin / staff names "thật"
        admin_user = safe_create(User, email="admin@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                 full_name="Nguyễn Minh Khôi", phone="0901000001", role_id=1)
        staff1 = safe_create(User, email="daotao@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                             full_name="Trần Thị Hằng", phone="0901000002", role_id=2)
        staff2 = safe_create(User, email="giaovu@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                             full_name="Lê Văn Hiếu", phone="0901000003", role_id=2)

        # Lecturers + Advisors
        lec_ai_user = safe_create(User, email="giangvien.ai@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                  full_name="Phạm Minh Dũng", phone="0902000001", role_id=3)
        lec_se_user = safe_create(User, email="giangvien.se@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                  full_name="Hoàng Thị Mai", phone="0902000002", role_id=3)
        lec_is_user = safe_create(User, email="giangvien.is@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                  full_name="Đặng Văn Trung", phone="0902000003", role_id=3)

        adv_cntt_user = safe_create(User, email="cvht.cntt@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                   full_name="Ngô Thị Lan", phone="0902000011", role_id=4)
        adv_ktpm_user = safe_create(User, email="cvht.ktpm@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                   full_name="Bùi Văn Sơn", phone="0902000012", role_id=4)
        adv_htt_user = safe_create(User, email="cvht.htt@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                  full_name="Dương Thị Ngân", phone="0902000013", role_id=4)
        adv_khmt_user = safe_create(User, email="cvht.khmt@test.fitdnu.edu.vn", hashed_password=hashed_pw,
                                   full_name="Đỗ Minh Quân", phone="0902000014", role_id=4)

        base_users = [admin_user, staff1, staff2, lec_ai_user, lec_se_user, lec_is_user,
                      adv_cntt_user, adv_ktpm_user, adv_htt_user, adv_khmt_user]
        db.add_all(base_users)
        commit(db, "Created base users")

        users_db = db.query(User).all()
        user_by_email = {u.email: u for u in users_db}

        lecturers = [
            safe_create(Lecturer, user_id=user_by_email["giangvien.ai@test.fitdnu.edu.vn"].id, lecturer_code="GV001",
                        department="Khoa CNTT", title="ThS.", specialization="AI/ML", is_advisor=False),
            safe_create(Lecturer, user_id=user_by_email["giangvien.se@test.fitdnu.edu.vn"].id, lecturer_code="GV002",
                        department="Khoa CNTT", title="ThS.", specialization="Software Engineering", is_advisor=False),
            safe_create(Lecturer, user_id=user_by_email["giangvien.is@test.fitdnu.edu.vn"].id, lecturer_code="GV003",
                        department="Khoa CNTT", title="ThS.", specialization="Information Systems", is_advisor=False),

            safe_create(Lecturer, user_id=user_by_email["cvht.cntt@test.fitdnu.edu.vn"].id, lecturer_code="GV101",
                        department="Khoa CNTT", title="ThS.", specialization="CVHT CNTT", is_advisor=True),
            safe_create(Lecturer, user_id=user_by_email["cvht.ktpm@test.fitdnu.edu.vn"].id, lecturer_code="GV102",
                        department="Khoa CNTT", title="ThS.", specialization="CVHT KTPM", is_advisor=True),
            safe_create(Lecturer, user_id=user_by_email["cvht.htt@test.fitdnu.edu.vn"].id, lecturer_code="GV103",
                        department="Khoa CNTT", title="ThS.", specialization="CVHT HTTT", is_advisor=True),
            safe_create(Lecturer, user_id=user_by_email["cvht.khmt@test.fitdnu.edu.vn"].id, lecturer_code="GV104",
                        department="Khoa CNTT", title="ThS.", specialization="CVHT KHMT", is_advisor=True),
        ]
        db.add_all(lecturers)
        commit(db, "Created lecturers")

        lecturers_db = db.query(Lecturer).all()
        # For CourseSection.lecturer_id
        lecturer_ids = {
            "AI": next(l.id for l in lecturers_db if l.lecturer_code == "GV001"),
            "SE": next(l.id for l in lecturers_db if l.lecturer_code == "GV002"),
            "IS": next(l.id for l in lecturers_db if l.lecturer_code == "GV003"),
            "GEN": next(l.id for l in lecturers_db if l.lecturer_code == "GV002"),
        }
        advisor_ids_by_major = {
            "CNTT": next(l.id for l in lecturers_db if l.lecturer_code == "GV101"),
            "KTPM": next(l.id for l in lecturers_db if l.lecturer_code == "GV102"),
            "HTTT": next(l.id for l in lecturers_db if l.lecturer_code == "GV103"),
            "KHMT": next(l.id for l in lecturers_db if l.lecturer_code == "GV104"),
        }

        # ---------- ClassAdmin: create for all cohort-major ----------
        class_admins: List[ClassAdmin] = []
        class_id = 1
        for cohort_code, mlist in COHORT_MAJOR_MAP.items():
            for mcode in mlist:
                cohort = cohort_by_code[cohort_code]
                major = major_by_code[mcode]
                class_admins.append(
                    safe_create(
                        ClassAdmin,
                        id=class_id,
                        code=f"D{cohort_code[-2:]}{mcode}1",
                        name=f"Lớp {cohort_code}-{mcode}-01",
                        cohort_id=cohort.id,
                        major_id=major.id,
                        advisor_id=advisor_ids_by_major[mcode],
                    )
                )
                class_id += 1
        db.add_all(class_admins)
        commit(db, "Created class admins")

        class_by = {(c.cohort_id, c.major_id): c for c in db.query(ClassAdmin).all()}

        # ---------- Students: realistic per cohort ----------
        # Determine each cohort "current program term_no" based on current_term and cohort.start_year
        cohort_current_termno = {}
        for c in cohorts_db:
            cohort_current_termno[c.code] = program_term_no_for_cohort(c.start_year, current_term)

        # Create student users and student profiles
        student_users: List[User] = []
        students: List[Student] = []

        def make_student_email(cohort_code: str, i: int) -> str:
            return f"{cohort_code.lower()}.sv{i:03d}@student.test.fitdnu.edu.vn"

        # allocate
        for cohort_code in ["K19", "K18", "K17", "K16"]:
            for i in range(1, students_per_cohort + 1):
                full_name = gen_full_name(rng)
                email = make_student_email(cohort_code, i)
                phone = f"09{rng.randint(10000000, 99999999)}"
                student_users.append(
                    safe_create(
                        User,
                        email=email,
                        hashed_password=hashed_pw,
                        full_name=full_name,
                        phone=phone,
                        role_id=5,
                    )
                )

        db.add_all(student_users)
        commit(db, "Created student users")

        # refresh user ids
        students_users_db = db.query(User).filter(User.role_id == 5).all()
        # group by cohort from email prefix
        users_by_cohort: Dict[str, List[User]] = {"K16": [], "K17": [], "K18": [], "K19": []}
        for u in students_users_db:
            prefix = u.email.split(".")[0].upper()  # "k19"
            if prefix in users_by_cohort:
                users_by_cohort[prefix].append(u)

        # Create student rows
        for cohort_code, ulist in users_by_cohort.items():
            cohort = cohort_by_code[cohort_code]
            term_no = cohort_current_termno[cohort_code]  # realistic: K19=1, K18=4, K17=7, K16=10 (if current HK1)
            for idx, u in enumerate(sorted(ulist, key=lambda x: x.email), start=1):
                major_code = rng.choice(COHORT_MAJOR_MAP[cohort_code])
                major = major_by_code[major_code]
                class_admin = class_by[(cohort.id, major.id)]

                # credit earned roughly proportional to completed program terms
                completed_terms = max(0, term_no - 1)
                # average 12 credits/term for K16 plan; for newer cohorts often higher
                avg_per_term = 12 if cohort_code == "K16" else 13
                earned_est = completed_terms * avg_per_term
                # clamp close to graduation total
                earned = min(cohort.total_credits, max(0, int(earned_est * rng.uniform(0.85, 1.02))))

                gpa10 = round(rng.uniform(6.0, 8.9), 2)
                gpa4 = round(min(4.0, max(0.0, gpa10 / 2.5)), 2)

                students.append(
                    safe_create(
                        Student,
                        user_id=u.id,
                        student_code=f"{cohort_code}SV{idx:04d}",
                        cohort_id=cohort.id,
                        major_id=major.id,
                        class_admin_id=class_admin.id,
                        date_of_birth=date(2004, rng.randint(1, 12), rng.randint(1, 28)),
                        gender=rng.choice(["Nam", "Nữ"]),
                        citizen_id=str(100000000000 + rng.randint(0, 899999999999)),
                        nationality="Việt Nam",
                        ethnicity="Kinh",
                        address=rng.choice(["Hà Nội", "Hưng Yên", "Nam Định", "Hải Phòng", "Nghệ An"]),
                        current_semester=term_no,            # program-term 1..12
                        total_credits_earned=earned,
                        gpa_10=gpa10,
                        gpa_4=gpa4,
                        academic_status=rng.choices(["normal", "warning"], weights=[0.85, 0.15])[0],
                        enrollment_status="active",
                    )
                )

        db.add_all(students)
        commit(db, "Created students (realistic progression K16..K19)")

        students_db = db.query(Student).all()

        # ---------- Create CourseSections for all cohort-major & program-term 1..current_term_no ----------
        # For each cohort-major, for each program-term, map to real Term by (cohort.start_year + year_offset, sem_in_year)
        # year_offset = (term_no-1)//3, sem_in_year = (term_no-1)%3 + 1
        sections: List[CourseSection] = []
        section_id = 1

        # Preload curriculum by cm + term_no
        curriculum_db = db.query(Curriculum).all()
        cur_by_cm_term: Dict[Tuple[int, int], List[int]] = {}
        for cur in curriculum_db:
            cur_by_cm_term.setdefault((cur.cohort_major_id, cur.semester), []).append(cur.course_id)

        # Build sections only for terms that exist in DB range and that are <= cohort_current_termno[cohort]
        for cm in cohort_majors_db:
            ccode = cohort_code_by_id[cm.cohort_id]
            mcode = major_code_by_id[cm.major_id]
            cohort = cohort_by_code[ccode]
            max_term_no = cohort_current_termno[ccode]

            for term_no in range(1, max_term_no + 1):
                year_offset = (term_no - 1) // 3
                sem_in_year = ((term_no - 1) % 3) + 1
                start_year = cohort.start_year + year_offset
                term_obj = term_by_start_and_sem(db, start_year, sem_in_year)
                if not term_obj:
                    continue

                course_ids = cur_by_cm_term.get((cm.id, term_no), [])
                if not course_ids:
                    continue

                # schedule per term: 1 day 1 course, 5 periods, shift alternates
                for idx_c, course_id in enumerate(course_ids[:6]):  # cap 6 courses/term
                    course_code = next((c.code for c in courses_db if c.id == course_id), None)
                    if not course_code:
                        continue

                    dow = DAYS[idx_c % len(DAYS)]
                    shift = "morning" if idx_c % 2 == 0 else "afternoon"
                    room = f"A{100 + rng.randint(1, 40)}"

                    lecturer_id = pick_lecturer_id_for_course(course_code, lecturer_ids)

                    sections.append(
                        safe_create(
                            CourseSection,
                            id=section_id,
                            code=f"{course_code}-{ccode}-{mcode}-T{term_no:02d}",
                            course_id=course_id,
                            term_id=term_obj.id,
                            lecturer_id=lecturer_id,
                            max_students=60,
                            current_students=0,
                            room=room,
                            day_of_week=dow,
                            start_period=1,
                            end_period=5,
                            shift=shift,
                            status="open" if term_obj.end_date.date() >= today else "closed",
                        )
                    )
                    section_id += 1

        db.add_all(sections)
        commit(db, "Created course sections (by cohort-major & program-term)")

        sections_db = db.query(CourseSection).all()
        # fast lookup: (term_id, course_id, cohort_code, major_code, term_no) -> section
        section_lookup: Dict[Tuple[int, int, str, str, int], CourseSection] = {}
        for s in sections_db:
            parts = s.code.split("-")
            # code: COURSE-CCODE-MCODE-Txx
            if len(parts) >= 4 and parts[-1].startswith("T"):
                course_code = parts[0]
                ccode = parts[1]
                mcode = parts[2]
                term_no = int(parts[3][1:])
                section_lookup[(s.term_id, s.course_id, ccode, mcode, term_no)] = s

        # ---------- Enrollments + Grades + Attendance ----------
        enrollments: List[Enrollment] = []

        # for grade/attendance seed
        grade_rows: List[Grade] = []
        attendance_rows: List[Attendance] = []

        grade_cols = _model_columns(Grade)
        att_cols = _model_columns(Attendance)

        def create_grade_for_enrollment(e: Enrollment):
            # typical component scores
            cc = round(rng.uniform(7.0, 10.0), 1)
            kt1 = round(rng.uniform(6.0, 10.0), 1)
            kt2 = round(rng.uniform(5.5, 10.0), 1)
            thi = round(rng.uniform(5.0, 10.0), 1)
            tb10 = round(0.1 * cc + 0.2 * kt1 + 0.2 * kt2 + 0.5 * thi, 1)

            if tb10 >= 8.5:
                tb4, letter = 4.0, "A"
            elif tb10 >= 7.8:
                tb4, letter = 3.5, "B+"
            elif tb10 >= 7.0:
                tb4, letter = 3.0, "B"
            elif tb10 >= 6.3:
                tb4, letter = 2.5, "C+"
            elif tb10 >= 5.5:
                tb4, letter = 2.0, "C"
            elif tb10 >= 4.0:
                tb4, letter = 1.0, "D"
            else:
                tb4, letter = 0.0, "F"

            payload: Dict[str, Any] = {}
            set_first_existing(payload, Grade, ["enrollment_id"], e.id)
            set_first_existing(payload, Grade, ["student_id"], e.student_id)
            set_first_existing(payload, Grade, ["section_id"], e.section_id)

            # map common fields if exist
            for k, v in [
                ("attendance_score", cc), ("chuyencan", cc),
                ("test1_score", kt1), ("midterm1_score", kt1),
                ("test2_score", kt2), ("midterm2_score", kt2),
                ("final_score", thi), ("exam_score", thi),
                ("avg_score_10", tb10), ("tbchp_10", tb10), ("gpa_10", tb10),
                ("score_4", tb4), ("gpa_4", tb4),
                ("letter_grade", letter), ("grade_letter", letter),
            ]:
                if k in grade_cols:
                    payload[k] = v

            if "is_pass" in grade_cols:
                payload["is_pass"] = (tb10 >= 4.0)
            if "passed" in grade_cols:
                payload["passed"] = (tb10 >= 4.0)

            grade_rows.append(safe_create(Grade, **payload))

        def create_attendance_for_enrollment(e: Enrollment, sessions: int = 5):
            sec = db.query(CourseSection).filter(CourseSection.id == e.section_id).first()
            term = db.query(Term).filter(Term.id == sec.term_id).first()
            start = term.start_date.date()
            # find first class date matching day_of_week
            delta = (sec.day_of_week - start.weekday()) % 7
            first_class = start + timedelta(days=delta)

            for k in range(sessions):
                class_date = first_class + timedelta(days=7 * k)
                payload: Dict[str, Any] = {}
                set_first_existing(payload, Attendance, ["enrollment_id"], e.id)
                set_first_existing(payload, Attendance, ["student_id"], e.student_id)
                set_first_existing(payload, Attendance, ["section_id"], e.section_id)
                set_first_existing(payload, Attendance, ["attendance_date", "date"], class_date)
                if "status" in att_cols:
                    payload["status"] = rng.choices(["present", "late", "absent"], weights=[0.86, 0.10, 0.04])[0]
                if "note" in att_cols:
                    payload["note"] = ""
                attendance_rows.append(safe_create(Attendance, **payload))

        # enroll each student for all program-terms up to their current_semester
        for st in students_db:
            cohort_code = cohort_code_by_id[st.cohort_id]
            major_code = major_code_by_id[st.major_id]
            cm = cm_by[(st.cohort_id, st.major_id)]
            cohort = cohort_by_code[cohort_code]

            for term_no in range(1, st.current_semester + 1):
                year_offset = (term_no - 1) // 3
                sem_in_year = ((term_no - 1) % 3) + 1
                start_year = cohort.start_year + year_offset
                term_obj = term_by_start_and_sem(db, start_year, sem_in_year)
                if not term_obj:
                    continue

                course_ids = cur_by_cm_term.get((cm.id, term_no), [])
                if not course_ids:
                    continue

                # enroll max 6 courses/term (schedule constraint)
                for course_id in course_ids[:6]:
                    sec = section_lookup.get((term_obj.id, course_id, cohort_code, major_code, term_no))
                    if not sec:
                        continue
                    status = "completed" if term_obj.end_date.date() < today else ("enrolled" if term_obj.is_current else "completed")
                    enrollments.append(safe_create(Enrollment, student_id=st.id, section_id=sec.id, status=status))

        db.add_all(enrollments)
        commit(db, "Created enrollments (history + current)")

        # update section current_students
        section_counts: Dict[int, int] = {}
        for e in db.query(Enrollment).all():
            section_counts[e.section_id] = section_counts.get(e.section_id, 0) + 1
        for s in db.query(CourseSection).all():
            s.current_students = section_counts.get(s.id, 0)
        commit(db, "Updated section current_students")

        # Grades for completed enrollments (skip if model incompatible)
        try:
            completed_enrs = db.query(Enrollment).filter(Enrollment.status == "completed").all()
            for e in completed_enrs[:5000]:  # safety cap
                create_grade_for_enrollment(e)
            if grade_rows:
                db.add_all(grade_rows)
                commit(db, "Created grades (completed enrollments)")
        except Exception as ex:
            db.rollback()
            print(f"⚠️ Skip grades seed (model mismatch): {ex}")

        # Attendance for current term enrollments (skip if model incompatible)
        try:
            current_enrs = db.query(Enrollment).join(CourseSection, Enrollment.section_id == CourseSection.id)\
                .filter(CourseSection.term_id == current_term.id)\
                .filter(Enrollment.status == "enrolled").all()
            for e in current_enrs[:2000]:
                create_attendance_for_enrollment(e, sessions=5)
            if attendance_rows:
                db.add_all(attendance_rows)
                commit(db, "Created attendance (current term)")
        except Exception as ex:
            db.rollback()
            print(f"⚠️ Skip attendance seed (model mismatch): {ex}")

        # ---------- Finance: per student per current term ----------
        finance_rows: List[StudentFinanceSummary] = []
        txn_rows: List[FinanceTransaction] = []
        student_ids_current = sorted({e.student_id for e in db.query(Enrollment).join(CourseSection).filter(CourseSection.term_id == current_term.id).all()})

        for sid in student_ids_current:
            tuition = rng.choice([14500000, 15000000, 15500000])
            # some pay full, some partial
            paid_total = tuition if rng.random() < 0.65 else rng.choice([5000000, 7000000, 10000000, 12000000])
            paid_total = min(tuition, paid_total)
            debt = max(0, tuition - paid_total)

            summary = safe_create(
                StudentFinanceSummary,
                student_id=sid,
                term_id=current_term.id,
                tuition_fee=tuition,
                discount=0,
                paid_amount=paid_total,
                debt_amount=debt,
                payment_deadline=datetime.combine(current_term.start_date.date() + timedelta(days=45), datetime.min.time()),
                status="paid" if debt == 0 else ("partial" if paid_total > 0 else "unpaid"),
            )
            db.add(summary)
            db.flush()

            # split to 1-2 transactions if partial
            if paid_total > 0:
                first = min(paid_total, rng.choice([5000000, 7000000, 10000000]))
                second = paid_total - first
                txn_rows.append(
                    safe_create(
                        FinanceTransaction,
                        summary_id=summary.id,
                        amount=first,
                        transaction_type="payment",
                        payment_method=rng.choice(["bank_transfer", "cash"]),
                        reference_code=f"TXN-{sid}-01",
                        note="Đợt 1",
                        transaction_date=datetime.combine(current_term.start_date.date() + timedelta(days=5), datetime.min.time()),
                    )
                )
                if second > 0:
                    txn_rows.append(
                        safe_create(
                            FinanceTransaction,
                            summary_id=summary.id,
                            amount=second,
                            transaction_type="payment",
                            payment_method=rng.choice(["bank_transfer", "cash"]),
                            reference_code=f"TXN-{sid}-02",
                            note="Đợt 2",
                            transaction_date=datetime.combine(current_term.start_date.date() + timedelta(days=25), datetime.min.time()),
                        )
                    )

        commit(db, "Created finance summaries (current term)")
        if txn_rows:
            db.add_all(txn_rows)
            commit(db, "Created finance transactions (current term)")

        # ---------- Documents for RAG ----------
        staff_user_id = user_by_email["daotao@test.fitdnu.edu.vn"].id
        lec_ai_user_id = user_by_email["giangvien.ai@test.fitdnu.edu.vn"].id

        docs = [
            safe_create(
                Document,
                title="Quy chế đào tạo theo tín chỉ (FIT-DNU)",
                description="Quy định đăng ký học phần, điều kiện dự thi, tính điểm (10/4/chữ), cảnh báo học vụ, học phí.",
                category="regulation",
                is_public=True,
                uploaded_by=staff_user_id,
            ),
            safe_create(
                Document,
                title="Hướng dẫn xếp lịch: 1 ngày 1 môn, 1 buổi 5 tiết",
                description="Nguyên tắc xếp lịch và xử lý trùng lịch; ví dụ minh họa theo 3 kỳ/năm.",
                category="guide",
                is_public=True,
                uploaded_by=staff_user_id,
            ),
            safe_create(
                Document,
                title="Đề cương chi tiết INT1001 - Nhập môn lập trình",
                description="Mục tiêu, nội dung, cấu trúc điểm: chuyên cần/kiểm tra/thi, tài liệu học tập.",
                category="syllabus",
                is_public=True,
                uploaded_by=lec_ai_user_id,
                course_id=course_by_code["INT1001"].id if "course_id" in _model_columns(Document) else None,
            ),
            safe_create(
                Document,
                title="Slide bài giảng INT1003 - Cơ sở dữ liệu",
                description="Slide + bài tập thực hành SQL, chuẩn bị cho đồ án/khóa luận.",
                category="slide",
                is_public=True,
                uploaded_by=lec_ai_user_id,
                course_id=course_by_code["INT1003"].id if "course_id" in _model_columns(Document) else None,
            ),
        ]
        db.add_all(docs)
        commit(db, "Created documents")

        docs_db = db.query(Document).all()
        title_to_doc = {d.title: d for d in docs_db}

        doc_tags = []
        def add_tags(title: str, tags: List[str]):
            d = title_to_doc.get(title)
            if not d:
                return
            for tg in tags:
                doc_tags.append(safe_create(DocumentTag, document_id=d.id, tag=tg))

        add_tags("Quy chế đào tạo theo tín chỉ (FIT-DNU)", ["quy chế", "tín chỉ", "đăng ký", "điểm", "học phí"])
        add_tags("Hướng dẫn xếp lịch: 1 ngày 1 môn, 1 buổi 5 tiết", ["lịch học", "xếp lịch", "1 ngày 1 môn"])
        add_tags("Đề cương chi tiết INT1001 - Nhập môn lập trình", ["đề cương", "INT1001", "lập trình"])
        add_tags("Slide bài giảng INT1003 - Cơ sở dữ liệu", ["slide", "INT1003", "SQL"])

        if doc_tags:
            db.add_all(doc_tags)
            commit(db, "Created document tags")

        # ---------- Notifications ----------
        staff_sender_id = user_by_email["giaovu@test.fitdnu.edu.vn"].id
        notifications = []
        # notify some students
        some_students = sorted(students_db, key=lambda x: x.id)[: min(30, len(students_db))]
        for st in some_students:
            stu_user = db.query(User).filter(User.id == st.user_id).first()
            if not stu_user:
                continue
            notifications.append(
                safe_create(
                    Notification,
                    sender_id=staff_sender_id,
                    recipient_id=stu_user.id,
                    title="Nhắc nhở học phí",
                    content="Vui lòng kiểm tra công nợ học phí trong mục Tài chính. Hạn đóng theo thông báo của Phòng đào tạo.",
                    notification_type="reminder",
                )
            )
            notifications.append(
                safe_create(
                    Notification,
                    sender_id=None,
                    recipient_id=stu_user.id,
                    title="Gợi ý đăng ký học phần theo CTĐT",
                    content="Bạn có thể dùng AI Advisor để gợi ý học phần theo CTĐT khung (12 kỳ) và kiểm tra tiên quyết + lịch học.",
                    notification_type="system",
                )
            )
        db.add_all(notifications)
        commit(db, "Created notifications")

        # ---------- Advising sessions (optional; skip if model differs) ----------
        try:
            adv_cols = _model_columns(AdvisingSession)
            advising_rows = []
            # pick an advisor user id
            adv_user_id = user_by_email["cvht.cntt@test.fitdnu.edu.vn"].id

            for st in some_students[:15]:
                stu_user = db.query(User).filter(User.id == st.user_id).first()
                if not stu_user:
                    continue
                payload: Dict[str, Any] = {}
                set_first_existing(payload, AdvisingSession, ["student_id", "student_user_id", "user_id"], stu_user.id)
                set_first_existing(payload, AdvisingSession, ["advisor_id", "advisor_user_id"], adv_user_id)
                if "topic" in adv_cols:
                    payload["topic"] = "Gợi ý đăng ký học phần kỳ tới theo CTĐT và tiên quyết"
                if "question" in adv_cols:
                    payload["question"] = "Em nên đăng ký những môn nào để đúng CTĐT, không trùng lịch và đủ điều kiện tiên quyết?"
                if "answer" in adv_cols:
                    payload["answer"] = "Đề xuất theo CTĐT 12 kỳ + kiểm tra tiên quyết + ràng buộc 1 ngày 1 môn; ưu tiên môn bắt buộc trước."
                if "created_at" in adv_cols:
                    payload["created_at"] = datetime.utcnow()
                advising_rows.append(safe_create(AdvisingSession, **payload))

            if advising_rows:
                db.add_all(advising_rows)
                commit(db, "Created advising sessions")
        except Exception as ex:
            db.rollback()
            print(f"⚠️ Skip advising sessions seed (model mismatch): {ex}")

        # ---------- Summary ----------
        print("\n" + "=" * 72)
        print("✅ Seed done — realistic cohorts, 3 terms/year, 12-term curriculum, real names.")
        print("=" * 72)
        print("\n📋 Test Accounts (password: password123)")
        print("- Admin:   admin@test.fitdnu.edu.vn")
        print("- Staff:   daotao@test.fitdnu.edu.vn | giaovu@test.fitdnu.edu.vn")
        print("- Lecturer: giangvien.ai@test.fitdnu.edu.vn | giangvien.se@test.fitdnu.edu.vn | giangvien.is@test.fitdnu.edu.vn")
        print("- Advisor: cvht.cntt@test.fitdnu.edu.vn | cvht.ktpm@test.fitdnu.edu.vn | cvht.htt@test.fitdnu.edu.vn | cvht.khmt@test.fitdnu.edu.vn")
        print("- Students: k19.sv001@student.test.fitdnu.edu.vn ... (and K18/K17/K16)")

        print(f"\n🗓 Current term: {current_term.code} ({current_term.name})")
        for code in ["K19", "K18", "K17", "K16"]:
            print(f" - {code} current program-term_no ~ {cohort_current_termno[code]} (1..12)")

    finally:
        db.close()


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--reset", action="store_true", help="Drop all tables and reseed from scratch")
    p.add_argument("--seed", type=int, default=42, help="Random seed")
    p.add_argument("--students-per-cohort", type=int, default=8, help="How many students per cohort (K16..K19)")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    init_database(reset=args.reset, seed=args.seed, students_per_cohort=args.students_per_cohort)
