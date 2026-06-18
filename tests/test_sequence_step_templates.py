import pytest
from datetime import datetime, timezone, timedelta
from models import Campaign, CampaignRecipient, CampaignMessage, DealTask, CampaignSequenceStep
from tests.conftest import TestingSessionLocal


def test_step_specific_templates_rendering(test_client):
    db = TestingSessionLocal()
    try:
        # 1. Create a campaign
        campaign = Campaign(
            campaign_id="camp_seq_tpl_001",
            deal_id="deal_seq_tpl_001",
            company_name="Space Ventures",
            status="approved",
            primary_owner_name="banker_jane",
            sender_name="Jane Banker",
            sender_email="jane@space.test"
        )
        db.add(campaign)
        db.commit()

        # 2. Create recipient
        rec = CampaignRecipient(
            recipient_id="rec_seq_tpl_001",
            campaign_id=campaign.id,
            investor_name="Lunar Capital",
            contact_name="Neil Alden",
            contact_email="neil@lunar.test",
            contact_phone="+15550188",
            current_status="contacted"
        )
        db.add(rec)
        db.commit()

        # 3. Create initial sent message (sent 4 days ago so sequence offsets trigger)
        sent_time = datetime.now(timezone.utc) - timedelta(days=4)
        init_msg = CampaignMessage(
            message_id="msg_init_seq_tpl",
            campaign_id=campaign.id,
            recipient_id=rec.id,
            channel="email",
            message_type="initial_outreach",
            subject="Initial Teaser: Space Ventures",
            body="Initial body...",
            status="sent",
            sent_at=sent_time
        )
        db.add(init_msg)
        db.commit()

        # 4. Create sequence steps with custom templates
        step1 = CampaignSequenceStep(
            sequence_id="seq_step1_custom",
            campaign_id=campaign.id,
            step_number=1,
            day_offset=1,  # 1 day wait
            channel="email",
            action_type="send_message",
            template_type="follow_up_1",
            email_subject_template="Quick follow-up: {{ company_name }} for {{ contact_name }}",
            email_body_template="Hi {{ contact_name }},\n\nAny thoughts on {{ company_name }}?\n\nBest, {{ sender_name }}",
            condition="no_reply",
            requires_manual_approval=True
        )
        step2 = CampaignSequenceStep(
            sequence_id="seq_step2_custom",
            campaign_id=campaign.id,
            step_number=2,
            day_offset=3,  # 3 days wait
            channel="linkedin",
            action_type="task",
            template_type="follow_up_2",
            linkedin_body_template="Hey {{ contact_name }}, let's connect regarding {{ company_name }} sector investment opportunities.",
            condition="no_reply",
            requires_manual_approval=True
        )
        step3 = CampaignSequenceStep(
            sequence_id="seq_step3_custom",
            campaign_id=campaign.id,
            step_number=3,
            day_offset=2,  # 2 days wait
            channel="whatsapp",
            action_type="send_message",
            template_type="follow_up_3",
            whatsapp_body_template="Hey {{ contact_name }}, following up via WhatsApp regarding {{ company_name }} teaser.",
            condition="no_reply",
            requires_manual_approval=True
        )
        db.add(step1)
        db.add(step2)
        db.add(step3)
        db.commit()

        # 5. Run follow-up sequence check via endpoint
        response = test_client.post(f"/campaigns/{campaign.campaign_id}/run-followup-check")
        assert response.status_code == 200
        data = response.json()
        
        # Verify database changes
        # Step 1 should generate an email draft CampaignMessage
        msg_draft = db.query(CampaignMessage).filter(
            CampaignMessage.campaign_id == campaign.id,
            CampaignMessage.message_type == "follow_up_1"
        ).first()
        
        assert msg_draft is not None
        assert msg_draft.subject == "Quick follow-up: Space Ventures for Neil Alden"
        assert msg_draft.body == "Hi Neil Alden,\n\nAny thoughts on Space Ventures?\n\nBest, Jane Banker"
        
        # Step 2 should generate a DealTask with the custom message inside the description
        task_draft = db.query(DealTask).filter(
            DealTask.campaign_id == campaign.id,
            DealTask.recipient_id == rec.id
        ).first()
        
        assert task_draft is not None
        assert "Suggested LinkedIn Message:" in task_draft.description
        assert "Hey Neil Alden, let's connect regarding Space Ventures" in task_draft.description

        # Step 3 should generate a whatsapp draft CampaignMessage
        wa_draft = db.query(CampaignMessage).filter(
            CampaignMessage.campaign_id == campaign.id,
            CampaignMessage.message_type == "follow_up_3"
        ).first()

        assert wa_draft is not None
        assert wa_draft.channel == "whatsapp"
        assert wa_draft.body == "Hey Neil Alden, following up via WhatsApp regarding Space Ventures teaser."

    finally:
        db.close()
