from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timezone, timedelta
from backend.config import settings
from backend.database import db

scheduler = BackgroundScheduler()

def cleanup_old():
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=settings.RETENTION_HOURS)
        db.incidents.delete_many({"created_at":{"$lt":cutoff}})
    except Exception:
        pass

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(cleanup_old, "interval", hours=1, id="cleanup", replace_existing=True)
        scheduler.start()
