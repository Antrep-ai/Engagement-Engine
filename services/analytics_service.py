from sqlalchemy.orm import Session
from models import Campaign, CampaignRecipient, CampaignMessage, Objection
from sqlalchemy import func

def get_campaign_metrics(db: Session, campaign_id: str):
    campaign = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
    if not campaign:
        return {"error": "Campaign not found"}

    total_recipients = db.query(CampaignRecipient).filter(CampaignRecipient.campaign_id == campaign.id).count()
    
    status_counts = db.query(CampaignRecipient.current_status, func.count(CampaignRecipient.id))\
        .filter(CampaignRecipient.campaign_id == campaign.id)\
        .group_by(CampaignRecipient.current_status).all()
    
    recipient_status_breakdown = {status: count for status, count in status_counts}

    emails_sent = db.query(CampaignMessage).filter(CampaignMessage.campaign_id == campaign.id, CampaignMessage.status == "sent").count()
    opened_count = db.query(CampaignMessage).filter(CampaignMessage.campaign_id == campaign.id, CampaignMessage.opened_at != None).count()
    clicked_count = db.query(CampaignMessage).filter(CampaignMessage.campaign_id == campaign.id, CampaignMessage.clicked_at != None).count()
    replied_count = db.query(CampaignMessage).filter(CampaignMessage.campaign_id == campaign.id, CampaignMessage.replied_at != None).count()
    bounced_count = db.query(CampaignMessage).filter(CampaignMessage.campaign_id == campaign.id, CampaignMessage.bounced_at != None).count()

    positive_reply_count = recipient_status_breakdown.get("positive_reply", 0)

    top_objections_query = db.query(Objection.objection_type, func.count(Objection.id))\
        .filter(Objection.campaign_id == campaign.id)\
        .group_by(Objection.objection_type)\
        .order_by(func.count(Objection.id).desc()).all()
    
    top_objections = {obj_type: count for obj_type, count in top_objections_query if obj_type}

    # Calculate follow_ups_due_today dynamically
    from datetime import datetime, timezone, timedelta
    from models import CampaignSequenceStep, DealTask
    
    follow_ups_due = 0
    now = datetime.now(timezone.utc)
    
    recipients = db.query(CampaignRecipient).filter(
        CampaignRecipient.campaign_id == campaign.id,
        CampaignRecipient.current_status == "contacted"
    ).all()
    
    steps = db.query(CampaignSequenceStep).filter(
        CampaignSequenceStep.campaign_id == campaign.id
    ).order_by(CampaignSequenceStep.step_number).all()

    for rec in recipients:
        latest_msg = db.query(CampaignMessage).filter(
            CampaignMessage.recipient_id == rec.id,
            CampaignMessage.status == "sent"
        ).order_by(CampaignMessage.sent_at.desc()).first()

        if not latest_msg or not latest_msg.sent_at:
            continue
            
        sent_at_aware = latest_msg.sent_at.replace(tzinfo=timezone.utc) if latest_msg.sent_at.tzinfo is None else latest_msg.sent_at
        
        for step in steps:
            if step.day_offset > 0 and (now - sent_at_aware) > timedelta(days=step.day_offset):
                step_type = step.template_type or f"follow_up_{step.step_number}"
                
                # Check if already executed
                if step.channel == "linkedin" or step.action_type == "task":
                    executed = db.query(DealTask).filter(
                        DealTask.campaign_id == campaign.id,
                        DealTask.recipient_id == rec.id,
                        DealTask.title.like(f"%step {step.step_number}%") | DealTask.description.like(f"%step {step.step_number}%")
                    ).first() is not None
                else:
                    executed = db.query(CampaignMessage).filter(
                        CampaignMessage.campaign_id == campaign.id,
                        CampaignMessage.recipient_id == rec.id,
                        CampaignMessage.message_type == step_type
                    ).first() is not None
                
                if not executed:
                    follow_ups_due += 1
                    break  # Only count once per recipient

    return {
        "total_recipients": total_recipients,
        "emails_sent": emails_sent,
        "opened_count": opened_count,
        "clicked_count": clicked_count,
        "replied_count": replied_count,
        "positive_reply_count": positive_reply_count,
        "bounced_count": bounced_count,
        "open_rate": (opened_count / emails_sent) * 100 if emails_sent > 0 else 0,
        "click_rate": (clicked_count / emails_sent) * 100 if emails_sent > 0 else 0,
        "reply_rate": (replied_count / emails_sent) * 100 if emails_sent > 0 else 0,
        "positive_reply_rate": (positive_reply_count / emails_sent) * 100 if emails_sent > 0 else 0,
        "follow_ups_due_today": follow_ups_due,
        "top_objections": top_objections,
        "recipient_status_breakdown": recipient_status_breakdown
    }

