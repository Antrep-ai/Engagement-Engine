import uuid
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from schemas.campaign_create_schema import CampaignCreateSchema
from models import Campaign, CampaignRecipient, CampaignMessage, CampaignSequenceStep, AuditLog, SystemSetting
from services.template_render_service import render_template
from services.crm_sync_service import sync_to_crm

def create_campaign_from_shortlist(db: Session, payload: CampaignCreateSchema) -> dict:
    """
    Creates a campaign using a Matching Engine shortlist.
    Renders initial outreach messages based on selected templates.
    Checks the global admin 'auto_send' setting to determine whether review is required.
    """
    # 1. Check if campaign already exists
    existing = db.query(Campaign).filter(Campaign.campaign_id == payload.campaign.id).first()
    if existing:
        return {"status": "error", "message": f"Campaign with ID {payload.campaign.id} already exists."}

    # 2. Get the global auto-send admin setting (default is manual review required / False)
    auto_send_setting = db.query(SystemSetting).filter(SystemSetting.key == "auto_send").first()
    auto_send_enabled = auto_send_setting.value.lower() == "true" if auto_send_setting else False
    
    requires_approval = not auto_send_enabled
    default_msg_status = "approved" if auto_send_enabled else "draft"

    try:
        # 3. Create Campaign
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
            status="draft" # Campaign stays in draft until approved or launched
        )
        db.add(db_campaign)
        db.commit()
        db.refresh(db_campaign)

        # 4. Create Recipients and Outreach Messages
        recipient_map = {}
        message_count = 0
        
        for r in payload.shortlist_recipients:
            # Create CampaignRecipient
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
                tags_json=[], # Empty list initially
                current_status="not_contacted"
            )
            db.add(db_rec)
            db.commit()
            db.refresh(db_rec)
            recipient_map[r.id] = db_rec.id

            # Context for template rendering
            context = {
                "contact_name": r.contact_name or "there",
                "investor_name": r.investor_name or "your fund",
                "company_name": payload.campaign.company_name,
                "sector": payload.campaign.sector or "",
                "sub_sector": payload.campaign.sub_sector or "",
                "transaction_type": payload.campaign.transaction_type or "",
                "deal_stage": payload.campaign.deal_stage or "",
                "sender_name": payload.campaign.sender_name or "ANTREP"
            }

            # Generate initial email message if template provided
            if payload.templates.email_body_template:
                subject = render_template(payload.templates.email_subject_template or "Investment Opportunity", context)
                body = render_template(payload.templates.email_body_template, context)
                
                db_msg = CampaignMessage(
                    message_id=f"msg_{payload.campaign.id}_{r.id}_email_{str(uuid.uuid4())[:8]}",
                    campaign_id=db_campaign.id,
                    recipient_id=db_rec.id,
                    channel="email",
                    message_type="initial_outreach",
                    subject=subject,
                    body=body,
                    status=default_msg_status,
                    requires_approval=requires_approval
                )
                db.add(db_msg)
                message_count += 1

            # Generate initial LinkedIn message if template provided
            if payload.templates.linkedin_body_template:
                body = render_template(payload.templates.linkedin_body_template, context)
                
                db_msg = CampaignMessage(
                    message_id=f"msg_{payload.campaign.id}_{r.id}_li_{str(uuid.uuid4())[:8]}",
                    campaign_id=db_campaign.id,
                    recipient_id=db_rec.id,
                    channel="linkedin",
                    message_type="initial_outreach",
                    subject="LinkedIn Outreach",
                    body=body,
                    status=default_msg_status,
                    requires_approval=requires_approval
                )
                db.add(db_msg)
                message_count += 1

        # 5. Create Sequence Steps
        for s in payload.sequence_steps:
            db_step = CampaignSequenceStep(
                sequence_id=f"seq_{payload.campaign.id}_{s.step_number}",
                campaign_id=db_campaign.id,
                step_number=s.step_number,
                day_offset=s.day_offset,
                channel=s.channel,
                action_type=s.action_type,
                template_type=s.template_type,
                email_subject_template=s.email_subject_template,
                email_body_template=s.email_body_template,
                linkedin_body_template=s.linkedin_body_template,
                whatsapp_body_template=s.whatsapp_body_template,
                condition="no_reply",
                requires_manual_approval=s.requires_manual_approval
            )
            db.add(db_step)

        # 6. Audit Log
        db_audit = AuditLog(
            actor=payload.campaign.primary_owner_name or "system",
            action="campaign_created_from_shortlist",
            resource_type="campaign",
            resource_id=db_campaign.campaign_id,
            metadata_json={
                "recipients_count": len(payload.shortlist_recipients),
                "messages_generated": message_count,
                "auto_send_enabled": auto_send_enabled
            }
        )
        db.add(db_audit)
        db.commit()

        # 7. Sync back to CRM
        sync_to_crm(
            db=db,
            campaign_db_id=db_campaign.id,
            event_type="campaign_created",
            payload={
                "campaign_id": db_campaign.campaign_id,
                "company_name": db_campaign.company_name,
                "deal_id": db_campaign.deal_id,
                "recipient_count": len(payload.shortlist_recipients)
            }
        )

        return {
            "status": "success",
            "campaign_id": db_campaign.campaign_id,
            "recipient_count": len(payload.shortlist_recipients),
            "message_count": message_count,
            "auto_send_enabled": auto_send_enabled
        }

    except IntegrityError as e:
        db.rollback()
        return {"status": "error", "message": "Database integrity constraint violated. Ensure all IDs are unique."}
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}
