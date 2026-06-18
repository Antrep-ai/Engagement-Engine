from sqlalchemy.orm import Session
from models import CampaignMessage, CampaignRecipient, CampaignEvent

def process_webhook_event(db: Session, event_type: str, provider_message_id: str, raw_data: dict):
    msg = db.query(CampaignMessage).filter(CampaignMessage.provider_message_id == provider_message_id).first()
    if not msg:
        return {"status": "error", "message": "Message not found"}
    
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)

    if event_type == "delivered":
        msg.status = "delivered"
    elif event_type == "opened":
        msg.opened_at = now
    elif event_type == "clicked":
        msg.clicked_at = now
    elif event_type == "replied":
        msg.replied_at = now
        if msg.recipient:
            msg.recipient.current_status = "replied"
    elif event_type == "bounced":
        msg.bounced_at = now
        if msg.recipient:
            msg.recipient.current_status = "bounced"
    elif event_type == "unsubscribed":
        if msg.recipient:
            msg.recipient.current_status = "unsubscribed"

    event = CampaignEvent(
        campaign_id=msg.campaign_id,
        recipient_id=msg.recipient_id,
        message_id=msg.id,
        event_type=f"email_{event_type}",
        event_source="webhook",
        event_payload_json=raw_data
    )
    db.add(event)
    db.commit()
    
    return {"status": "success"}
