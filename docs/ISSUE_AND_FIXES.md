# Issues and Fixes

## Playwright MCP: Chromium distribution 'chrome' not found

### Issue
When running the Playwright MCP server, it failed with:
`Chromium distribution 'chrome' is not found at C:\Users\...\Google\Chrome\Application\chrome.exe`

### Cause
The Playwright MCP server tries to use the `chrome` browser installed on the machine
(under the path shown in the error), not a browser shipped with the MCP package itself.

### Fix
- Install Google Chrome on the desktop (standard installer). It gets installed at the
  path mentioned in the error (`C:\Users\<user>\AppData\Local\Google\Chrome\Application\chrome.exe`).
- Leave it as it is; then specifically mention the `chrome` browser in the Playwright
  MCP args so it launches the installed Google Chrome.

### Verification
- Google Chrome is installed at the expected path mentioned in the error.

## Phoenix dataset insertion: ModuleNotFoundError: No module named 'config'

### Issue
Running `python evals/phoenix_dataset.py` failed with `ModuleNotFoundError: No module named 'config'`.

### Cause
The script's working directory (evals/) was not on the import path for the `config` package.

### Fix
- Added `sys.path` setup in `evals/phoenix_dataset.py` to import from the project root.

### Verification
- `python evals/phoenix_dataset.py` can import `config.eval_config`.

## Phoenix dataset insertion: missing output key

### Issue
Running `python evals/phoenix_dataset.py` failed with `ValueError: examples must be a single
dictionary with required 'input' and 'output' keys...`.

### Cause
Phoenix `create_dataset` requires each example to include an `output` key.

### Fix
- Added `"output": {}` to each example in `evals/phoenix_dataset.py`.

### Verification
- `python evals/phoenix_dataset.py` runs successfully and prints dataset id/name/version_id.

## LM Studio: Request timed out (OpenAI API)

### Issue
`OpenAI API call failed: Failed to connect to OpenAI API: Request timed out.`

### Cause
LM Studio was restarted, which changed the backend IP address. The `.env` still pointed
`LM_STUDIO_BASE_URL` at the old IP (`http://169.254.11.190:1234/v1`), which was no longer
reachable, causing the connection timeout.

### Fix
- Updated `LM_STUDIO_BASE_URL` in `.env` to `http://localhost:1234/v1` (commenting out the
  stale IP-based URL), so it always resolves to the local LM Studio server regardless of
  IP changes.
- Added a 120s request timeout to the LLM in `config/llm_config.py`.

### Verification
- `http://localhost:1234/v1/models` responds successfully.
- LLM config loads with base URL `http://localhost:1234/v1`.

## Docker Desktop stuck at starting screen

### Issue
Docker Desktop was stuck on the starting screen.

### Cause / Steps
- Uninstalled the previous Docker and installed a newer version; then hit "virtualization is disabled in firmware".

### Fix
- Rebooted into BIOS (pressed the `Del` key repeatedly) -> Advanced mode -> Overclocking -> CPU Features -> enabled SVM (AMD virtualization).
- Saved & exited, rebooted; Docker Desktop started working.

### Verification
- Docker Desktop starts and runs normally.

## OpenRouter: NotFoundError (Stealth Crouton Alpha)

### Issue
`litellm.exceptions.NotFoundError: OpenrouterException - {"error":{"message":"Thank you for participating in the Stealth Crouton Alpha testing period...","code":404}}`

### Cause
The configured OpenRouter model (`openrouter/stealth/crouton-alpha`) was a free stealth/test model
that was retired after the testing period, so the provider returned 404.

### Fix
- Switched `OPENROUTER_MODEL` in `.env` to a different available OpenRouter free model
  (e.g. `openrouter/baidu/ernie-5.5-flash-preview:free`).

### Verification
- `.env` contains a currently available OpenRouter free model for `OPENROUTER_MODEL`.

## Experiment entry: experiment_id/dataset_id read with getattr on a dict

### Issue
The saved run metadata entry read `experiment_id` and `dataset_id` using
`getattr(exp, "experiment_id", None)` and `getattr(exp, "dataset_id", None)`.

### Cause
The experiment result (`exp`) is a dictionary, so attribute access via `getattr`
does not read its keys and would store `None`.

### Fix
- Changed the entry to use `exp.get("experiment_id")` and `exp.get("dataset_id")`
  in `evals/experiments/runners/information_retrieval_exp.py`.

