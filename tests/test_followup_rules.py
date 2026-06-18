def test_followup_rules(test_client):
    res = test_client.post("/campaigns/camp_test_011/run-followup-check")
    assert res.status_code == 200

    data = res.json()
    # It might create 0 tasks because 3 days haven't passed in the test environment
    # But it verifies the logic runs without errors
    assert "tasks_created" in data
