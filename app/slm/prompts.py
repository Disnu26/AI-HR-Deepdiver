def build_followup_prompt(context: str, candidate_answer: str) -> str:
    """
    Constructs the strictly formatted prompt for the SLM.
    Context argument is kept for compatibility but ignored.
    """
    return f"""Candidate Answer:
{candidate_answer}

Instruction:
Ask ONE deep technical interview question based on the Candidate Answer.
Do not explain.
Do not repeat the answer.
If the answer is incorrect, ask a simpler corrective question.
"""

def build_evaluation_prompt(question: str, candidate_answer: str) -> str:
    return f"""Question: {question}
Candidate Answer: {candidate_answer}

Instruction:
Evaluate the Candidate Answer based on correctness and depth.
Return ONLY a score between 0.0 and 1.0.
0.0 = Completely incorrect or irrelevant.
0.5 = Partially correct / surface level.
1.0 = Perfectly correct and deep.
Output format: Just the number, nothing else.
"""
