import re
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from database import get_db
from schemas.webhook_schema import WebhookPayload
from services import webhook_service, reply_classifier_service, ai_reply_service
from services.reply_classifier_service import OBJECTION_RESPONSES
from models import ProviderWebhookEvent, CampaignMessage, CampaignEvent, CampaignRecipient
from config import settings
from datetime import datetime, timezone

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


RESEND_EVENT_MAP = {
    "email.delivered": "delivered",
    "email.opened": "opened",
    "email.clicked": "clicked",
    "email.bounced": "bounced",
    "email.complained": "unsubscribed",
}

# Resend Inbound sends this when an email arrives at a verified inbound address
RESEND_INBOUND_TYPES = {"email.received", "inbound.email.received"}


def _extract_email_address(raw: str) -> str:
    """Extracts 'name@domain.com' from 'Name <name@domain.com>' or plain address."""
    match = re.search(r"[\w\.\-+]+@[\w\.\-]+", raw or "")
    return match.group(0) if match else (raw or "")


def _handle_inbound_reply(db: Session, data: dict):
    sender_email = _extract_email_address(data.get("from", ""))
    reply_text = data.get("text") or data.get("html") or ""

    if not sender_email or not reply_text:
        return {"status": "ignored", "reason": "missing sender or body in inbound payload"}

    rec = db.query(CampaignRecipient).filter(
        CampaignRecipient.contact_email == sender_email
    ).order_by(CampaignRecipient.id.desc()).first()

    if not rec:
        return {"status": "ignored", "reason": f"no recipient found for {sender_email}"}

    status, objection_type = reply_classifier_service.classify_reply(
        db, rec.id, rec.campaign_id, reply_text
    )

    agent_result = {}
    try:
        sentiment = rec.response_sentiment or "neutral"
        suggested = OBJECTION_RESPONSES.get(objection_type) if objection_type else None
        agent_result = ai_reply_service.generate_draft_reply(
            db, rec.id, rec.campaign_id, reply_text, objection_type, sentiment, suggested
        )
    except Exception as error:
        agent_result = {"action": "error", "reason": str(error)}

    return {
        "status": "success",
        "recipient_id": rec.recipient_id,
        "classified_status": status,
        "objection_type": objection_type,
        "agent_action": agent_result.get("action"),
        "draft_message_id": agent_result.get("draft_message_id"),
        "task": agent_result.get("task"),
    }


@router.post("/email/resend")
async def resend_webhook(payload: dict, db: Session = Depends(get_db)):
    """
    Receives Resend webhook events:
    - Tracking: email.delivered, email.opened, email.clicked, email.bounced, email.complained
    - Inbound:  email.received (a reply landed in the inbound mailbox)

    Configure in Resend Dashboard -> Webhooks -> Add Endpoint:
    https://<your-public-domain>/webhooks/email/resend
    """

    raw_event = ProviderWebhookEvent(provider="resend", raw_payload_json=payload)
    db.add(raw_event)
    db.commit()

    resend_type = payload.get("type", "")
    data = payload.get("data", {})

    # Inbound reply
    if resend_type in RESEND_INBOUND_TYPES:
        result = _handle_inbound_reply(db, data)
        raw_event.processed = "success" if result["status"] == "success" else "skipped"
        db.commit()
        return result

    # Outbound tracking event
    email_id = data.get("email_id")
    if not email_id:
        raw_event.processed = "failed"
        db.commit()
        return {"status": "ignored", "reason": "no email_id in payload"}

    event_type = RESEND_EVENT_MAP.get(resend_type)
    if not event_type:
        raw_event.processed = "skipped"
        db.commit()
        return {"status": "ignored", "reason": f"unhandled event type: {resend_type}"}

    result = webhook_service.process_webhook_event(
        db=db,
        event_type=event_type,
        provider_message_id=email_id,
        raw_data=payload
    )

    if result["status"] == "error":
        raw_event.processed = "failed"
        db.commit()
        return {"status": "ignored", "reason": result["message"]}

    raw_event.processed = "success"
    db.commit()
    return result


