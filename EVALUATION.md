# Browser Agent Evaluation

## Information Retrieval

### Dataset

- **File:** <a href="evals/raw_eval_data/information_retrieval.csv">information_retrieval.csv</a>
- **Site under test:** <a href="https://qa-playground-automation-testing.onrender.com/">QA Playground</a>
- **Content:** 100 paraphrased questions (30 easy, 40 medium, 30 hard), each with an expected answer, covering product data, page content and docs. They test whether the agent finds the right information however the question is worded

### Experiments and Evaluation

#### Experiment 1: Baseline agent

- **Setup:** Whole dataset (100 test samples)
- **Evaluators** (both LLM-as-judge):
  - **Correctness:** Checks whether the agent output contains the data from the expected output
  - **Conciseness:** Checks whether the output contains only the data needed to answer the user query, to catch token wastage
- **Result:** `81%` correct, but only `1%` concise
- **Observation:** The agent finds the right data but returns far more than was asked, so it wastes a lot of tokens

![Baseline results: 81% correct, 1% concise](evals/results/Information_Retrieval/Information_Retrieval/visualizations/Information_Retrieval_bar_chart.png)

#### Experiment 2: Conciseness as an agent tool

- **Setup:** 40 test samples from the dataset (2 splits of 20)
- **Approach:**
  - Added a tool, `make_content_concise`, that the agent calls before sending its final answer
  - The tool is a separate LLM call built from the conciseness evaluator's rules and constraints. It takes the user request and the gathered data, and returns only what answers the request
  - Updated the agent system prompt to explain what the tool is and when to use it
- **Evaluators** (code-based, checking whether the agent uses the tool):
  - **Tool called:** Whether the tool was called at all
  - **Call count:** How many times it was called
  - **Called last:** Whether it was called as the final step
- **Result:**
  - Tool called in only `3 of 40` samples, once each
  - In `2 of those 3`, it was not the final step
  - In the other `37`, it was never called (call count `0`), so the "called last" check did not apply
- **Observation:** The agent cannot reliably decide when to use the tool, so this approach will not hold up. A step that always runs is needed

![Tool usage results: tool called in 3 of 40 samples](evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/visualizations/Information_Retrieval_Conciseness_Tool_Added_bar_chart.png)

#### ✅ Experiment 3: Conciseness agent in the pipeline (Accepted)

- **Setup:** Whole dataset (100 test samples)
- **Approach:**
  - Removed the `make_content_concise` tool from the browser agent
  - Added a separate conciseness agent after the browser agent in a sequential pipeline: Browser agent → Conciseness agent → Final answer
  - The conciseness agent always runs, because the sequential order cannot be bypassed
- **Evaluators:** The same LLM-as-judge correctness and conciseness evaluators as Experiment 1. The code-based tool-usage evaluators from Experiment 2 were dropped, since the tool is gone
- **Result:** `88%` correct, `95%` concise

![Conciseness Agent Addition Result](evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Agent_Added/visualizations/Information_Retrieval_Conciseness_Agent_Added_bar_chart.png)

- **Observation:** Very few failures (only `1` verbose response), so this fixes the token wastage found in Experiment 1 and is adopted as the solution
- **Decision:** ✅ Accepted, and the approach we continue developing
- **Trade-off:**
  - Concise output costs one extra LLM call per request
  - **Sample Run:** The conciseness agent used `1,184` extra tokens
    - **Prompt Tokens:** `1,102`
    - **Completion Tokens:** `82`
  - **Worst Case:** Approximately `2,000` extra tokens in one run  
    ![Conciseness Agent Addition Trade-off](assets/evals/conciseness_agent_addition_tradeoff.png)
