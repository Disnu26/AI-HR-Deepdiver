import pytest
import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_machine_learning_flow():
    # 1. Start Interview
    print("\n[Step 1] Starting Interview...")
    payload = {
        "candidate_name": "Balu",
        "domain": "Machine learning"
    }
    resp = requests.post(f"{BASE_URL}/interview/start", json=payload)
    assert resp.status_code == 200, f"Start failed: {resp.text}"
    
    data = resp.json()
    interview_id = data["id"]
    topic = data["topic"]
    question = data["current_question"]
    
    print(f"  -> ID: {interview_id}")
    print(f"  -> Topic: {topic}")
    print(f"  -> Question: {question}")
    
    # Needs to match 'Outliers' or whatever is first in DB for Machine learning
    # Based on previous tool outputs, "Outliers" seems to be the topic.
    
    # 2. Trigger Deep Dive (Answer 1)
    # We give a bad answer to force low similarity
    print("\n[Step 2] Submitting Bad Answer 1 to Base Question...")
    bad_answer = "I don't know, it is just a point."
    resp = requests.post(f"{BASE_URL}/interview/answer", json={
        "interview_id": interview_id,
        "answer": bad_answer
    })
    assert resp.status_code == 200
    data = resp.json()
    
    print(f"  -> Status: {data['status']}")
    print(f"  -> Next Q: {data['next_question']}")
    
    assert data["status"] == "continue"
    assert "Moving to next topic" not in (data["message"] or "")
    
    # 3. Trigger Deep Dive (Answer 2 -> Follow up 1)
    print("\n[Step 3] Submitting Bad Answer 2 to Follow-up 1...")
    resp = requests.post(f"{BASE_URL}/interview/answer", json={
        "interview_id": interview_id,
        "answer": bad_answer
    })
    data = resp.json()
    print(f"  -> Status: {data['status']}")
    print(f"  -> Next Q: {data['next_question']}")
    assert data["status"] == "continue"

    # 4. Trigger Deep Dive (Answer 3 -> Follow up 2)
    print("\n[Step 4] Submitting Bad Answer 3 to Follow-up 2...")
    resp = requests.post(f"{BASE_URL}/interview/answer", json={
        "interview_id": interview_id,
        "answer": bad_answer
    })
    data = resp.json()
    print(f"  -> Status: {data['status']}")
    print(f"  -> Next Q: {data['next_question']}")
    assert data["status"] == "continue"

    # 5. Trigger Transition (Answer 4 -> Follow up 3)
    # This answer completes the max_depth=3 limit.
    # The engine should return status="next_topic" (or routes handles it)
    # The ROUTE converts "next_topic" to {status="continue", message="Moving to next topic..."}
    # AND returns the NEXT TOPIC's base question.
    
    print("\n[Step 5] Submitting Bad Answer 4 to Follow-up 3 (Should trigger transition)...")
    resp = requests.post(f"{BASE_URL}/interview/answer", json={
        "interview_id": interview_id,
        "answer": bad_answer
    })
    data = resp.json()
    
    print(f"  -> Status: {data['status']}")
    print(f"  -> Message: {data['message']}")
    print(f"  -> Next Q: {data['next_question']}")
    
    # Assertions for transition
    assert data["status"] == "continue"
    assert data["message"] is not None
    assert "Moving to next topic" in data["message"]
    assert data["next_question"] is not None
    # Check if the next question is from the Next Topic (e.g., "Basic" -> "Difference between supervised...")
    # We can check if it's NOT a generated follow-up, but a static one.
    print(f"  -> Verified: Moved to next topic '{data['message']}'")

    # 6. Loop until completion (Max 5 Questions)
    print("\n[Step Loop] Answering until completion...")
    
    status = "continue"
    i = 0
    # We expect roughly 4 more main questions. 
    # If we give 'good' answers to avoid deep dive, it goes faster.
    # If we give 'bad' answers, deep dive triggers.
    # Let's give mixed answers.
    
    while status != "completed" and i < 30:
        i += 1
        ans = "This is a concept in machine learning regarding data."
        print(f"\n  [Loop {i}] Submitting answer: {ans}")
        resp = requests.post(f"{BASE_URL}/interview/answer", json={
            "interview_id": interview_id,
            "answer": ans
        })
        data = resp.json()
        status = data["status"]
        print(f"  -> Status: {status}")
        if data.get("message"):
            print(f"  -> Msg: {data['message']}")

    assert status == "completed"
    print("\n[Step End] Interview Completed.")
    
    # 7. Verify Result API
    print("\n[Step Result] Fetching Interview Result...")
    resp = requests.get(f"{BASE_URL}/interview/result/{interview_id}")
    assert resp.status_code == 200
    res_data = resp.json()
    
    print(f"  -> Result Data: {res_data}")
    assert res_data["total_questions"] > 0
    assert "Pass" in res_data["result"] or "Fail" in res_data["result"]
    assert res_data["total_score"] >= 0.0
