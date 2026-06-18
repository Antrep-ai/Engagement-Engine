import json
import os

def test_import_campaign(test_client):
    file_path = os.path.join(os.path.dirname(__file__), "..", "sample_data", "engagement_engine_input.json")
    with open(file_path, "r") as f:
        payload = json.load(f)

    response = test_client.post("/campaigns/import", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["campaign_id"] == "camp_test_011"
    assert data["recipient_count"] == 1
    assert data["message_count"] == 1

