import pytest
import json
from datetime import datetime, timezone
from models import SystemSetting, CampaignRecipient, Objection, SuppressionList, CampaignMessage, DealTask

def test_admin_settings_api(test_client):
    # Test setting retrieval (default seeded auto_send = false)
    response = test_client.get("/settings")
    assert response.status_code == 200
    settings_list = response.json()
    assert len(settings_list) > 0
    
    auto_send = next(s for s in settings_list if s["key"] == "auto_send")
    assert auto_send["value"] == "false"

    # Test patching auto_send to true
    response = test_client.patch("/settings/auto_send", json={"value": "true"})
    assert response.status_code == 200
    assert response.json()["value"] == "true"

    # Set it back to false
    response = test_client.patch("/settings/auto_send", json={"value": "false"})
    assert response.status_code == 200
    assert response.json()["value"] == "false"


def test_shortlist_campaign_creation_manual_review(test_client):
    # Enforce auto_send = false
    test_client.patch("/settings/auto_send", json={"value": "false"})

    payload = {
        "schema_version": "1.0",
        "source_system": "Matching Engine",
        "campaign": {
            "id": "camp_shortlist_001",
            "deal_id": "deal_shortlist_001",
            "company_name": "Project Apollo",
            "sector": "Space Tech",
            "sub_sector": "Propulsion",
            "campaign_type": "Teaser Outreach",
            "transaction_type": "Series A",
            "primary_owner_name": "banker_jane",
            "review_owner_name": "banker_tom",
            "sender_name": "Apollo Team",
            "sender_email": "investors@apollo.test"
        },
        "shortlist_recipients": [
            {
                "id": "rec_shortlist_001",
                "investor_id": "inv_apollo_1",
                "investor_name": "Galaxy Ventures",
                "investor_type": "VC",
                "contact_name": "Commander Shepard",
                "contact_email": "shepard@galaxy.test",
                "contact_phone": "+15550199",
                "contact_linkedin_url": "https://linkedin.com/in/shepard",
                "location": "Boston",
                "priority": "High",
                "fit_score": 0.98,
                "fit_reason": "Top aerospace investor.",
                "owner": "banker_jane"
            }
        ],
        "templates": {
            "email_subject_template": "Investment Opportunity: {{ company_name }} (Propulsion)",
            "email_body_template": "Hi {{ contact_name }},\n\nWe represent {{ company_name }}. Since you invest in {{ sector }}, let's connect.",
            "linkedin_body_template": "Hi {{ contact_name }}, noticed your focus on {{ sector }}."
        },
        "sequence_steps": [
            {
                "step_number": 1,
                "day_offset": 3,
                "channel": "email",
                "action_type": "send_message",
                "template_type": "follow_up_1",
                "requires_manual_approval": True
            }
        ]
    }

    response = test_client.post("/campaigns", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "success"
    assert data["campaign_id"] == "camp_shortlist_001"
    assert data["recipient_count"] == 1
    assert data["message_count"] == 2 # 1 email, 1 linkedin draft generated
    assert data["auto_send_enabled"] is False

    # Check generated campaign details
    response = test_client.get("/campaigns/camp_shortlist_001")
    assert response.status_code == 200
    campaign_data = response.json()
    assert campaign_data["deal_id"] == "deal_shortlist_001"
    assert campaign_data["status"] == "draft"


def test_shortlist_campaign_creation_auto_send(test_client):
    # Enforce auto_send = true
    test_client.patch("/settings/auto_send", json={"value": "true"})

    payload = {
        "schema_version": "1.0",
        "source_system": "Matching Engine",
        "campaign": {
            "id": "camp_shortlist_002",
            "deal_id": "deal_shortlist_002",
            "company_name": "Project Artemis",
            "sector": "Space Tech",
            "primary_owner_name": "banker_jane",
            "sender_name": "Artemis Team",
            "sender_email": "investors@artemis.test"
        },
        "shortlist_recipients": [
            {
                "id": "rec_shortlist_002",
                "investor_id": "inv_artemis_1",
                "investor_name": "Lunar Capital",
                "investor_type": "VC",
                "contact_name": "Neil Alden",
                "contact_email": "neil@lunar.test",
                "contact_phone": "+15550188"
            }
        ],
        "templates": {
            "email_subject_template": "Investment: {{ company_name }}",
            "email_body_template": "Hi {{ contact_name }}, review {{ company_name }}."
        },
        "sequence_steps": []
    }

    response = test_client.post("/campaigns", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "success"
    assert data["campaign_id"] == "camp_shortlist_002"
    assert data["auto_send_enabled"] is True
    # Under auto-send, drafts are pre-approved
    assert data["message_count"] == 1


def test_objection_logging_and_suggested_responses(test_client):
    # Log objection manually
    payload = {
        "campaign_id": "camp_shortlist_001",
        "recipient_id": "rec_shortlist_001",
        "objection_text": "We don't do seed/Series A stage propulsion, the ticket size is too small for us.",
        "objection_type": "ticket_size",
        "user_id": "banker_jane"
    }

    response = test_client.post("/campaigns/objections", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["objection_type"] == "ticket_size"
    assert "co-investment sleeve" in data["suggested_response"]
    assert data["deal_id"] == "deal_shortlist_001"
    assert data["investor_id"] == "inv_apollo_1"
    assert data["user_id"] == "banker_jane"

    # Query objections filtered by deal
    response = test_client.get("/campaigns/objections?deal_id=deal_shortlist_001")
    assert response.status_code == 200
    objections = response.json()
    assert len(objections) == 1
    assert objections[0]["objection_type"] == "ticket_size"

    # Query objections filtered by investor
    response = test_client.get("/campaigns/objections?investor_id=inv_apollo_1")
    assert response.status_code == 200
    assert len(response.json()) == 1

    # Retrieve response suggestions endpoint
    response = test_client.get("/campaigns/objections/suggest?objection_type=valuation")
    assert response.status_code == 200
    assert "valuation" in response.json()["objection_type"]
    assert "supported by our current growth trajectory" in response.json()["suggested_response"]


def test_suppression_and_compliance(test_client):
    # Verify manual reply with unsubscribe adds recipient to SuppressionList
    # Create reply payload
    payload = {"reply_text": "Please remove me from this mailing list and unsubscribe."}
    response = test_client.post("/campaigns/camp_shortlist_001/recipients/rec_shortlist_001/reply", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "unsubscribed"

    # Verify followup check skips unsending to suppressed emails
    # Run follow-up check should execute without errors
    response = test_client.post("/campaigns/camp_shortlist_001/run-followup-check")
    assert response.status_code == 200
    assert response.json()["tasks_created"] == 0
    assert response.json()["drafts_created"] == 0


def test_analytics_metrics(test_client):
    response = test_client.get("/analytics/campaigns/camp_shortlist_001/metrics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_recipients"] == 1
    assert "unsubscribed" in data["recipient_status_breakdown"]
    assert data["follow_ups_due_today"] == 0
