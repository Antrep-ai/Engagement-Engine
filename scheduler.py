import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

_scheduler = BackgroundScheduler()


def _run_imap_poll():
    from services import imap_poll_service
    try:
        result = imap_poll_service.poll_inbox()
        if result.get("replies_processed", 0) > 0:
            logger.info(f"IMAP poll: {result['replies_processed']} new replies processed")
        if result.get("errors"):
            logger.warning(f"IMAP poll errors: {result['errors']}")
    except Exception as e:
        logger.error(f"IMAP poll crashed: {e}")


def _run_followup_checks():
    from database import SessionLocal
    from models import Campaign
    from services import reminder_service
    db = SessionLocal()
    try:
        active = db.query(Campaign).filter(Campaign.status == "launched").all()
        for campaign in active:
            try:
                result = reminder_service.run_followup_check(db, campaign.id)
                total = result.get("tasks_created", 0) + result.get("drafts_created", 0)
                if total > 0:
                    logger.info(f"Follow-up check [{campaign.campaign_id}]: {result}")
            except Exception as e:
                logger.error(f"Follow-up check failed for {campaign.campaign_id}: {e}")
    finally:
        db.close()


def start():
    # Poll inbox every 10 minutes for new investor replies
    _scheduler.add_job(
        _run_imap_poll,
        IntervalTrigger(minutes=10),
        id="imap_poll",
        replace_existing=True
    )
    # Check follow-up reminders every 6 hours for all active campaigns
    _scheduler.add_job(
        _run_followup_checks,
        IntervalTrigger(hours=6),
        id="followup_checks",
        replace_existing=True
    )
    _scheduler.start()
    logger.info("Scheduler started — IMAP poll: every 10 min | Follow-up check: every 6 hours")


def stop():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
