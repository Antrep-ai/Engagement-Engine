from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base, SessionLocal
from routes import campaigns, messages, webhooks, analytics, objections, settings as settings_router
from config import settings
from models import SystemSetting
import scheduler as job_scheduler


Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed default settings on first run
    db = SessionLocal()
    try:
        if not db.query(SystemSetting).filter(SystemSetting.key == "auto_send").first():
            db.add(SystemSetting(
                key="auto_send",
                value="false",
                description="Toggle auto-send for campaign and follow-up outreach messages. Default is false (manual review required)."
            ))
            db.commit()
    finally:
        db.close()

    # Start background jobs: IMAP poll every 10 min, follow-up checks every 6 hours
    job_scheduler.start()

    yield  # server is running

    job_scheduler.stop()


app = FastAPI(title=settings.PROJECT_NAME, version=settings.VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(objections.router)
app.include_router(campaigns.router)
app.include_router(messages.router)
app.include_router(webhooks.router)
app.include_router(analytics.router)
app.include_router(settings_router.router)


@app.get("/")
def health_check():
    return {"status": "ok", "service": settings.PROJECT_NAME}
