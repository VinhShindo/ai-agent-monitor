from pydantic_settings import BaseSettings
from functools import lru_cache
import secrets

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/student_advisor"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    
    # Security
    # CRITICAL: Change this in production! Generate with: python -c "import secrets; print(secrets.token_urlsafe(64))"
    SECRET_KEY: str = secrets.token_urlsafe(64)  # Auto-generate strong key
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # AI Services
    GEMINI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_API_KEYS: str = ""  # Multiple keys comma-separated for rotation
    
    # App Configuration
    APP_NAME: str = "Student Advisor System"
    APP_REFERER: str = "http://localhost:3000"
    DEBUG: bool = False

    # OpenMAIC Integration
    OPENMAIC_URL: str = "http://localhost:11177"
    OPENMAIC_HEALTH_PATH: str = "/"
    OPENMAIC_REQUEST_TIMEOUT_SECONDS: float = 5.0
    
    # Email
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    MAIL_FROM: str = "no-reply@educonnect.edu.vn"
    EMAIL_FILTER_TEST_RECIPIENTS: bool = False
    
    # RAG Configuration
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 200
    RAG_TOP_K: int = 5
    RAG_MIN_SIMILARITY: float = 0.35
    
    class Config:
        import os
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "backend", ".env")

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()
