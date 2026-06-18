from sqlalchemy.orm import Session
from models import Campaign, CampaignMessage, AuditLog
from datetime import datetime, timezone

def approve_campaign(db: Session, campaign_id: str, actor: str):
    campaign = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
    if not campaign:
        return {"status": "error", "message": "Campaign not found"}
    
    # Ensure all messages are approved
    unapproved = db.query(CampaignMessage).filter(
        CampaignMessage.campaign_id == campaign.id,
        CampaignMessage.status != "approved"
    ).count()

    if unapproved > 0:
        return {"status": "error", "message": f"Cannot approve campaign. {unapproved} messages pending approval."}
    
    campaign.status = "approved"
    
    db_audit = AuditLog(actor=actor, action="campaign_approved", resource_type="campaign", resource_id=campaign_id)
    db.add(db_audit)
    db.commit()
    return {"status": "success"}

def approve_message(db: Session, message_id: str, actor: str):
    msg = db.query(CampaignMessage).filter(CampaignMessage.message_id == message_id).first()
    if not msg:
        return {"status": "error", "message": "Message not found"}
    
    msg.status = "approved"
    msg.approved_by = actor
    msg.approved_at = datetime.now(timezone.utc)
    
    db_audit = AuditLog(actor=actor, action="message_approved", resource_type="message", resource_id=message_id)
    db.add(db_audit)
    db.commit()
    return {"status": "success"}

def reject_message(db: Session, message_id: str, actor: str):
    msg = db.query(CampaignMessage).filter(CampaignMessage.message_id == message_id).first()
    if not msg:
        return {"status": "error", "message": "Message not found"}
    
    msg.status = "rejected"
    
    db_audit = AuditLog(actor=actor, action="message_rejected", resource_type="message", resource_id=message_id)
    db.add(db_audit)
    db.commit()
    return {"status": "success"}
