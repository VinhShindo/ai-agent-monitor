import logging
import time
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base, ensure_runtime_indexes
from app.routers import auth, students, lecturers, advisors, staff, admin, notifications, tasks, degree_audit, registration_planning, agent_monitoring, social_chat, quiz, analytics, messages, zalo_agent, zalo_management, academic_prediction, openmaic
from app.routers import ai_chat
from app.routers import voice_chat

# New AI Agent System API routers
from app.api import goals, plans, actions, audit, memory, evidence, rules

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create database tables (import all models first)
import app.models  # noqa: F401 — ensures all models are registered with Base
Base.metadata.create_all(bind=engine)

# ── Background Workers Lifecycle with Phase 4 Agentic System ──
from app.services.task_runner import task_runner
from app.services.goal_tracker_worker import goal_tracker_worker
from app.services.opportunity_detector import opportunity_detector
from app.services.plan_executor_worker import plan_executor_worker
from app.services.memory_extractor import memory_extractor
from app.services.feedback_collector import feedback_collector
from app.services.action_executor_worker import action_executor_worker

# Zalo Agent Workers
from app.services.zalo_workers import zalo_reminder_worker, zalo_event_extractor_worker

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown events"""
    # Ensure DB performance helpers are present before workers start querying.
    ensure_runtime_indexes()

    # Startup: Start all background workers
    workers = [
        ("TaskRunner", task_runner),
        ("GoalTrackerWorker", goal_tracker_worker),
        ("OpportunityDetector", opportunity_detector),
        ("PlanExecutorWorker", plan_executor_worker),
        ("MemoryExtractor", memory_extractor),
        ("FeedbackCollector", feedback_collector),
        ("ActionExecutorWorker", action_executor_worker),
        ("ZaloReminderWorker", zalo_reminder_worker),
        ("ZaloEventExtractorWorker", zalo_event_extractor_worker),
    ]
    
    started_workers = []
    
    # Khởi chạy theo dõi API dashboard background
    import asyncio
    from app.routers.admin import collect_monitoring_history_task
    task_monitor_ui = asyncio.create_task(collect_monitoring_history_task())
    logger.info("✅ Dịch vụ Monitor UI bắt đầu ghi nhận background data")

    for name, worker in workers:
        try:
            await worker.start()
            started_workers.append((name, worker))
            logger.info(f"✅ {name} started successfully")
        except Exception as e:
            logger.error(f"❌ Failed to start {name}: {e}")
    
    logger.info(f"🚀 Started {len(started_workers)}/{len(workers)} workers")
    
    yield  # Application runs here
    
    # Shutdown: Stop all workers
    for name, worker in started_workers:
        try:
            await worker.stop()
            logger.info(f"✅ {name} stopped successfully")
        except Exception as e:
            logger.error(f"❌ Failed to stop {name}: {e}")

app = FastAPI(
    title="Student Advisor API",
    description="API hệ thống cố vấn học tập sinh viên với AI Agent",
    version="2.0.0",
    lifespan=lifespan
)

# Ensure uploads directory exists and serve static files
UPLOADS_DIR = Path("uploads")
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_slow_requests(request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    if elapsed_ms >= 1000:
        logger.warning(
            "Slow request: %s %s -> %s in %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
    return response

# Include routers
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(lecturers.router)
app.include_router(advisors.router)
# Add alias for frontend compatibility (singular form)
app.include_router(advisors.router, prefix="/advisor", include_in_schema=False)
app.include_router(staff.router)
app.include_router(admin.router)
app.include_router(notifications.router)
app.include_router(tasks.router)
app.include_router(degree_audit.router)
app.include_router(registration_planning.router)

# AI Agent System API routers
app.include_router(goals.router, prefix="/api/v2")
app.include_router(plans.router, prefix="/api/v2")
app.include_router(actions.router, prefix="/api/v2")
app.include_router(audit.router, prefix="/api/v2")
app.include_router(memory.router, prefix="/api/v2")
app.include_router(evidence.router, prefix="/api/v2")
app.include_router(rules.router, prefix="/api/v2")

# Agent Monitoring & Metrics
app.include_router(agent_monitoring.router)

# Social Chat System
app.include_router(social_chat.router)
app.include_router(messages.router)

# Quiz System
app.include_router(quiz.router)

# Analytics / Statistics
app.include_router(analytics.router)
app.include_router(openmaic.router)

# General AI Chatbot (all roles)
app.include_router(ai_chat.router)

# Academic prediction (GPA/risk/career)
app.include_router(academic_prediction.router)

# Voice Chat (TTS/STT proxy)
app.include_router(voice_chat.router)

# Zalo AI Agent
app.include_router(zalo_agent.router)

# Zalo Management
app.include_router(zalo_management.router)

# Serve chatchat assets (sprite images, background)
CHATCHAT_DIR = Path("chatchat")
if CHATCHAT_DIR.exists():
    app.mount("/chatchat", StaticFiles(directory=str(CHATCHAT_DIR)), name="chatchat")

@app.get("/")
async def root():
    return {
        "message": "Student Advisor API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Basic health check"""
    return {"status": "healthy"}

@app.get("/health/rag")
async def rag_health_check():
    """RAG service health check"""
    try:
        from app.services.rag_service import rag_service
        health = rag_service.health_check()
        return health
    except Exception as e:
        logger.error(f"RAG health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed system health check"""
    from app.services.rag_service import rag_service
    from app.config import settings
    
    health = {
        "status": "healthy",
        "components": {}
    }
    
    # Check database
    try:
        from app.database import SessionLocal
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        health["components"]["database"] = "ok"
    except Exception as e:
        health["components"]["database"] = f"error: {str(e)[:50]}"
        health["status"] = "degraded"
    
    # Check RAG
    try:
        rag_health = rag_service.health_check()
        health["components"]["rag"] = rag_health.get("status", "unknown")
        health["components"]["rag_chunks"] = rag_health.get("total_chunks", 0)
        if rag_health.get("status") != "healthy":
            health["status"] = "degraded"
    except Exception as e:
        health["components"]["rag"] = f"error: {str(e)[:50]}"
        health["status"] = "degraded"
    
    # Check API key configuration
    health["components"]["openrouter_configured"] = bool(settings.OPENROUTER_API_KEY)
    
    return health

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=11620, reload=True)
