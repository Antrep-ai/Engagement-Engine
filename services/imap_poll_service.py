import imaplib
import email
import re
from email.header import decode_header
from sqlalchemy.orm import Session
from database import SessionLocal
from models import CampaignRecipient
from services import reply_classifier_service, ai_reply_service
from services.reply_classifier_service import OBJECTION_RESPONSES
from config import settings


def _extract_email_address(raw: str) -> str:
    match = re.search(r"[\w\.\-+]+@[\w\.\-]+", raw or "")
    return match.group(0).lower() if match else ""


def _get_body(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))
            if ctype == "text/plain" and "attachment" not in disposition:
                charset = part.get_content_charset() or "utf-8"
                return part.get_payload(decode=True).decode(charset, errors="replace")
    else:
        charset = msg.get_content_charset() or "utf-8"
        payload = msg.get_payload(decode=True)
        if payload:
            return payload.decode(charset, errors="replace")
    return ""


def poll_inbox() -> dict:
    """
    Connects to Hostinger IMAP, fetches UNSEEN emails, matches senders to
    campaign recipients, classifies the reply, and generates an AI draft response.
    Marks each processed email as Seen to avoid re-processing.
    """
    if not settings.IMAP_USER or not settings.IMAP_PASSWORD:
        return {"status": "skipped", "reason": "IMAP credentials not configured in .env"}

    if settings.IMAP_PASSWORD == "paste_your_hostinger_email_password_here":
        return {"status": "skipped", "reason": "IMAP password placeholder not replaced in .env"}

    db: Session = SessionLocal()
    processed = 0
    skipped = 0
    errors = []

    try:
        mail = imaplib.IMAP4_SSL(settings.IMAP_HOST, settings.IMAP_PORT)
        mail.login(settings.IMAP_USER, settings.IMAP_PASSWORD)
        mail.select("INBOX")

        _, search_data = mail.search(None, "UNSEEN")
        email_ids = search_data[0].split()

        for eid in email_ids:
            try:
                _, msg_data = mail.fetch(eid, "(RFC822)")
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)

                sender_raw = msg.get("From", "")
                sender_email = _extract_email_address(sender_raw)
                reply_text = _get_body(msg).strip()

                if not sender_email or not reply_text:
                    skipped += 1
                    continue

                # Find the most recent campaign recipient matching this sender
                rec = db.query(CampaignRecipient).filter(
                    CampaignRecipient.contact_email == sender_email
                ).order_by(CampaignRecipient.id.desc()).first()

                if not rec:
                    skipped += 1
                    continue

                # Mark as Seen so we don't process it again next poll
                mail.store(eid, "+FLAGS", "\\Seen")

                # Classify reply: sets sentiment, objection_type, updates recipient status
                status, objection_type = reply_classifier_service.classify_reply(
                    db, rec.id, rec.campaign_id, reply_text
                )

                # Agentic layer: escalation routing + auto-send or human review
                try:
                    sentiment = rec.response_sentiment or "neutral"
                    suggested = OBJECTION_RESPONSES.get(objection_type) if objection_type else None
                    ai_reply_service.generate_draft_reply(
                        db, rec.id, rec.campaign_id,
                        reply_text, objection_type, sentiment, suggested
                    )
                except Exception as ai_err:
                    errors.append(f"Agent failed for {sender_email}: {ai_err}")

                processed += 1

            except Exception as e:
                errors.append(f"Error processing email id {eid}: {e}")

        mail.logout()

    except imaplib.IMAP4.error as e:
        return {"status": "error", "reason": f"IMAP login/connection failed: {e}"}
    except Exception as e:
        return {"status": "error", "reason": str(e)}
    finally:
        db.close()

    return {
        "status": "success",
        "replies_processed": processed,
        "skipped": skipped,
        "errors": errors
    }
