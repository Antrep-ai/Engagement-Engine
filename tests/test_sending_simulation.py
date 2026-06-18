def test_approve_and_launch(test_client):
    # Approve message
    res = test_client.post("/messages/msg_test_011/approve?actor=test_admin")
    assert res.status_code == 200

    # Approve campaign
    res = test_client.post("/campaigns/camp_test_011/approve?actor=test_admin")
    assert res.status_code == 200

    # Launch simulation
    res = test_client.post("/campaigns/camp_test_011/launch", json={"mode": "simulation"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["messages_sent"] == 1

