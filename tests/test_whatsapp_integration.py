import pytest
from unittest.mock import patch
from models import Campaign, CampaignRecipient, CampaignMessage, CampaignEvent, ProviderWebhookEvent
from config import settings
from tests.conftest import TestingSessionLocal


def test_whatsapp_simulation_flow(test_client):
    # Setup test campaign, recipient, and whatsapp message in DB
    db = TestingSessionLocal()
    try:
        # Create campaign
        campaign = Campaign(
            campaign_id="camp_wa_sim_001",
            deal_id="deal_wa_sim_001",
            company_name="Sim Corp",
            status="approved",
            primary_owner_name="banker_bob",
            sender_name="Bob",
            sender_email="bob@sim.test"
        )
        db.add(campaign)
        db.commit()

        # Create recipient
        rec = CampaignRecipient(
            recipient_id="rec_wa_sim_001",
            campaign_id=campaign.id,
            investor_name="Sim Investor",
            contact_name="Sim Contact",
            contact_phone="+1234567890",
            current_status="not_contacted"
        )
        db.add(rec)
        db.commit()

        # Create whatsapp message
        msg = CampaignMessage(
            message_id="msg_wa_sim_001",
            campaign_id=campaign.id,
            recipient_id=rec.id,
            channel="whatsapp",
            message_type="initial_outreach",
            subject="WhatsApp Sim Subject",
            body="Hello Sim, this is a WhatsApp message.",
            status="approved"
        )
        db.add(msg)
        db.commit()

        # Set provider to simulation
        with patch.object(settings, "WHATSAPP_PROVIDER", "simulation"):
            response = test_client.post(f"/campaigns/camp_wa_sim_001/launch-whatsapp")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["messages_sent"] == 1

            # Verify status in database
            db.refresh(msg)
            db.refresh(rec)
            assert msg.status == "sent"
            assert msg.provider == "simulation"
            assert msg.provider_message_id.startswith("sim_wa_")
            assert rec.current_status == "contacted"

            # Verify events
            event = db.query(CampaignEvent).filter(
                CampaignEvent.message_id == msg.id,
                CampaignEvent.event_type == "whatsapp_sent"
            ).first()
            assert event is not None
            assert event.event_source == "simulation"
            assert event.event_payload_json["to_phone"] == "1234567890"

    finally:
        db.close()


def test_whatsapp_interakt_missing_api_key(test_client):
    db = TestingSessionLocal()
    try:
        # Create campaign
        campaign = Campaign(
            campaign_id="camp_wa_interakt_err",
            deal_id="deal_wa_interakt_err",
            company_name="Interakt Corp",
            status="approved"
        )
        db.add(campaign)
        db.commit()

        with patch.object(settings, "WHATSAPP_PROVIDER", "whatsapp_interakt"):
            with patch.object(settings, "INTERAKT_API_KEY", None):
                response = test_client.post(f"/campaigns/camp_wa_interakt_err/launch-whatsapp")
                assert response.status_code == 400
                assert "INTERAKT_API_KEY is missing" in response.json()["detail"]
    finally:
        db.close()


@patch("requests.post")
def test_whatsapp_interakt_success_flow(mock_post, test_client):
    # Setup mock response
    mock_post.return_value.status_code = 200
    mock_post.return_value.json.return_value = {
        "result": True,
        "id": "interakt_msg_12345"
    }

    db = TestingSessionLocal()
    try:
        campaign = Campaign(
            campaign_id="camp_wa_interakt_001",
            deal_id="deal_wa_interakt_001",
            company_name="Interakt Success Corp",
            status="approved"
        )
        db.add(campaign)
        db.commit()

        rec = CampaignRecipient(
            recipient_id="rec_wa_interakt_001",
            campaign_id=campaign.id,
            investor_name="Interakt Investor",
            contact_name="Interakt Contact",
            contact_phone="+919876543210",
            current_status="not_contacted"
        )
        db.add(rec)
        db.commit()

        msg = CampaignMessage(
            message_id="msg_wa_interakt_001",
            campaign_id=campaign.id,
            recipient_id=rec.id,
            channel="whatsapp",
            message_type="initial_outreach",
            subject="WhatsApp Interakt Subject",
            body="Hello Interakt, this is a WhatsApp template message.",
            status="approved",
            tracking_json={"template_name": "investor_outreach_v1", "template_values": ["Interakt Contact", "Interakt Success Corp"]}
        )
        db.add(msg)
        db.commit()

        with patch.object(settings, "WHATSAPP_PROVIDER", "whatsapp_interakt"):
            with patch.object(settings, "INTERAKT_API_KEY", "dummy_interakt_key"):
                response = test_client.post(f"/campaigns/camp_wa_interakt_001/launch-whatsapp")
                assert response.status_code == 200
                data = response.json()
                assert data["messages_sent"] == 1

                # Verify DB
                db.refresh(msg)
                assert msg.status == "sent"
                assert msg.provider == "whatsapp_interakt"
                assert msg.provider_message_id == "interakt_msg_12345"

                # Verify post call arguments
                mock_post.assert_called_once()
                args, kwargs = mock_post.call_args
                payload = kwargs["json"]
                assert payload["countryCode"] == "91"
                assert payload["phoneNumber"] == "9876543210"
                assert payload["template"]["name"] == "investor_outreach_v1"
                assert payload["template"]["bodyValues"] == ["Interakt Contact", "Interakt Success Corp"]
                assert payload["callbackData"] == "msg_wa_interakt_001"

    finally:
        db.close()


def test_whatsapp_interakt_webhook(test_client):
    db = TestingSessionLocal()
    try:
        # Create message with specific provider ID
        msg = CampaignMessage(
            message_id="msg_wa_webhook_001",
            campaign_id=999,
            recipient_id=888,
            channel="whatsapp",
            message_type="initial_outreach",
            subject="Webhook Test",
            body="Hello Webhook",
            status="sent",
            provider="whatsapp_interakt",
            provider_message_id="interakt_test_msg_999"
        )
        db.add(msg)
        db.commit()

        # Send webhook payload for delivered
        webhook_payload = {
            "version": "1.0",
            "timestamp": "2026-06-12T16:30:00Z",
            "type": "message_api_delivered",
            "data": {
                "customer": {
                    "phoneNumber": "9876543210"
                },
                "message": {
                    "id": "interakt_test_msg_999"
                }
            }
        }

        response = test_client.post("/webhooks/whatsapp/interakt", json=webhook_payload)
        assert response.status_code == 200
        assert response.json()["status"] == "success"

        # Verify DB updated
        db.refresh(msg)
        assert msg.status == "delivered"

        # Verify event logged
        event = db.query(CampaignEvent).filter(
            CampaignEvent.message_id == msg.id,
            CampaignEvent.event_type == "whatsapp_delivered"
        ).first()
        assert event is not None
        assert event.event_source == "whatsapp_interakt"

        # Send webhook payload for read
        webhook_payload["type"] = "message_api_read"
        response = test_client.post("/webhooks/whatsapp/interakt", json=webhook_payload)
        assert response.status_code == 200

        db.refresh(msg)
        assert msg.status == "read"
        assert msg.opened_at is not None

    finally:
        db.close()
