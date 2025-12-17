import requests
import uuid

BASE_URL = "http://127.0.0.1:8000"

def test_deep_dive_limit():
    # 1. Start Interview
    candidate = f"LimitTest_{uuid.uuid4().hex[:6]}"
    print(f"\n[Step 1] Starting Interview for {candidate}...")
    resp = requests.post(f"{BASE_URL}/interview/start", json={"candidate_name": candidate, "domain": "Machine learning"})
    data = resp.json()
    interview_id = data["id"]
    print(f"  -> ID: {interview_id}, Topic: {data['topic']}")
    
    bad_answer = "I don't know."

    # Loop through 5 questions
    # Q1: Should Deep Dive (Count -> 1)
    # Q2: Should Deep Dive (Count -> 2)
    # Q3: Should NOT Deep Dive (Limit Reached) -> Move to Next Topic
    # Q4: Should NOT Deep Dive
    # Q5: Should NOT Deep Dive
    
    deep_dives_actually_started = 0
    
    for q_num in range(1, 6):
        print(f"\n[Question {q_num}] Processing...")
        
        # Current Q is pending answer.
        # We give bad answer.
        # Determine EXPECTED behavior based on q_num
        
        # We need to loop answer submissions until 'next_topic' happens or completed
        
        step_in_topic = 0
        topic_status = "continue"
        
        while topic_status == "continue":
            step_in_topic += 1
            print(f"  -> Submitting answer {step_in_topic}...")
            resp = requests.post(f"{BASE_URL}/interview/answer", json={"interview_id": interview_id, "answer": bad_answer})
            ans_data = resp.json()
            topic_status = ans_data["status"]
            
            # Check message
            msg = ans_data.get("message") or ""
            print(f"     Status: {topic_status}, Msg: {msg}")
            
            if topic_status == "completed":
                break
            
            if "Moving to next topic" in msg:
                # Topic finished.
                # If we did > 1 step, it was a deep dive (or just a transition). 
                # Actually, depth > 0 is deep dive. 
                # Since we can't easily see depth in response, we infer:
                # If step_in_topic > 1, it meant we were asked follow-ups.
                if step_in_topic > 1:
                    deep_dives_actually_started += 1
                    print(f"     => Deep Dive Verified for Q{q_num}")
                else:
                    print(f"     => No Deep Dive for Q{q_num}")
                break
                
    print(f"\n[Result] Total Deep Dives: {deep_dives_actually_started}")
    
    # Assertions
    # Note: Depending on randomness, we might get fewer than 5 Qs if topics run out, 
    # but we seeded 7 so we should be fine.
    
    # Q1: Deep Dive (1)
    # Q2: Deep Dive (2)
    # Q3+: No Deep Dive
    # So max should be 2.
    
    assert deep_dives_actually_started <= 2, f"Failed! Too many deep dives: {deep_dives_actually_started}"
    assert deep_dives_actually_started == 2, f"Warning: Expected 2 deep dives (got {deep_dives_actually_started}). Did randomness pick 'good' questions? Or logic failure?"

if __name__ == "__main__":
    test_deep_dive_limit()