### Verification
- The file compiles successfully with `python -m py_compile`.

## Agent mcps: StdioServerParameters passed instead of MCPServerStdio

### Issue
`python -m main` failed with a pydantic `ValidationError` for `Agent.mcps.0`,
saying the input was a `StdioServerParameters` instead of `MCPServerStdio`,
`MCPServerHTTP`, `MCPServerSSE`, or a string.

### Cause
`mcp_servers/playwright_mcp.py` defined `playwright_mcp_server` as an
`mcp.StdioServerParameters` instance. That type is accepted by
`MCPServerAdapter` but not by CrewAI's native `Agent.mcps` field, which
requires a crewai `MCPServerStdio` instance.

### Fix
- Added `playwright_mcp_server_params` (`StdioServerParameters`) for
  `MCPServerAdapter` consumers (`browser_automation_crew.py`, `bac_2.py`).
- Redefined `playwright_mcp_server` as a crewai `MCPServerStdio` built from
  those params, for `Agent.mcps` (`browser_automation_agent.py`,
  `implementation_agent.py`).

### Verification
- `.\venv\Scripts\python.exe -c "import main; print('IMPORT OK')"` succeeds.
- `.\venv\Scripts\python.exe -c "import agents.implementation_agent"` succeeds.

## Frontend result shows the full CrewOutput object

### Issue
The Streamlit Result section displayed the complete response object returned by
`crew.kickoff()` instead of only the agent's final answer string.

### Cause
`st.write(result)` was given the `CrewOutput` object, so Streamlit rendered the
object representation rather than the raw answer.

### Fix
- Changed the display to `st.write(str(result_holder["result"]))` in
  `frontend/app.py`; `CrewOutput.__str__` returns the raw agent output.

### Verification
- `.\venv\Scripts\python.exe -m py_compile frontend/app.py` succeeds.

## Frontend: Stop button could not be clicked while the agent was running

### Issue
Adding a Stop button that only renders during a run was not possible: the Run
handler polled the event queue in a `while` loop on the script thread, so
Streamlit could not process any widget click (including Stop) until the crew
finished.

### Cause
Streamlit runs the whole script top to bottom on every interaction. A blocking
polling loop keeps that script run busy, so no new interaction can be handled
and no widget can be clicked until the loop exits.

### Fix
- Made the run flow non-blocking: `start_run()` creates the crew, starts the
  worker thread, and stores the run state (crew, event queue, thread, collected
  events, result, error, finalized flag) in `st.session_state.run`, then the
  script reruns instead of waiting.
- Added `render_active_run()`, which wraps the live status in an
  `st.fragment(run_every=0.5)`. The fragment drains the event queue, renders the
  `st.status` container, and on completion appends the answer, closes the MCP
  adapter, clears the run state, and calls `st.rerun(scope="app")`.
- The bottom row now renders Run when `st.session_state.run is None` and Stop
  otherwise, so the two buttons occupy the same slot and never appear together.
- `stop_run()` is a best-effort abort: it closes the MCP adapter so the
  Playwright browser session ends, appends "Stopped by user.", clears the run
  state, and reruns. The worker thread may linger until its in-flight LLM call
  returns; its late result is discarded.
- Empty-task and agent-start failures now go through `st.session_state.notice`
  so the message is shown above the pinned input after the rerun.

### Verification
- `.\venv\Scripts\python.exe -m py_compile frontend/app.py` succeeds.
- Streamlit `AppTest` runs: idle state shows only Run; an active run shows only
  Stop; clicking Stop closes the crew, clears the run, and appends
  "Stopped by user."; a finished run appends the result and returns to Run; an
  empty task shows the "Please enter a task." warning without starting a run.

### Update (reverted)
The Stop button and subprocess backend were later removed at user request.
`frontend/app.py` now runs `BrowserAutomationCrew` in a background thread
again, only the Run button is shown, and `browser_automation_crew.py` returns
`None` on internal exceptions rather than re-raising. The per-message event
storage, markdown result rendering, error toaster, chat history, and JSON
persistence remain in place.

## Frontend: Agent returned `None` and CrewAI telemetry raised `UnicodeEncodeError`

### Issue
After switching to the subprocess backend, two problems appeared:
1. The final response in the UI was the literal string `"None"` when the crew
   returned `None`.
2. CrewAI telemetry printed warnings such as
   `Ephemeral trace sharing failed (UnicodeEncodeError)`.

