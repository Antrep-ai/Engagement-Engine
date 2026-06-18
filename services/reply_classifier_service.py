from sqlalchemy.orm import Session
from models import CampaignRecipient, Objection, SuppressionList, CampaignMessage
from services.crm_sync_service import sync_to_crm
import re
from datetime import datetime, timezone

OBJECTION_RESPONSES = {
    "ticket_size": "We appreciate your feedback regarding the ticket size. While this round is structured for a larger size, we do have a co-investment sleeve that accommodates smaller tickets. Alternatively, we would love to keep you warm for the next round.",
    "timing": "Thank you for letting us know about your current capacity. We would be happy to share updates periodically and reconnect in a few months when the timing aligns better.",
    "valuation": "We understand that valuation is a key consideration. The pricing is supported by our current growth trajectory and market comps. We would be glad to walk you through our financial model and assumptions.",
    "sector_fit": "Thank you for clarifying your sector focus. We believe our product's application in your focus areas could make this a strategic fit, but we respect your investment thesis.",
    "competing_investment": "We appreciate the transparency. Since you have a portfolio company in this space, we understand the conflict. We hope to collaborate on other opportunities in the future."
}

def classify_reply(db: Session, recipient_db_id: int, campaign_db_id: int, reply_text: str):
    text = reply_text.lower()
    status = "needs_review"
    objection_type = None
    sentiment = "neutral"

    # 1. Determine status and objection type
    if any(word in text for word in ["interested", "please share", "call", "meeting", "discuss", "good time"]):
        status = "positive_reply"
        sentiment = "positive"
    elif any(word in text for word in ["not interested", "not relevant", "pass", "no thank"]):
        status = "negative_reply"
        sentiment = "negative"
    elif any(word in text for word in ["too small", "ticket size", "min ticket", "minimum check"]):
        status = "negative_reply"
        objection_type = "ticket_size"
        sentiment = "negative"
    elif "valuation" in text or "too expensive" in text or "pricing" in text:
        status = "negative_reply"
        objection_type = "valuation"
        sentiment = "negative"
    elif any(word in text for word in ["later", "next month", "timing", "too early", "busy right now"]):
        status = "negative_reply"
        objection_type = "timing"
        sentiment = "negative"
    elif any(word in text for word in ["remove", "unsubscribe", "stop", "opt out"]):
        status = "unsubscribed"
        sentiment = "negative"
    elif "out of office" in text or "ooo" in text:
        status = "out_of_office"
        sentiment = "neutral"

    # 2. Update recipient status and sentiment
    rec = db.query(CampaignRecipient).filter(CampaignRecipient.id == recipient_db_id).first()
    if rec:
        rec.current_status = status
        rec.response_sentiment = sentiment
        
        # Also update the latest sent message to record replied event and sentiment
        latest_msg = db.query(CampaignMessage).filter(
            CampaignMessage.recipient_id == rec.id,
            CampaignMessage.status == "sent"
        ).order_by(CampaignMessage.sent_at.desc()).first()
        
        if latest_msg:
            latest_msg.replied_at = datetime.now(timezone.utc)
            latest_msg.response_sentiment = sentiment

        # 3. Compliance: Auto-unsubscribe & SuppressionList
        if status == "unsubscribed" and rec.contact_email:
            existing_suppression = db.query(SuppressionList).filter(
                SuppressionList.email == rec.contact_email
            ).first()
            if not existing_suppression:
                suppression = SuppressionList(
                    email=rec.contact_email,
                    reason="unsubscribe",
                    source=f"reply_classifier_campaign_{campaign_db_id}"
                )
                db.add(suppression)

        # 4. Store objection if classified
        if objection_type:
            suggested = OBJECTION_RESPONSES.get(objection_type, "Thank you for your response. We will keep you updated.")
            
            # Resolve investor, user, and deal details from recipient and campaign relationships
            investor_id = rec.investor_id
            user_id = rec.owner or (rec.campaign.primary_owner_name if rec.campaign else None)
            deal_id = rec.campaign.deal_id if rec.campaign else None
            
            obj = Objection(
                campaign_id=campaign_db_id,
                recipient_id=recipient_db_id,
                objection_text=reply_text,
                objection_type=objection_type,
                suggested_response=suggested,
                status="pending",
                investor_id=investor_id,
                user_id=user_id,
                deal_id=deal_id
            )
            db.add(obj)
            db.commit()
            
            # Sync objection to CRM
            sync_to_crm(
                db=db,
                campaign_db_id=campaign_db_id,
                event_type="objection_logged",
                payload={
                    "recipient_id": rec.recipient_id,
                    "investor_name": rec.investor_name,
                    "objection_type": objection_type,
                    "objection_text": reply_text,
                    "suggested_response": suggested,
                    "deal_id": deal_id
                }
            )
        else:
            db.commit()
            
        # Sync general reply to CRM
        sync_to_crm(
            db=db,
            campaign_db_id=campaign_db_id,
            event_type="reply_received",
            payload={
                "recipient_id": rec.recipient_id,
                "investor_name": rec.investor_name,
                "status": status,
                "sentiment": sentiment,
                "reply_preview": reply_text[:100]
            }
        )

    return status, objection_type

