import pytest
import requests
import uuid

BASE_URL = "http://127.0.0.1:8000"

@pytest.fixture
def unique_candidate():
    return f"TestCandi_{uuid.uuid4().hex[:8]}"

def test_start_interview_success(unique_candidate):
    """Verify starting an interview works and returns valid initial state."""
    payload = {
        "candidate_name": unique_candidate,
        "domain": "Machine learning"
    }
    resp = requests.post(f"{BASE_URL}/interview/start", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["candidate_name"] == unique_candidate
    assert data["status"] == "active"
    assert data["topic"] is not None
    assert data["current_question"] is not None
    assert data["id"] > 0
    return data

def test_start_interview_unknown_domain():
    """Verify behavior when domain has no questions."""
    payload = {
        "candidate_name": "Ghost",
        "domain": "NonExistentDomain123"
    }
    resp = requests.post(f"{BASE_URL}/interview/start", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    # Logic in route: "No questions found..." and topic "Unknown"
    assert data["current_question"] == "No questions found for this domain."
    assert data["topic"] == "Unknown"

def test_get_status_active():
    """Verify status endpoint for active interview."""
    # Start one first
    start_resp = requests.post(f"{BASE_URL}/interview/start", json={"candidate_name": "StatusCheck", "domain": "Machine learning"})
    interview_id = start_resp.json()["id"]

    resp = requests.get(f"{BASE_URL}/interview/status/{interview_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == interview_id
    assert data["status"] == "active"
    assert isinstance(data["completed_topics"], list)

def test_deep_dive_flow_logic():
    """
    Verify that providing a 'bad' answer triggers deep dive (Depth 0 -> 1 -> 2 -> 3 -> Next Topic).
    We won't go full 5 questions here to save time, just verify the transition.
    """
    # 1. Start
    start_resp = requests.post(f"{BASE_URL}/interview/start", json={"candidate_name": "DeepDiver", "domain": "Machine learning"})
    interview_id = start_resp.json()["id"]
    
    # 2. Answer 1 (Bad) -> Should go to Depth 1
    bad_ans = "I don't know."
    resp = requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": interview_id, "answer": bad_ans})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "continue"
    assert "Moving to next topic" not in (data["message"] or "")
    
    # We can't easily check 'depth' in response because it's not explicitly returned in AnswerResponse schema (Wait, checking schema...)
    # Schema check: AnswerResponse(status, next_question, message). Depth is NOT in response.
    # But we can verify it by checking if/when it moves to next topic.
    # It should take exactly 3 more bad answers to move.
    
    # 3. Answer 2 (Bad/Depth 1 -> 2)
    requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": interview_id, "answer": bad_ans})
    
    # 4. Answer 3 (Bad/Depth 2 -> 3)
    requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": interview_id, "answer": bad_ans})
    
    # 5. Answer 4 (Bad/Depth 3 -> Next Topic)
    resp = requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": interview_id, "answer": bad_ans})
    data = resp.json()
    
    # This should trigger transition
    assert data["status"] == "continue"
    assert "Moving to next topic" in (data["message"] or ""), f"Failed to transition after 3 deep dives. Msg: {data.get('message')}"

def test_full_interview_completion_pass_fail():
    """
    Verify full loop of 5 questions and result generation.
    We will provide 'good' answers to try and finish faster (avoiding deep dives if possible, or mixed).
    """
    # 1. Start
    start_resp = requests.post(f"{BASE_URL}/interview/start", json={"candidate_name": "Completer", "domain": "Machine learning"})
    interview_id = start_resp.json()["id"]
    
    print(f"\n[Test] Running full interview for ID {interview_id}...")
    
    status = "active"
    loops = 0
    max_loops = 60 # Safety
    
    while status != "completed" and loops < max_loops:
        loops += 1
        # Generic "Good" answer to hopefully pass or at least progress
        ans = "Supervised learning maps input to output based on labeled examples, while unsupervised finds hidden structure in unlabeled data."
        
        resp = requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": interview_id, "answer": ans})
        assert resp.status_code == 200
        data = resp.json()
        status = data["status"]
    
    assert status == "completed"
    
    # 2. Check Result API
    res_resp = requests.get(f"{BASE_URL}/interview/result/{interview_id}")
    assert res_resp.status_code == 200
    res_data = res_resp.json()
    
    assert res_data["interview_id"] == interview_id
    assert res_data["total_questions"] >= 5
    assert res_data["total_score"] >= 0.0
    assert res_data["result"] in ["Pass", "Fail"]
    print(f"Final Result: {res_data['result']}, Score: {res_data['total_score']}")

def test_invalid_interview_id():
    """Verify error handling for non-existent ID."""
    resp = requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": 999999, "answer": "Test"})
    assert resp.status_code == 404

def test_result_not_found_incomplete():
    """Verify result 404 if interview is not done or ID is wrong."""
    # 1. Start (Incomplete)
    start_resp = requests.post(f"{BASE_URL}/interview/start", json={"candidate_name": "Incomplete", "domain": "Machine learning"})
    interview_id = start_resp.json()["id"]
    
    # 2. Try to get result immediately
    resp = requests.get(f"{BASE_URL}/interview/result/{interview_id}")
    # The current implementation only creates the result record ON COMPLETION.
    assert resp.status_code == 404
