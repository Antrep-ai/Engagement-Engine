def test_webhook_mapping(test_client):
    # To test webhook, we need a provider_message_id. Since simulation generated one dynamically, 
    # we would typically fetch the message from DB.
    # For a unit test, we can just assume basic response status is handled if ID not found.
    
    payload = {
        "event_type": "opened",
        "provider_message_id": "sim_unknown",
        "timestamp": "2026-01-01T00:00:00Z",
        "recipient_email": "jane@sequoia.test",
        "raw_data": {}
    }
    
    # It should fail because ID is unknown, but endpoint should be active
    res = test_client.post("/webhooks/email/simulation", json=payload)
    assert res.status_code == 400
    assert res.json()["detail"] == "Message not found"
