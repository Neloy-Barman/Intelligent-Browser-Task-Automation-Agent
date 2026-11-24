# Code Map

## Environment setup
- `requirements.txt` — Python dependencies (crewai[tools], crewai[litellm], crewai-tools[mcp]).
- `venv/` — Local Python 3.11 virtual environment with the above dependencies installed.
- `docker-compose.yml` — Runs Arize Phoenix (UI on 6006, OTLP gRPC on 4317) for tracing/evaluations.

## Notes
- Application source code lives under `agents/`, `tasks/`, `config/`, `llm_providers/`, `mcp_servers/`, `callbacks/`, `tracing/`, `custom_tools/`, `utils/`, `frontend/`.

## Application
- `agents/browser_automation_agent.py` — Initializes a CrewAI `Agent` (variable `browser_automation_agent`) with role/goal/backstory from `config/agents/browser_automation_agent.py`, plus `llm`, `mcps`, and `FileReadTool`.
- `agents/planner_agent.py` — Initializes a CrewAI `Agent` (variable `planner_agent`) with role/goal/backstory from `config/agents/planner_agent.py`.
- `agents/implementation_agent.py` — Initializes a CrewAI `Agent` (variable `implementation_agent`) with role/goal/backstory from `config/agents/implementation_agent.py`.
- `agents/planner.py` — Additional planner-related module.
- `tasks/browser_automation_task.py` — Defines a CrewAI `Task` (variable `browser_automation_task`) with `description`, `expected_output`, assigned to `browser_automation_agent`.
- `tasks/planner_task.py` — Defines a CrewAI `Task` (variable `planner_task`) for planning and checklist generation.
- `tasks/implementation_task.py` — Defines a CrewAI `Task` (variable `implementation_task`) for executing a plan.
- `config/llm_config.py` — Holds all LLM environment variables and defines `LLM_PROVIDER` selector.
- `config/playwright_config.py` — Playwright MCP settings (browser, headless, timeouts, codegen, blocked tools, snapshot dir).
- `config/phoenix_config.py` — Phoenix tracing settings (project name, auto_instrument).
- `config/eval_config.py` — Evaluation/dataset configuration (PHOENIX_BASE_URL, DATASET_A_*).
- `config/base_config.py` — Base directory configuration.
- `config/tasks_config.py` — Task-related configuration.
- `config/agents/browser_automation_agent.py` — Browser agent role/goal/backstory.
- `config/agents/planner_agent.py` — Planner agent role/goal/backstory (imports browser agent + tool mapping).
- `config/agents/implementation_agent.py` — Implementation agent role/goal/backstory (empty placeholders).
- `llm_providers/llm_provider.py` — Common LLM construction using shared variables from config/llm_config.py.
- `llm_providers/__init__.py` — Re-exports `llm` for use by agents.
- `mcp_servers/playwright_mcp.py` — Builds Playwright MCP args/env dynamically and defines `playwright_mcp_server` + `build_playwright_env`.
- `callbacks/crew_callbacks.py` — Crew kickoff callbacks (cleanup Playwright snapshot files).
- `tracing/phoenix_tracing.py` — Registers Phoenix tracer using settings from config/phoenix_config.py.
- `custom_tools/prompt_user_input.py` — `prompt_user_input` tool for conditional human input.
- `utils/agent_tools.py` — `get_agent_tool_descriptions(agent)` helper to list tools and descriptions.
- `frontend/app.py` — Streamlit UI (title, task input, Run button, result display).
- `crew.py` — Defines a CrewAI `Crew` (variable `crew`) with browser automation agent and task.
- `main.py` — Entry point: reads a browser task, imports tracing, kicks off `crew`.
- `browser_automation_crew.py` — Class-based crew wrapper using MCPServerAdapter with lifecycle management.
- `manual_browser_task.py` — Manual Playwright walkthrough script for the products task.
- `manual_mcp_tools.py` — Manual MCP tool inspection/execution script.
- `manual_crew_mcp.py` — Manual crew using MCP adapter (reference).
- `bac_2.py` — Additional script/experiment file.
- `evals/dataset_inserter.py` — Inserts golden datasets (JSON/CSV) into Arize Phoenix.
- `evals/run_dataset_insertion.py` — Runner that inserts configured datasets.
- `evals/experiment_runner.py` — Dynamic Phoenix experiment runner class.
- `evals/run_information_retrieval_experiment.py` — Runs information retrieval experiment with paraphrased navigation.
- `manual_result_tool_calls.py` — Reads result.json and prints tool calls with sequence numbers.
- `eval_data/qa_playground.json` — Golden dataset (array of website/task entries).
- `eval_data/information_retrieval.csv` — Evaluation dataset (information retrieval).
- `eval_data/information_retrieval.csv` — Evaluation dataset (information retrieval).
- `assets/architecture_diagram.jpeg` — Architecture diagram image.
- `docs/IMAGE_PROMPTS.md` — Image generation prompts for diagrams and demo materials.
- `docs/MANUAL_TASK_BREAKDOWN.md` — Manual Playwright task steps and prompting takeaways.
- `docs/MISTAKES_AND_SOLVES.md` — Mistakes encountered and approaches taken.
- `docs/ISSUE_AND_FIXES.md` — Issues and fixes log.
- `docs/PLAN.md` — Project plan and progress tracker.
- `docs/PROJECT_BREAKDOWN.md` — Project functionality breakdown.
- `docs/CODEMAP.md` — This file.

## Docs
- `docs/IMAGE_PROMPTS.md` — Image generation prompts for diagrams and demo materials.
- `docs/MANUAL_TASK_BREAKDOWN.md` — Manual Playwright task steps and prompting takeaways.
- `docs/MISTAKES_AND_SOLVES.md` — Mistakes encountered and approaches taken.
- `docs/ISSUE_AND_FIXES.md` — Issues and fixes log.