@router.post("/email/{provider}")
def receive_webhook(provider: str, payload: WebhookPayload, db: Session = Depends(get_db)):
    # Store raw event
    raw_event = ProviderWebhookEvent(
        provider=provider,
        raw_payload_json=payload.model_dump()
    )
    db.add(raw_event)
    db.commit()

    # Process based on provider (for MVP simulation is handled directly)
    result = webhook_service.process_webhook_event(
        db=db,
        event_type=payload.event_type,
        provider_message_id=payload.provider_message_id,
        raw_data=payload.model_dump()
    )

    if result["status"] == "error":
        raw_event.processed = "failed"
        db.commit()
        raise HTTPException(status_code=400, detail=result["message"])

    raw_event.processed = "success"
    db.commit()
    return result


@router.post("/whatsapp/twilio")
async def twilio_whatsapp_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Twilio sends form-encoded POST data for WhatsApp delivery status updates.
    Fields: MessageSid, MessageStatus, To, From, ErrorCode (optional)
    """
    form = await request.form()
    payload = dict(form)

    raw_event = ProviderWebhookEvent(
        provider="whatsapp_twilio",
        raw_payload_json=payload,
    )
    db.add(raw_event)
    db.commit()

    message_sid = payload.get("MessageSid")
    message_status = payload.get("MessageStatus")  # queued, sent, delivered, read, failed, undelivered

    if not message_sid:
        raw_event.processed = "failed"
        db.commit()
        return {"status": "ignored", "reason": "no MessageSid"}

    # Find the matching CampaignMessage by provider_message_id
    msg = db.query(CampaignMessage).filter(
        CampaignMessage.provider_message_id == message_sid
    ).first()

    if not msg:
        raw_event.processed = "skipped"
        db.commit()
        return {"status": "ignored", "reason": "message not found"}

    # Map Twilio statuses to internal statuses
    if message_status == "delivered":
        msg.status = "delivered"
        event_type = "whatsapp_delivered"
    elif message_status == "read":
        msg.status = "read"
        msg.opened_at = msg.opened_at or datetime.now(timezone.utc)
        event_type = "whatsapp_read"
    elif message_status in ("failed", "undelivered"):
        msg.status = "failed"
        event_type = "whatsapp_failed"
    else:
        event_type = f"whatsapp_{message_status}"

    event = CampaignEvent(
        campaign_id=msg.campaign_id,
        recipient_id=msg.recipient_id,
        message_id=msg.id,
        event_type=event_type,
        event_source="whatsapp_twilio",
        event_payload_json=payload,
    )
    db.add(event)
    raw_event.processed = "success"
    db.commit()

    # Twilio expects an empty 200 response
    return {}


@router.post("/whatsapp/interakt")
async def interakt_whatsapp_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Interakt sends JSON POST data for WhatsApp delivery status updates.
    Fields: type, data: { message: { id }, customer: { phoneNumber } }
    """
    payload = await request.json()

    raw_event = ProviderWebhookEvent(
        provider="whatsapp_interakt",
        raw_payload_json=payload,
    )
    db.add(raw_event)
    db.commit()

    event_type_str = payload.get("type") or ""
    data = payload.get("data", {})
    message = data.get("message", {})
    message_id = message.get("id")

    if not message_id:
        raw_event.processed = "failed"
        db.commit()
        return {"status": "ignored", "reason": "no message id"}

    # Find the matching CampaignMessage by provider_message_id
    msg = db.query(CampaignMessage).filter(
        CampaignMessage.provider_message_id == message_id
    ).first()

    if not msg:
        raw_event.processed = "skipped"
        db.commit()
        return {"status": "ignored", "reason": "message not found"}

    # Map Interakt event types to internal statuses
    if "delivered" in event_type_str:
        msg.status = "delivered"
        event_type = "whatsapp_delivered"
    elif "read" in event_type_str:
        msg.status = "read"
        msg.opened_at = msg.opened_at or datetime.now(timezone.utc)
        event_type = "whatsapp_read"
    elif "failed" in event_type_str:
        msg.status = "failed"
        event_type = "whatsapp_failed"
    else:
        event_type = f"whatsapp_{event_type_str}"

    event = CampaignEvent(
        campaign_id=msg.campaign_id,
        recipient_id=msg.recipient_id,
        message_id=msg.id,
        event_type=event_type,
        event_source="whatsapp_interakt",
        event_payload_json=payload,
    )
    db.add(event)
    raw_event.processed = "success"
    db.commit()

    return {"status": "success"}
