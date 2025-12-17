import requests
import json
import sys

BASE_URL = "http://127.0.0.1:8000"

def run_simulation():
    # 1. Start Interview
    print(f"Starting interview for domain 'Machine learning'...")
    resp = requests.post(f"{BASE_URL}/interview/start", json={
        "candidate_name": "TestBot",
        "domain": "Machine learning"
    })
    if resp.status_code != 200:
        print("Failed to start:", resp.text)
        return

    data = resp.json()
    interview_id = data["id"]
    current_topic = data["topic"]
    current_question = data["current_question"]
    print(f"Interview ID: {interview_id}")
    print(f"Topic: {current_topic}")
    print(f"Q1 (Base): {current_question}")
    
    # 2. Loop to test deep dive
    # We will send "bad" answers to force deep dive.
    # We expect:
    # Answer 1 (to Base) -> Depth 1 (DD1)
    # Answer 2 (to DD1) -> Depth 2 (DD2)
    # Answer 3 (to DD2) -> Depth 3 (DD3)
    # Answer 4 (to DD3) -> Next Topic (Depth 0)
    
    bad_answer = "I am not sure, I think it is something about data."
    
    for i in range(1, 6): # Run enough times to see transition
        print(f"\nSubmitting Answer {i} (forcing low score)...")
        payload = {
            "interview_id": interview_id,
            "answer": bad_answer
        }
        resp = requests.post(f"{BASE_URL}/interview/answer", json=payload)
        res_data = resp.json()
        
        status = res_data.get("status")
        msg = res_data.get("message")
        next_q = res_data.get("next_question")
        
        print(f"Status: {status}")
        if msg:
            print(f"Message: {msg}")
        if next_q:
            print(f"Next Q: {next_q}")
            
        if "Moving to next topic" in str(msg) or status == "completed":
            print("\n--- Topic Transition Detected ---")
            break

if __name__ == "__main__":
    run_simulation()
