from sqlalchemy.orm import Session
from models import Campaign, CampaignMessage, CampaignRecipient, CampaignEvent
from datetime import datetime, timezone
import uuid
from config import settings


def launch_whatsapp_campaign(db: Session, campaign_id: str):
    campaign = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
    if not campaign:
        return {"status": "error", "message": "Campaign not found"}

    if campaign.status not in ("approved", "running"):
        return {"status": "error", "message": "Campaign must be approved before launching"}

    provider_name = getattr(settings, "WHATSAPP_PROVIDER", "simulation")

    try:
        if provider_name == "whatsapp_twilio":
            from providers.whatsapp_twilio_provider import WhatsAppTwilioProvider
            provider = WhatsAppTwilioProvider()
        elif provider_name == "whatsapp_interakt":
            from providers.whatsapp_interakt_provider import WhatsAppInteraktProvider
            provider = WhatsAppInteraktProvider()
        elif provider_name == "simulation":
            from providers.whatsapp_simulation_provider import WhatsAppSimulationProvider
            provider = WhatsAppSimulationProvider()
        else:
            return {"status": "error", "message": f"Unsupported WhatsApp provider: {provider_name}"}
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    except ImportError as e:
        return {"status": "error", "message": f"Required packages not installed for provider {provider_name}: {str(e)}"}

    messages_sent = 0
    messages_failed = 0

    recipients = db.query(CampaignRecipient).filter(
        CampaignRecipient.campaign_id == campaign.id,
    ).all()

    for rec in recipients:
        if not rec.contact_phone:
            continue

        # Find approved, unsent whatsapp messages for this recipient
        pending_messages = db.query(CampaignMessage).filter(
            CampaignMessage.recipient_id == rec.id,
            CampaignMessage.channel == "whatsapp",
            CampaignMessage.status == "approved",
        ).all()

        for msg in pending_messages:
            result = provider.send_message(
                to_phone=rec.contact_phone,
                body=msg.body,
                metadata={
                    "campaign_id": campaign_id,
                    "message_id": msg.message_id,
                    # Provide template placeholders if available in tracking_json/metadata
                    "template_name": (msg.tracking_json or {}).get("template_name") if msg.tracking_json else None,
                    "template_values": (msg.tracking_json or {}).get("template_values") if msg.tracking_json else None,
                }
            )

            actual_provider = result.get("provider") or provider.get_provider_name()

            if result.get("success"):
                msg.status = "sent"
                msg.sent_at = datetime.now(timezone.utc)
                msg.provider = actual_provider
                msg.provider_message_id = result.get("provider_message_id") or str(uuid.uuid4())
                rec.current_status = "contacted"
                event = CampaignEvent(
                    campaign_id=campaign.id,
                    recipient_id=rec.id,
                    message_id=msg.id,
                    event_type="whatsapp_sent",
                    event_source=actual_provider,
                    event_payload_json={
                        "to_phone": result.get("to_phone"),
                        "status": result.get("status"),
                        "provider_message_id": result.get("provider_message_id")
                    }
                )
                db.add(event)
                messages_sent += 1
            else:
                msg.status = "failed"
                msg.provider = actual_provider
                event = CampaignEvent(
                    campaign_id=campaign.id,
                    recipient_id=rec.id,
                    message_id=msg.id,
                    event_type="whatsapp_failed",
                    event_source=actual_provider,
                    event_payload_json={
                        "error": result.get("error", "unknown error"),
                        "to_phone": result.get("to_phone")
                    }
                )
                db.add(event)
                messages_failed += 1

    if campaign.status == "approved":
        campaign.status = "running"

    db.commit()

    return {
        "status": "success",
        "messages_sent": messages_sent,
        "messages_failed": messages_failed,
    }