### Cause
1. `frontend/run_crew_subprocess.py` emitted `{"result": None}` and the frontend
   rendered `str(None)`.
2. The subprocess ran with the default Windows console encoding, which CrewAI's
   trace upload path could not handle.

### Fix
1. Reverted to the original thread-based execution in `frontend/app.py`, removed
   `frontend/runner.py` and `frontend/run_crew_subprocess.py`, and restored
   `BrowserAutomationCrew.run()` to catch exceptions and return `None` instead
   of re-raising.
2. Set `PYTHONIOENCODING=utf-8` at the top of `frontend/app.py` so CrewAI
   telemetry can upload traces without disabling tracing. The user explicitly
   requested that tracing remain enabled and continue uploading traces.

### Verification
- `frontend/app.py` compiles and `AppTest` passes.
- Streamlit server starts on `localhost:8501` without startup errors.
- Sending two messages in the same chat keeps both user messages' execution
  steps visible in the persisted JSON.

## LLM-as-Judge: `DecisionModel` cannot run against LM Studio

### Issue
The correctness judge was requested as `ClassificationEvaluator` +
`DecisionModel(provider="openai", model=LM_STUDIO_MODEL)` pointing at LM Studio.
Constructing that decision model fails before any evaluation can run.

### Cause
- Phoenix's OpenAI decision adapter (`phoenix/evals/decision/adapters/openai`)
  calls `client.decisions.create(...)` and refuses to build the client unless
  the installed `openai` SDK has a `decisions` resource
  (`openai>=3.26.0`). The environment has `openai==2.54.0`, which has no
  `decisions` attribute, so `DecisionModel` raises `ImportError`.
- Even with a newer SDK, the Decisions API is a hosted OpenAI capability; LM
  Studio exposes only OpenAI-compatible chat/completions endpoints and has no
  `/v1/decisions` route.
- `DecisionModel` also returns no explanation, only a label and label
  probabilities.

### Fix
- Kept the `ClassificationEvaluator` + `choices={"incorrect": 0, "correct": 1}`
  pattern, but wired it to `LLM` (LM Studio) instead of `DecisionModel`.
- Moved the evaluator instance into `evals/evaluators/__init__.py` as
  `correctness_evaluator`, with the prompt imported from
  `evals/evaluators/templates/correctness.py` and the decision LLM provided by
  `llm_providers/decision_llm_provider.py`; `evals/evaluators/evaluator.py`
  imports `EVALUATORS` and no longer builds its own judge or parses JSON
  responses.

### Verification
- `llm_providers/decision_llm_provider.py`, `evals/evaluators/__init__.py` and `evals/evaluators/evaluator.py` compile.
- Importing the modules builds the evaluator without contacting LM Studio;
  `describe()` reports name `correctness`, kind `llm`, labels
  `["incorrect", "correct"]`, scores `{"incorrect": 0, "correct": 1}` and the
  three prompt inputs.
- A mocked evaluator confirmed `judge_correctness()` maps a `Score` to
  label/score/explanation and turns exceptions into an error entry.

## Evaluation: Prompt text and helpers mixed into `evals/evaluators/__init__.py`

### Issue
- The correctness prompt was embedded as a Python string constant in
  `evals/evaluators/__init__.py`, so prompts could not be edited without
  touching code.
- `get_evaluator_config()` and `judge_row()` also lived in `__init__.py` even
  though they are orchestration helpers rather than evaluator definitions.

### Cause
- The evaluator package started as a single file and grew without separating
  prompts from code and helpers from definitions.

### Fix
- Added `evals/evaluators/templates/` and moved the correctness prompt into
  `evals/evaluators/templates/correctness.py` as `CORRECTNESS_PROMPT`.
- `evals/evaluators/__init__.py` now imports the prompt with
  `from evals.evaluators.templates.correctness import CORRECTNESS_PROMPT`.
- Moved `get_evaluator_config()` and `judge_row()` into
  `evals/evaluators/evaluator.py`, next to `evaluate_experiment()` and
  `evaluate_experiments()`.
- `__init__.py` now only holds the evaluator instances and the `EVALUATORS`
  registry.

### Verification
- `py_compile` passes for all evaluator modules.
- No evaluator module redefines `get_evaluator_config()` or `judge_row()`.
- All Python lines in the evaluator modules stay within 88 characters.
