from sqlalchemy.orm import Session
from models import CampaignRecipient, CampaignSequenceStep, DealTask, CampaignMessage, SuppressionList, SystemSetting
from services.template_render_service import render_template
from services.crm_sync_service import sync_to_crm
from datetime import datetime, timezone, timedelta
import uuid

def run_followup_check(db: Session, campaign_id: int):
    # Retrieve the global auto_send setting
    auto_send_setting = db.query(SystemSetting).filter(SystemSetting.key == "auto_send").first()
    auto_send_enabled = auto_send_setting.value.lower() == "true" if auto_send_setting else False
    
    requires_approval = not auto_send_enabled
    default_msg_status = "approved" if auto_send_enabled else "draft"

    # Get campaign recipients who are contacted and haven't replied
    recipients = db.query(CampaignRecipient).filter(
        CampaignRecipient.campaign_id == campaign_id,
        CampaignRecipient.current_status == "contacted"
    ).all()

    tasks_created = 0
    drafts_created = 0
    now = datetime.now(timezone.utc)

    for rec in recipients:
        # 1. Compliance check: skip if unsubscribed or in suppression list
        if rec.current_status == "unsubscribed" or not rec.contact_email:
            continue
        
        is_suppressed = db.query(SuppressionList).filter(
            SuppressionList.email == rec.contact_email
        ).first()
        if is_suppressed:
            rec.current_status = "unsubscribed"
            db.commit()
            continue

        # 2. Find latest sent message
        latest_msg = db.query(CampaignMessage).filter(
            CampaignMessage.recipient_id == rec.id,
            CampaignMessage.status == "sent"
        ).order_by(CampaignMessage.sent_at.desc()).first()

        if not latest_msg or not latest_msg.sent_at:
            continue
        
        # Get sequence steps for this campaign
        steps = db.query(CampaignSequenceStep).filter(
            CampaignSequenceStep.campaign_id == campaign_id
        ).order_by(CampaignSequenceStep.step_number).all()

        for step in steps:
            # SQLite drops timezone info, so we ensure the DB datetime is UTC-aware before subtracting
            sent_at_aware = latest_msg.sent_at.replace(tzinfo=timezone.utc) if latest_msg.sent_at.tzinfo is None else latest_msg.sent_at
            
            # Check if follow-up interval has passed
            if step.day_offset > 0 and (now - sent_at_aware) > timedelta(days=step.day_offset):
                step_type = step.template_type or f"follow_up_{step.step_number}"
                
                # Check for duplicate tasks/messages for this step
                if step.channel == "linkedin" or step.action_type == "task":
                    # Check if DealTask already created
                    existing_task = db.query(DealTask).filter(
                        DealTask.campaign_id == campaign_id,
                        DealTask.recipient_id == rec.id,
                        DealTask.title.like(f"%step {step.step_number}%") | DealTask.description.like(f"%step {step.step_number}%")
                    ).first()
                    
                    if not existing_task:
                        description = f"Automated reminder for step {step.step_number}. Investor: {rec.investor_name}."
                        if step.linkedin_body_template:
                            context = {
                                "contact_name": rec.contact_name or "there",
                                "investor_name": rec.investor_name or "your fund",
                                "company_name": rec.campaign.company_name,
                                "sector": rec.campaign.sector or "",
                                "sender_name": rec.campaign.sender_name or "ANTREP"
                            }
                            rendered_li = render_template(step.linkedin_body_template, context)
                            description += f"\n\nSuggested LinkedIn Message:\n{rendered_li}"

                        task = DealTask(
                            deal_id=rec.campaign.deal_id,
                            campaign_id=campaign_id,
                            recipient_id=rec.id,
                            title=f"{step.channel.capitalize()} follow-up for {rec.contact_name} (step {step.step_number})",
                            description=description,
                            owner=rec.owner or "system",
                            due_at=now,
                            status="open"
                        )
                        db.add(task)
                        tasks_created += 1
                        db.commit()
                        
                        # Sync reminder to CRM
                        sync_to_crm(
                            db=db,
                            campaign_db_id=campaign_id,
                            event_type="reminder_created",
                            payload={
                                "recipient_id": rec.recipient_id,
                                "investor_name": rec.investor_name,
                                "step_number": step.step_number,
                                "channel": step.channel,
                                "deal_id": rec.campaign.deal_id
                            }
                        )
                elif step.channel == "whatsapp":
                    # Check if CampaignMessage already created for this follow-up step
                    existing_msg = db.query(CampaignMessage).filter(
                        CampaignMessage.campaign_id == campaign_id,
                        CampaignMessage.recipient_id == rec.id,
                        CampaignMessage.message_type == step_type
                    ).first()
                    
                    if not existing_msg:
                        # Template context
                        context = {
                            "contact_name": rec.contact_name or "there",
                            "investor_name": rec.investor_name or "your fund",
                            "company_name": rec.campaign.company_name,
                            "sector": rec.campaign.sector or "",
                            "sender_name": rec.campaign.sender_name or "ANTREP"
                        }
                        
                        # Determine templates to use (custom step-specific or system defaults)
                        body_template = step.whatsapp_body_template or "Hi {{ contact_name }},\n\nJust following up on the investment opportunity for {{ company_name }} we shared earlier. Let me know if you have any questions.\n\nBest,\n{{ sender_name }}"
                        
                        body = render_template(body_template, context)
                        
                        msg = CampaignMessage(
                            message_id=f"msg_{rec.campaign.campaign_id}_{rec.recipient_id}_fup_wa_{step.step_number}_{str(uuid.uuid4())[:8]}",
                            campaign_id=campaign_id,
                            recipient_id=rec.id,
                            channel="whatsapp",
                            message_type=step_type,
                            subject="WhatsApp Follow-up",
                            body=body,
                            status=default_msg_status,
                            requires_approval=requires_approval
                        )
                        db.add(msg)
                        drafts_created += 1
                        db.commit()
                        
                        # Sync draft generation to CRM
                        sync_to_crm(
                            db=db,
                            campaign_db_id=campaign_id,
                            event_type="followup_drafted",
                            payload={
                                "recipient_id": rec.recipient_id,
                                "investor_name": rec.investor_name,
                                "step_number": step.step_number,
                                "message_id": msg.message_id,
                                "deal_id": rec.campaign.deal_id
                             }
                         )
                else:
                    # step.channel == "email" & action_type == "send_message"
                    # Check if CampaignMessage already created for this follow-up step
                    existing_msg = db.query(CampaignMessage).filter(
                        CampaignMessage.campaign_id == campaign_id,
                        CampaignMessage.recipient_id == rec.id,
                        CampaignMessage.message_type == step_type
                    ).first()
                    
                    if not existing_msg:
                        # Template context
                        context = {
                            "contact_name": rec.contact_name or "there",
                            "investor_name": rec.investor_name or "your fund",
                            "company_name": rec.campaign.company_name,
                            "sector": rec.campaign.sector or "",
                            "sender_name": rec.campaign.sender_name or "ANTREP"
                        }
                        
                        # Determine templates to use (custom step-specific or system defaults)
                        body_template = step.email_body_template or "Hi {{ contact_name }},\n\nJust following up on the investment opportunity for {{ company_name }} we shared earlier. Let me know if you have any questions.\n\nBest,\n{{ sender_name }}"
                        
                        if step.email_subject_template:
                            subject_template = step.email_subject_template
                        else:
                            subject_template = f"Re: {latest_msg.subject}" if latest_msg.subject else "Follow up: Investment Opportunity"
                        
                        body = render_template(body_template, context)
                        subject = render_template(subject_template, context)
                        
                        msg = CampaignMessage(
                            message_id=f"msg_{rec.campaign.campaign_id}_{rec.recipient_id}_fup_{step.step_number}_{str(uuid.uuid4())[:8]}",
                            campaign_id=campaign_id,
                            recipient_id=rec.id,
                            channel="email",
                            message_type=step_type,
                            subject=subject,
                            body=body,
                            status=default_msg_status,
                            requires_approval=requires_approval
                        )
                        db.add(msg)
                        drafts_created += 1
                        db.commit()
                        
                        # Sync draft generation to CRM
                        sync_to_crm(
                            db=db,
                            campaign_db_id=campaign_id,
                            event_type="followup_drafted",
                            payload={
                                "recipient_id": rec.recipient_id,
                                "investor_name": rec.investor_name,
                                "step_number": step.step_number,
                                "message_id": msg.message_id,
                                "deal_id": rec.campaign.deal_id
                            }
                        )

    return {"tasks_created": tasks_created, "drafts_created": drafts_created}

