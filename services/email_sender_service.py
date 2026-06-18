from sqlalchemy.orm import Session
from models import Campaign, CampaignMessage, CampaignRecipient, CampaignEvent, SuppressionList

from providers.base_email_provider import BaseEmailProvider
from providers.simulation_provider import SimulationEmailProvider
from config import settings
from datetime import datetime, timezone
from providers.sendgrid_provider import SendGridProvider
from providers.resend_provider import ResendProvider
import uuid

def launch_campaign_simulation(db: Session, campaign_id: str):
    campaign = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
    if not campaign:
        return {"status": "error", "message": "Campaign not found"}

    if campaign.status != "approved":
        return {"status": "error", "message": "Campaign must be approved before launching"}

    provider_name = settings.EMAIL_PROVIDER.lower()
    if provider_name == "sendgrid":
        provider = SendGridProvider()
    elif provider_name == "resend":
        provider = ResendProvider()
    else:
        provider = SimulationEmailProvider()

    messages_sent = 0
    recipients = db.query(CampaignRecipient).filter(
        CampaignRecipient.campaign_id == campaign.id,
        CampaignRecipient.current_status == "not_contacted"
    ).all()

    # Rate limiting configuration (daily limit)
    provider_limits = {
        "simulation": 100,
        "sendgrid": 1000,
        "resend": 1000
    }
    daily_limit = provider_limits.get(provider_name, 50)
    
    # Calculate sent emails for this provider in last 24 hours
    from datetime import timedelta
    one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    already_sent = db.query(CampaignMessage).filter(
        CampaignMessage.provider == provider_name,
        CampaignMessage.status == "sent",
        CampaignMessage.sent_at >= one_day_ago
    ).count()

    for rec in recipients:
        # Check suppression / opt-out compliance
        if rec.current_status == "unsubscribed" or not rec.contact_email:
            continue
        
        is_suppressed = db.query(SuppressionList).filter(
            SuppressionList.email == rec.contact_email
        ).first()
        if is_suppressed:
            rec.current_status = "unsubscribed"
            db.commit()
            continue

        # Check rate limit before sending
        if already_sent + messages_sent >= daily_limit:
            # Enforce daily limit by stopping send loop
            break

        initial_msg = db.query(CampaignMessage).filter(
            CampaignMessage.recipient_id == rec.id,
            CampaignMessage.message_type == "initial_outreach",
            CampaignMessage.status == "approved"
        ).first()

        if initial_msg:
            result = provider.send_email(
                to_email=rec.contact_email,
                subject=initial_msg.subject,
                html_body=initial_msg.body,
                text_body=initial_msg.body
            )

            if result.get("success"):
                initial_msg.status = "sent"
                initial_msg.sent_at = datetime.now(timezone.utc)
                initial_msg.provider = result.get("provider", provider_name)
                header_id = result.get("headers", {}).get("X-Message-Id")
                initial_msg.provider_message_id = result.get("provider_message_id", header_id or str(uuid.uuid4()))
                rec.current_status = "contacted"
                
                # Sync back to CRM via crm_sync_service
                from services.crm_sync_service import sync_to_crm
                sync_to_crm(
                    db=db,
                    campaign_db_id=campaign.id,
                    event_type="email_sent",
                    payload={
                        "recipient_id": rec.recipient_id,
                        "investor_name": rec.investor_name,
                        "message_id": initial_msg.message_id,
                        "provider": result.get("provider", provider_name),
                        "subject": initial_msg.subject
                    }
                )
                messages_sent += 1
            else:
                initial_msg.status = "failed"
                initial_msg.provider = result.get("provider", provider_name)
                
                # Sync back to CRM via crm_sync_service
                from services.crm_sync_service import sync_to_crm
                sync_to_crm(
                    db=db,
                    campaign_db_id=campaign.id,
                    event_type="email_failed",
                    payload={
                        "recipient_id": rec.recipient_id,
                        "investor_name": rec.investor_name,
                        "message_id": initial_msg.message_id,
                        "error": result.get("error", "unknown error")
                    }
                )

    campaign.status = "running"
    db.commit()

    if already_sent + messages_sent >= daily_limit and messages_sent == 0:
        return {"status": "error", "message": f"Rate limit reached for provider '{provider_name}'. Daily cap: {daily_limit}."}

    return {"status": "success", "messages_sent": messages_sent}


def send_reply_message(db: Session, msg: CampaignMessage) -> dict:
    """
    Sends a single approved CampaignMessage immediately.
    Used by the approval agent to auto-send Groq-drafted replies.
    """
    if msg.status != "approved":
        return {"status": "error", "message": "Message must be approved before sending"}

    rec = db.query(CampaignRecipient).filter(CampaignRecipient.id == msg.recipient_id).first()
    if not rec or not rec.contact_email:
        return {"status": "error", "message": "Recipient not found or missing email"}

    is_suppressed = db.query(SuppressionList).filter(
        SuppressionList.email == rec.contact_email
    ).first()
    if is_suppressed:
        return {"status": "error", "message": "Recipient is suppressed/unsubscribed"}

    provider_name = settings.EMAIL_PROVIDER.lower()
    if provider_name == "sendgrid":
        provider = SendGridProvider()
    elif provider_name == "resend":
        provider = ResendProvider()
    else:
        provider = SimulationEmailProvider()

    result = provider.send_email(
        to_email=rec.contact_email,
        subject=msg.subject,
        html_body=msg.body,
        text_body=msg.body
    )

    if result.get("success"):
        msg.status = "sent"
        msg.sent_at = datetime.now(timezone.utc)
        msg.provider = result.get("provider", provider_name)
        msg.provider_message_id = result.get("provider_message_id", str(uuid.uuid4()))
        db.commit()
        return {"status": "success", "to_email": rec.contact_email, "provider": provider_name}
    else:
        msg.status = "failed"
        db.commit()
        return {"status": "error", "message": result.get("error", "Send failed")}
