from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# Configure engine connection args based on database type
connect_args = {}
engine_kwargs = {
    "pool_pre_ping": True,
}

if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite needs check_same_thread=False for FastAPI async compatibility
    connect_args = {"check_same_thread": False}
else:
    engine_kwargs.update(
        {
            "pool_size": settings.DB_POOL_SIZE,
            "max_overflow": settings.DB_MAX_OVERFLOW,
            "pool_timeout": settings.DB_POOL_TIMEOUT,
            "pool_recycle": settings.DB_POOL_RECYCLE,
        }
    )

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    **engine_kwargs,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_runtime_indexes() -> None:
    """Create helpful indexes at startup for supported relational databases."""
    index_sql = [
        "CREATE INDEX IF NOT EXISTS idx_students_user_id ON students(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_students_class_admin_id ON students(class_admin_id)",
        "CREATE INDEX IF NOT EXISTS idx_enrollments_student_id ON enrollments(student_id)",
        "CREATE INDEX IF NOT EXISTS idx_enrollments_section_id ON enrollments(section_id)",
        "CREATE INDEX IF NOT EXISTS idx_enrollments_section_status ON enrollments(section_id, status)",
        "CREATE INDEX IF NOT EXISTS idx_grades_student_id ON grades(student_id)",
        "CREATE INDEX IF NOT EXISTS idx_grades_enrollment_id ON grades(enrollment_id)",
        "CREATE INDEX IF NOT EXISTS idx_course_sections_term_id ON course_sections(term_id)",
        "CREATE INDEX IF NOT EXISTS idx_course_sections_course_id ON course_sections(course_id)",
        "CREATE INDEX IF NOT EXISTS idx_course_sections_lecturer_id ON course_sections(lecturer_id)",
        "CREATE INDEX IF NOT EXISTS idx_attendances_section_id ON attendances(section_id)",
        "CREATE INDEX IF NOT EXISTS idx_attendances_section_date ON attendances(section_id, session_date)",
        "CREATE INDEX IF NOT EXISTS idx_attendances_section_student_date ON attendances(section_id, student_id, session_date)",
        "CREATE INDEX IF NOT EXISTS idx_terms_is_current ON terms(is_current)",
    ]

    with engine.begin() as conn:
        if settings.DATABASE_URL.startswith("sqlite"):
            conn.execute(text("PRAGMA journal_mode = WAL"))
            conn.execute(text("PRAGMA synchronous = NORMAL"))
            conn.execute(text("PRAGMA temp_store = MEMORY"))
            conn.execute(text("PRAGMA cache_size = -20000"))

        for sql in index_sql:
            conn.execute(text(sql))


def ensure_sqlite_indexes() -> None:
    """Backward-compatible alias kept for existing imports."""
    ensure_runtime_indexes()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
