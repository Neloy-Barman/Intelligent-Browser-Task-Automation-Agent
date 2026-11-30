# Project Breakdown

## Overview
Intelligent Browser Task Automation Agent — a browser task automation agent powered by CrewAI.

## Current state
- Dependency environment prepared: virtual environment `venv` with CrewAI (tools, litellm) and crewai-tools (mcp) installed.
- `requirements.txt` lists the project dependencies.
- `agents/browser_automation_agent.py` defines a CrewAI `Agent` named `browser_automation_agent` using an OpenRouter LLM.
- `config/llm_config.py` builds the OpenRouter-backed CrewAI `LLM` from environment variables.

## Functionalities
- Browser Automation Agent (CrewAI Agent with role, goal, backstory, llm).
- Browser Automation Task (CrewAI Task with description, expected_output, assigned to browser_automation_agent).
- LLM Config (Variables in config/llm_config.py; common llm provider in llm_providers/llm_provider.py using shared settings).
- Crew (CrewAI Crew orchestrating browser_automation_agent and browser_automation_task).
- Main (Entry point reading user task input and kicking off the crew with interpolation).
- MCP (Playwright MCP server configuration exposed to the agent; args built dynamically from playwright_config.py; stdio params for `MCPServerAdapter` and crewai `MCPServerStdio` for native `Agent.mcps`).
- Docker/Phoenix (docker-compose.yml running Arize Phoenix for tracing and evaluations).
- Instrumentation (OpenInference packages for CrewAI and LiteLLM for tracing/evals).
- Tracing (Phoenix tracer registration under project name = repo name; settings in config/phoenix_settings.py).
- Experiments (Arize Phoenix experiment runner; experiment names derive from the dataset name and selected splits, defaulting to "(Complete Data)" when no splits are passed).
- Evaluation (`llm_providers/decision_llm_provider.py` provides the decision LLM for judges; `evals/evaluators/templates/correctness.py` holds `CORRECTNESS_PROMPT`; `evals/evaluators/__init__.py` imports that prompt, defines the custom `correctness_evaluator` (`ClassificationEvaluator`, `choices={"incorrect": 0, "correct": 1}`), the built-in `conciseness_evaluator` (`phoenix.evals.metrics.ConcisenessEvaluator`), and the `EVALUATORS` registry; `evals/evaluators/utils.py` holds shared evaluator helpers such as `is_missing_output()`; `evals/evaluators/evaluator.py` is the thin orchestrator holding `get_evaluator_config()`, `judge_row()`, `evaluate_experiment()` (reuses existing Phoenix evaluations, logs only new results to Phoenix with `log_evaluation` using the run's `trace_id`) and `evaluate_experiments()` (runs several evaluators in sequence); `evals/experiments/loader.py` handles data loading, Phoenix querying and JSON persistence (including per-evaluator label counts and a per-example `errors` list)).
- Visualization (`evals/visualizations/loader.py` loads a runs JSON that may be a single object or a list of chunks, sums `total_samples`, and aggregates per-evaluator label counts and `errors`; `evals/visualizations/chart.py` renders the dark dashboard bar chart with rounded cards, grouped bars, legend and percentage tiles; `evals/visualizations/visualizer.py` exposes `visualize_runs(runs_file)`, which derives everything from the JSON and writes `evals/results/visualizations/<experiment>_bar_chart.png`; a per-experiment runner lives under `evals/visualizations/runners/`).
- Event Listener (`event_listener.py` with `CustomEventListener`; logs agent/task/tool execution start and successful completion, storing outputs in `self.results` keyed by `agent_id`, `task_id`, and `tool_name`; supports an optional `on_event` callback).
- Frontend (Streamlit chat-style UI with JSON-persisted conversation history, left sidebar showing "No conversations yet" when empty, New chat and chat navigation; chat JSON files are created only after the user sends a message and clicks Run; user messages in right-half bubbles and full-width agent responses; chat title derived from the first user message; task input pinned to the bottom via `st.bottom`; Run button in the same input row; non-blocking run flow with `BrowserAutomationCrew` running in a background thread and an `st.fragment(run_every=0.5)` polling the run; CrewAI tool events rendered as cards with loading spinner, tick + plain-text result, cross + error, per-card and global hide/show toggles; agent/task events rendered as simple status lines; final response rendered as markdown with execution steps shown at the top of the same response; execution steps persisted per user message so they remain visible when sending follow-up messages in the same chat; bottom-right auto-dismissing error toasts; `PYTHONIOENCODING=utf-8` set at startup so CrewAI telemetry can upload traces on Windows without disabling tracing).
