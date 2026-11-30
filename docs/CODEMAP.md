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
- `llm_providers/llm_provider.py` — Common CrewAI LLM construction using shared variables from config/llm_config.py.
- `llm_providers/decision_llm_provider.py` — Phoenix `LLM` instance used by evaluators/judges.
- `llm_providers/__init__.py` — Re-exports `llm` and `decision_llm`.
- `mcp_servers/playwright_mcp.py` — Builds Playwright MCP args/env dynamically and defines `playwright_mcp_server_params` (StdioServerParameters for `MCPServerAdapter`) and `playwright_mcp_server` (crewai `MCPServerStdio` for `Agent.mcps`) + `build_playwright_env`.
- `callbacks/crew_callbacks.py` — Crew kickoff callbacks (cleanup Playwright snapshot files).
- `tracing/phoenix_tracing.py` — Registers Phoenix tracer using settings from config/phoenix_config.py.
- `custom_tools/prompt_user_input.py` — `prompt_user_input` tool for conditional human input.
- `utils/agent_tools.py` — `get_agent_tool_descriptions(agent)` helper to list tools and descriptions.
- `frontend/app.py` — Thin Streamlit orchestrator: loads custom CSS, initializes state, renders the chat sidebar, conversation history, active run fragment, run summary, toasts, and the bottom input row.
- `frontend/state.py` — Session-state management and JSON persistence for chats (under `frontend/chat_history/`); manages current chat, active run state, toast queue, and message/event updates.
- `frontend/components/chat_sidebar.py` — Left sidebar component with the New chat button and clickable chat history list.
- `frontend/components/event_cards.py` — Renders CrewAI events as styled cards with loading/tick/cross icons, results/errors, and per-card/global `<details>` hide-show toggles.
- `frontend/components/toast.py` — Bottom-right auto-dismissing toast notifications.
- `frontend/styles/__init__.py` — Helper to inject `frontend/styles/custom.css` into the Streamlit app.
- `frontend/styles/custom.css` — Custom styles for sidebar, chat bubbles, event cards, and toasts.
- `crew.py` — Defines a CrewAI `Crew` (variable `crew`) with browser automation agent and task.
- `main.py` — Entry point: reads a browser task, imports tracing, kicks off `crew`.
- `browser_automation_crew.py` — Class-based crew wrapper using MCPServerAdapter with lifecycle management; `close()` stops the MCP server adapter; `run()` catches exceptions, prints them, and returns the crew result (or `None` on failure).
- `manual_browser_task.py` — Manual Playwright walkthrough script for the products task.
- `manual_mcp_tools.py` — Manual MCP tool inspection/execution script.
- `manual_crew_mcp.py` — Manual crew using MCP adapter (reference).
- `bac_2.py` — Additional script/experiment file.
- `evals/datasets/dataset_inserter.py` — Inserts golden datasets (JSON/CSV) into Arize Phoenix.
- `evals/datasets/runner.py` — Runner that inserts configured datasets.
- `evals/experiments/runner.py` — Dynamic Phoenix experiment runner class.
- `evals/experiments/utils.py` — Shared experiment utilities: split/name/time formatting and runs JSON load/save helpers.
- `evals/experiments/runners/` — Per-task experiment runner scripts.
- `evals/experiments/runners/demo.py` — Example runner for the QA Playground dataset using the module-level crew.
- `evals/README.md` - Documentation for the LLM-as-Judge evaluation flow: file layout, how to run `evals/evaluators/runners/information_retrieval_eval.py`, parameters, resume behavior, JSON output shape, and how to add a new evaluator.
- `evals/evaluators/` - Evaluator package. `__init__.py` imports the shared `decision_llm` from `llm_providers` and `CORRECTNESS_PROMPT` from the templates package, defines the custom `correctness_evaluator` (`ClassificationEvaluator` with `choices={"incorrect": 0, "correct": 1}` and explanations enabled), the built-in `conciseness_evaluator` (`phoenix.evals.metrics.ConcisenessEvaluator`), and the `EVALUATORS` registry.
- `evals/evaluators/utils.py` - Shared evaluator helpers: `is_missing_output()` (None/empty/`"None"` detection).
- `evals/evaluators/templates/` - Prompt template modules, e.g. `correctness.py` exposing `CORRECTNESS_PROMPT`.
- `evals/experiments/loader.py` - Pure data-loading helpers and Phoenix querying for evaluation: `load_experiment_entries()`, `fetch_dataset_examples()`, `fetch_experiment_runs()`, `prepare_evaluation_rows()` (builds rows from an evaluator's input-field schema), `fetch_existing_evaluations()` (queries Phoenix for already-logged evaluations by name), `update_runs_file()` (writes per-evaluator summary counts and an `errors` list back into the runs JSON after every experiment), `get_column_value()`, `shorten_record()` and `get_value()`.
- `evals/evaluators/evaluator.py` - Thin orchestrator. `get_evaluator_config()` (looks an evaluator up in the registry), `judge_row()` (runs one evaluator over a prepared row), `evaluate_experiment()` (evaluates the first N experiments, reusing existing Phoenix evaluations and logging new ones) and `evaluate_experiments()` (runs several evaluators in sequence).
- `evals/evaluators/runners/` - Per-task evaluation runner scripts.
- `evals/evaluators/runners/information_retrieval_eval.py` - Runner that evaluates the Information Retrieval experiments with correctness/conciseness judges.
- `evals/visualizations/loader.py` - Loads a runs JSON (single object or list), sums `total_samples` across chunks, and aggregates each evaluator's label counts and `errors`.
- `evals/visualizations/chart.py` - Renders the dark dashboard bar chart from aggregated data (rounded card, grouped bars, legend, KPI tiles) and saves a PNG.
- `evals/visualizations/visualizer.py` - Orchestrator: `visualize_runs(runs_file)` derives names/counts from the JSON and writes `results/visualizations/<experiment>_bar_chart.png`.
- `evals/visualizations/runners/` - Per-experiment visualization runner scripts.
- `evals/visualizations/runners/information_retrieval_vis.py` - Runner that passes only the Information Retrieval runs JSON path.
- `evals/experiments/runners/information_retrieval_exp.py` — Runs information retrieval experiment with paraphrased navigation; split numbers passed in `main()` (e.g. `[1, 2, 3]`) are converted by `prepare_splits()` from `utils.py` into split names (`split1`, `split2`, `split3`), the experiment name is built by `build_experiment_name()`, and runs metadata is persisted with `load_runs()` / `save_runs()`.
- `manual_result_tool_calls.py` — Reads result.json and prints tool calls with sequence numbers.
- `event_listener.py` — Standalone CrewAI event listener script (`CustomEventListener`) that logs agent/task/tool execution events, stores completed outputs in `self.results` keyed by ID (`agent_id`, `task_id`, `tool_name`), and forwards structured event dicts (id, type, name, status, output, error) via the optional `on_event` callback.
- `evals/raw_eval_data/qa_playground.json` — Golden dataset (array of website/task entries).
- `evals/raw_eval_data/information_retrieval.csv` — Evaluation dataset (information retrieval).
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
- `docs/FRONTEND_PLAN.md` — Frontend-only plan and progress tracker.
