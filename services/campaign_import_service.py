from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from schemas.campaign_input_schema import CampaignInputSchema
from models import Campaign, CampaignRecipient, CampaignMessage, CampaignSequenceStep, AuditLog
import json

def import_campaign(db: Session, payload: CampaignInputSchema):
    # Check if campaign already exists
    existing = db.query(Campaign).filter(Campaign.campaign_id == payload.campaign.id).first()
    if existing:
        return {"status": "error", "message": "Campaign already exists"}

    try:
        # Create Campaign
        db_campaign = Campaign(
            campaign_id=payload.campaign.id,
            deal_id=payload.campaign.deal_id,
            company_name=payload.campaign.company_name,
            sector=payload.campaign.sector,
            sub_sector=payload.campaign.sub_sector,
            campaign_type=payload.campaign.campaign_type,
            transaction_type=payload.campaign.transaction_type,
            deal_stage=payload.campaign.deal_stage,
            primary_owner_name=payload.campaign.primary_owner_name,
            review_owner_name=payload.campaign.review_owner_name,
            sender_name=payload.campaign.sender_name,
            sender_email=payload.campaign.sender_email,
            status="draft"
        )
        db.add(db_campaign)
        db.commit()
        db.refresh(db_campaign)

        # Create Recipients
        recipient_map = {}
        for r in payload.recipients:
            db_rec = CampaignRecipient(
                recipient_id=r.id,
                campaign_id=db_campaign.id,
                investor_id=r.investor_id,
                investor_name=r.investor_name,
                investor_type=r.investor_type,
                contact_name=r.contact_name,
                contact_email=r.contact_email,
                contact_phone=r.contact_phone,
                contact_linkedin_url=r.contact_linkedin_url,
                location=r.location,
                priority=r.priority,
                fit_score=r.fit_score,
                fit_reason=r.fit_reason,
                owner=r.owner,
                tags_json=r.tags
            )
            db.add(db_rec)
            db.commit()
            db.refresh(db_rec)
            recipient_map[r.id] = db_rec.id

        # Create Messages
        msg_count = 0
        for m in payload.outreach_messages:
            db_msg = CampaignMessage(
                message_id=m.id,
                campaign_id=db_campaign.id,
                recipient_id=recipient_map[m.recipient_id],
                channel=m.channel,
                message_type=m.message_type,
                subject=m.subject,
                body=m.body,
                status="draft",
                requires_approval=True
            )
            db.add(db_msg)
            msg_count += 1
        
        # Create Sequence Steps
        for s in payload.follow_up_sequence:
            db_step = CampaignSequenceStep(
                sequence_id=s.id,
                campaign_id=db_campaign.id,
                step_number=s.step_number,
                day_offset=s.day_offset,
                channel=s.channel,
                action_type=s.action_type,
                template_type=s.template_type,
                email_subject_template=getattr(s, "email_subject_template", None),
                email_body_template=getattr(s, "email_body_template", None),
                linkedin_body_template=getattr(s, "linkedin_body_template", None),
                whatsapp_body_template=getattr(s, "whatsapp_body_template", None),
                condition=s.condition,
                owner_type=s.owner_type,
                requires_manual_approval=s.requires_manual_approval
            )
            db.add(db_step)

        # Audit Log
        db_audit = AuditLog(
            actor="system_import",
            action="campaign_imported",
            resource_type="campaign",
            resource_id=db_campaign.campaign_id
        )
        db.add(db_audit)
        
        db.commit()

        return {
            "campaign_id": db_campaign.campaign_id,
            "recipient_count": len(payload.recipients),
            "message_count": msg_count,
            "status": "success"
        }

    except IntegrityError as e:
        db.rollback()
        return {"status": "error", "message": "A database error occurred. Ensure all IDs are unique (Campaign, Recipients, Messages)."}
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}
