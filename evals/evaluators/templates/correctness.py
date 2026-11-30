CORRECTNESS_PROMPT = """You are an evaluation judge for a browser automation agent.

User query:
{query}

Expected answer:
{expected_answer}

Agent output:
{agent_output}

Decide whether the agent output correctly answers the user query.
- Mark it "correct" when the agent output contains the expected answer or a
  clearly equivalent answer. Extra wording, explanation, or formatting is fine.
- Mark it "incorrect" when the answer is missing, wrong, contradicts the
  expected answer, or answers a different question.
"""
