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

## Experiments: every experiment name appended into one runs JSON

### Issue
All information retrieval experiments were saved into a single file,
`evals/results/Information_Retrieval_runs.json`. Running the experiment again with
a different split selection, or with the `"Conciseness Tool Added"` suffix, appended the
new result next to the old ones, so one JSON held unrelated experiments and there
was no way to tell which file belonged to which run.

### Cause
`evals/experiments/runners/information_retrieval_exp.py` built the runs path at
module import time from the dataset name only:

    EXPERIMENT_RUNS_FILE = build_runs_file_path(DATASET_B_NAME)

`build_runs_file_path()` also only used the dataset name, so every experiment name
resolved to the same `Information_Retrieval_runs.json` path regardless of splits or
suffix.

### Fix
- `build_runs_file_path()` in `evals/experiments/utils.py` now takes an experiment
  name and returns `evals/results/<experiment_name>_runs.json` with spaces replaced
  by underscores.
- `information_retrieval_exp.py` no longer builds the path at import time. `main()`
  builds it with `build_runs_file_path(experiment_name)` after the split label and
  the `"Conciseness Tool Added"` suffix are applied, then uses it for `load_runs()` and
  `save_runs()`.
- Re-running the same experiment name still appends to the same file, preserving
  per-attempt history.
- The existing `Information_Retrieval_runs.json` was left untouched as legacy data,
  and the evaluator/visualizer runners were intentionally left pointing at it for
  now.

### Verification
- `py_compile` passes for `evals/experiments/utils.py` and
  `evals/experiments/runners/information_retrieval_exp.py`.
- Paths generated for sample names:
  - `Information Retrieval (split1, split2, split3)` ->
    `Information_Retrieval_(split1,_split2,_split3)_runs.json`
  - `Information Retrieval (split4, split5)` ->
    `Information_Retrieval_(split4,_split5)_runs.json`
  - `Information Retrieval (split1, split2, split3) - Conciseness Tool Added` ->
    `Information_Retrieval_(split1,_split2,_split3)_-_Conciseness_Tool_Added_runs.json`
- `information_retrieval_exp` no longer exposes `EXPERIMENT_RUNS_FILE`.

### Migration of existing data
- Split the existing `evals/results/Information_Retrieval_runs.json` (12 entries)
  into per-experiment files using `build_runs_file_path()` and `save_runs()`, with
  no experiment re-run: five single-entry files for the split runs plus two files
  for the `- Conciseness Tool Added` runs (5 entries and 2 entries).
- Verified that all 12 entries compare equal to the originals and that every file
  contains only entries whose `experiment_name` matches its filename.
- Kept the combined JSON as the aggregate source for the existing
  `docs/EVALUATION_REPORT.md` chart (100 samples across five runs), because
  `visualize_runs()` reads a single file and the per-experiment files now hold one
  run each.

## Experiments: runs congested in one flat results folder

### Issue
After splitting the runs JSON per experiment name, every chunk file still landed
directly in `evals/results/`. With multiple split chunks and experiment variants the
folder became hard to read, and there was no grouping by dataset or by experiment
variant.

### Cause
`build_runs_file_path()` produced a flat path, `evals/results/<experiment_name>_runs.json`,
with no dataset or variant folder.

### Fix
- New layout: `evals/results/<dataset>/<experiment group>/(<split label>)_runs.json`.
- Added `build_split_label()` (returns `"split1, split2"`, or `COMPLETE_DATA_LABEL`
  when no splits are given) and `build_experiment_group_name()` (dataset name plus
  suffix) to `evals/experiments/utils.py`.
- `build_experiment_name()` now takes an optional `suffix`, and the information
  retrieval runner passes `EXPERIMENT_SUFFIX = " - Conciseness Tool Added"` instead of
  concatenating the string inline.
- Moved the existing files without re-running any experiment:
  - `(split1)_runs.json`, `(split2,_split3)_runs.json`,
    `(split4,_split5,_split6)_runs.json`, `(split7,_split8)_runs.json`,
    `(split9,_split10)_runs.json` and `Information_Retrieval_runs.json` into
    `evals/results/Information Retrieval/Information Retrieval/`
  - `(split1)_runs.json` and `(split1,_split2)_runs.json` into
    `evals/results/Information Retrieval/Information Retrieval - Conciseness Tool Added/`
- Moved `information_retrieval_bar_chart.png` next to the aggregate JSON in the
  variant's `visualizations` folder.
- Updated the evaluator runner, the visualizer runner and the
  `docs/EVALUATION_REPORT.md` image path to the new locations.

### Verification
- `py_compile` passes for the utilities, the experiment runner and both readers.
- Resolved paths for the existing chunks all exist with the expected entry counts
  (1 each for the five plain chunks, 5 and 2 for the conciseness chunks), and the
  aggregate still loads 12 entries.
- `python evals/visualizations/runners/information_retrieval_vis.py` reads the moved
  aggregate and writes the chart to
  `evals/results/Information Retrieval/Information Retrieval/visualizations/`.

### Naming refinement
- Chunk files still ended with `_runs` and carried parentheses and commas, and folder
  names still contained spaces and a hyphen.
- Added `slugify_name()` to `evals/experiments/utils.py`; `build_runs_file_path()`
  now slugifies the dataset, the experiment group and the split label, so every path
  part uses only letters, digits and underscores.
- Renamed folders: `Information Retrieval` -> `Information_Retrieval`,
  `Information Retrieval - Conciseness Tool Added` -> `Information_Retrieval_Conciseness_Tool_Added`.
- Renamed chunk files: `(split1)_runs.json` -> `split1.json`,
  `(split2,_split3)_runs.json` -> `split2_split3.json`,
  `(split4,_split5,_split6)_runs.json` -> `split4_split5_split6.json`,
  `(split7,_split8)_runs.json` -> `split7_split8.json`,
  `(split9,_split10)_runs.json` -> `split9_split10.json`,
  plus `split1.json` and `split1_split2.json` in the conciseness folder.
- Renamed the aggregate: `Information_Retrieval_runs.json` -> `Information_Retrieval.json`.
- Updated the evaluator runner, the visualizer runner, the report image path,
  `evals/README.md` and `docs/EVALUATION_TABLE_DRAFT.md` to the new names.

### Verification
- All seven chunk paths resolve with the expected entry counts (1 each for the five
  plain chunks, 5 and 2 for the conciseness chunks) and the aggregate loads 12 entries.
- `python evals/visualizations/runners/information_retrieval_vis.py` regenerates the
  chart at `evals/results/Information_Retrieval/Information_Retrieval/visualizations/`.

### Re-running an already used split
- Running the experiment again with a split that already has results in the same
  experiment variant silently mixed old and new data and corrupted the aggregate.
- Added `build_results_root()`, `build_experiment_group_dir()` and
  `build_aggregate_runs_file_path()` to `evals/experiments/utils.py`, plus
  `find_split_conflicts()` which scans the variant folder, reads the `splits` field of
  every chunk entry, skips the aggregate `<dataset>.json`, and returns the files whose
  splits overlap the requested ones.
- `information_retrieval_exp.py` calls the check before the experiment starts and
  `confirm_split_overwrite()` prints every conflicting JSON's complete path with its
  existing and overlapping splits, so the file can be opened and evaluated first.
- The prompt offers exactly two options: `O` (`OVERWRITE_OPTION`) deletes the
  conflicting JSON files and continues, `S` (`STOP_OPTION`) cancels before kickoff;
  any other input is rejected with a re-prompt and `EOFError` is treated as stop.
- Deleting a conflicting file removes every entry it holds, including splits that are
  not being re-run; the aggregate is never touched, so partial overlaps remain the
  user's responsibility.
- `save_runs()` now creates missing folders with `os.makedirs(..., exist_ok=True)`,
  otherwise the first run of a new split set failed with `FileNotFoundError`.

### Verification
- Conflict detection was checked against the existing results tree: `split1`,
  `split3`, `split3 + split4`, and the conciseness `split1` / `split2` cases all report
  the expected files, and the aggregate is excluded.
- `O`, `S`, invalid input followed by `O`, and `EOFError` were exercised through a
  stubbed `input()`.
- A temporary results tree confirmed that folders are created automatically, the
  conflicting chunk is deleted, and the aggregate keeps its entries.

### Chart overwriting when several JSONs share a folder
- The chart name was derived from `dataset_name`, so the aggregate and every chunk in
  the same folder all resolved to `information_retrieval_bar_chart.png` and overwrote
  each other.
- `evals/visualizations/loader.py` now names the chart after the runs JSON file stem
  through `sanitize_file_stem()` (letters, digits and underscores, case preserved), and
  `build_output_path(runs_file)` no longer needs the experiment name.
- The chart is still written to the `visualizations/` folder next to the JSON file, so
  any file can be visualized from any location.
- Verified in one temporary folder: `split1.json` -> `split1_bar_chart.png`,
  `split2_split3.json` -> `split2_split3_bar_chart.png` and
  `my chunk-v2.json` -> `my_chunk_v2_bar_chart.png` all coexist.
- Regenerated the aggregate chart as `Information_Retrieval_bar_chart.png`, removed the
  old lowercase file, and updated the report image path plus the doc references.
- Note: a runs JSON must already contain `evaluation` data and `total_samples`, so a
  freshly executed chunk has to be evaluated before it can be charted.


### Chunk-wise / folder-based evaluation

- The evaluation flow was still tied to the old single aggregate file
  (`evals/results/Information_Retrieval/Information_Retrieval/Information_Retrieval.json`)
  and hardcoded evaluators, so the added conciseness experiment could not be
  evaluated without editing runner code.
- Added `evals/evaluators/utils.py`: `resolve_runs_files()` (folder / file /
  list source) and `is_aggregate_runs_file()` (skips `<dataset>.json` inside a
  folder).
- Added `evals/evaluators/evaluator.py`: `evaluate_runs(runs_source,
  evaluator_names, count=None)` walks the resolved files and evaluates each of
  them, reusing `evaluate_experiments()`.
- `load_experiment_entries()` now accepts `count=None` (evaluate every entry).
- Evaluation runners now mirror the results tree: `evals/evaluators/runners/
  Information_Retrieval/Information_Retrieval/information_retrieval_eval.py`
  (correctness over the `Information_Retrieval` chunks) and
  `evals/evaluators/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_eval.py`
  (the three code-based `conciseness_tool_*` evaluators over the
  `Information_Retrieval_Conciseness_Tool_Added` chunks).

### Verification

- Folder source resolves to the five plain chunks for
  `Information_Retrieval` and the `split1_split2.json` chunk for the conciseness
  folder; the aggregate is skipped; a missing path raises `FileNotFoundError`.
- `evaluate_runs()` over a temporary two-file folder evaluated both files with
  the three tool evaluators and wrote the `evaluation` blocks back correctly;
  `count=1` evaluated one entry per file.

### Visualization source and saved charts

- The visualization now follows the same source pattern as the evaluation:
  `visualize_runs(runs_source)` resolves a folder / file / list source via the
  shared `resolve_runs_files()`, and returns one output path per evaluated JSON.
- Visualization runners moved into mirrored folders:
  `evals/visualizations/runners/Information_Retrieval/Information_Retrieval/`
  (`information_retrieval_vis.py`) and
  `evals/visualizations/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/`
  (`information_retrieval_conciseness_tool_vis.py`), both accepting a folder or a list
  of JSON paths.
- Each chart is written to the evaluated JSON's own `visualizations/` folder as
  `<runs file stem>_bar_chart.png` (folder source + per-file naming => one chart
  per chunk, no overwriting), then the folder source or list is expanded again
  for the next run.

## Experiment naming: "Consciousness" corrected to "Conciseness"

### Issue
The experiment variant folders, runner paths and stored experiment names used the
word `Consciousness` (`Information_Retrieval_Consciousness_Tool_Added`,
`Information_Retrieval_Consciousness_Agent_Added`, `" - Consciousness Tool Added"`,
`" - Consciousness Agent Added"`). This was a dictation mistake; the intended word
is `Conciseness`.

### Cause
The experiment suffix and the folder/file names derived from it were written with
the wrong word.

### Fix
- Renamed the experiment folders to `Information_Retrieval_Conciseness_Tool_Added`
  and `Information_Retrieval_Conciseness_Agent_Added` under
  `evals/evaluators/runners/`, `evals/visualizations/runners/` and
  `evals/results/Information_Retrieval/`.
- Updated the `RUNS_PATH` / `RUNS_SOURCE` constants and the `# Run command` headers
  in the evaluation and visualization runners.
- Updated `EXPERIMENT_SUFFIX` in `evals/experiments/runners/information_retrieval_exp.py`
  to `" - Conciseness Tool Added"` (commented) and `" - Conciseness Agent Added"`
  (active).
- Updated the stored `experiment_name` values in the chunk and aggregate results JSONs.
- Updated the docs and README (`docs/CODEMAP.md`, `docs/PLAN.md`,
  `docs/PROJECT_BREAKDOWN.md`, `docs/ISSUE_AND_FIXES.md`, `evals/README.md`).

### Verification
- No folder or file name in the repository contains `Consciousness`/`consciousness`.
- All results JSONs still parse and report the `... - Conciseness ...` experiment names.
- The edited experiment, evaluator and visualization runners compile.

## Interrupted experiment re-ran completed samples instead of resuming

### Issue
A long Information Retrieval run (splits 5-10) was interrupted with 40 of 60
samples completed. Running the experiment command again created a brand new
Phoenix experiment and re-ran the samples that had already finished, wasting
time and duplicating traces.

### Cause
The runner had no persisted link between a local split chunk and the Phoenix
experiment it created. The experiment ID was only printed after the run
finished, and the next invocation always called Phoenix's experiment creation
path again, which starts from zero.

### Fix
- Added `evals/experiments/progress.py` to persist an in-progress record at
  `evals/results/<dataset>/<experiment group>/in_progress/<split label>.json`
  with the experiment name, split list, `started_at`, total samples and the
  IDs of experiments that already existed.
- Added `ExperimentIdWatcher`, a background thread that polls Phoenix and stores
  the new experiment ID in the record as soon as it appears, so an interrupted
  run still has its ID. `known_experiment_ids` disambiguates reused experiment
  names.
- Added `ExperimentRunner.resume()`, which calls Phoenix's native
  `resume_experiment(experiment_id=...)`: only the missing or failed
  `(example, repetition)` pairs of the same experiment are re-run.
- Added the shared `evals/experiments/experiment_flow.py` `run_experiment()`
  flow, used by the plain, Conciseness Tool and Conciseness Agent runners. On
  startup it offers `R` (resume), `O` (overwrite: delete the record and fall
  through to the existing split-conflict flow) or `S` (stop).
- Added `evals/experiments/recover_experiment.py` to adopt an experiment that
  started before tracking existed: it lists the dataset experiments, writes the
  matching record for the chosen one, and prints the runner to execute.
- Ignored transient records with `evals/results/**/in_progress/` in `.gitignore`.

### Verification
- All experiment modules compile, and all three runners import the shared flow.
- A live Phoenix probe listed 22 dataset experiments, resolved the interrupted
  experiment `RXhwZXJpbWVudDozMw==` (40 / 60 completed, 20 missing), and the
  `/v1/experiments/{id}/incomplete-runs` endpoint returned `200`.
- Progress records save, load, update and clear correctly; experiment lookup by
  name/time and by known IDs picks the right experiment when names repeat.
- `find_split_conflicts()` ignores the `in_progress/` folder, so a resumable run
  is not mistaken for an already-finished split.

## Interrupted experiments were finalized as complete

### Issue
After an experiment was stopped partway through, the chunk runs JSON was still
written at `evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Agent_Added/split5_split6_split7_split8_split9_split10.json`
with `failed_samples: 0`, `total_samples: 60` and a `time_taken`, and the
`in_progress` record was removed, even though Phoenix had only completed
`42 / 60` samples. A partial run therefore looked finished and could no longer
be resumed.

### Cause
- Phoenix's `SyncExecutor` installs a SIGINT handler. On `Ctrl+C` it sets a
  terminate flag and returns early instead of raising, so `runner.run()` returned
  normally with a partially filled experiment.
- `run_experiment()` assumed that a normal return meant success and immediately
  called `_save_runs_entry()` and `clear_progress_record()`.
- A crew that swallowed an LLM or browser error and returned `None` was stored
  as a successful run with an empty `agent_output`, so Phoenix also could not
  distinguish a real completion from a failed sample.

### Fix
- Added `_get_experiment_status()` and `_ensure_experiment_finished()` in
  `evals/experiments/experiment_flow.py`. After a new run or a native resume,
  the flow asks Phoenix for `successful_run_count`, `failed_run_count` and
  `missing_run_count`.
- The chunk runs JSON is written and the `in_progress` record is cleared **only**
  when Phoenix reports every expected sample as successful
  (`completed >= expected`, `failed == 0`, `missing == 0`) and no sample failed
  locally. Otherwise the record is kept, no runs JSON is written, the crew is
  closed and the process exits with status `1`, telling the user to run the same
  command again and choose `R`.
- The resume path runs the same guard, so a resume that is interrupted again
  stays resumable.
- Kept the empty-output/failed-sample detection: `wrapped_task()` re-raises task
  exceptions and treats an empty/`"None"` `agent_output` as a failure, so Phoenix
  records a failed run, retries it, and the counts stay accurate. Failed examples
  are tracked by example ID for the runs metadata.
- Removed the unused `build_failure_output` parameter from `run_experiment()` and
  the Conciseness Tool runner.

### Revoked workarounds
The temporary LLM connection-error workarounds were rolled back after the real
cause was found:
- `config/llm_config.py` uses the original `LM_STUDIO_BASE_URL` default
  (`http://localhost:1234/v1`) and no longer defines `LLM_MAX_RETRIES`;
  `LLM_TIMEOUT` is back to the working-copy value `3000`.
- `llm_providers/llm_provider.py` no longer passes `max_retries`.
- `.env` and `.env.example` use `http://localhost:1234/v1` again.
- Removed the `ensure_utf8_output()` helper from `evals/experiments/utils.py` and
  its calls in `runner.py`, `experiment_flow.py` and `recover_experiment.py`.
- No Phoenix database repair was performed.

### Verification
- All experiment modules compile, and all three runners import the shared flow.
- `_get_experiment_status()` reports experiment `RXhwZXJpbWVudDozMw==` as
  `42 / 60 completed, 0 failed, 18 missing, is_complete=False`.
- Calling `_ensure_experiment_finished()` for that experiment prints the
  incomplete status, exits with code `1`, and leaves the restored
  `in_progress/split5_split6_split7_split8_split9_split10.json` in place.
- A disposable end-to-end probe ran a failing task over `split1` in a temporary
  results directory: Phoenix reported `0 / 10 completed, 10 failed, 0 missing`,
  the flow exited with code `1`, the `in_progress` record was kept, no runs JSON
  was written, and the probe experiment was deleted afterwards.
- `_is_empty_output()` returns `True` for `None`, `""` and `"None"`, and `False`
  for a real answer; `_get_example_id()` works with a Phoenix `ExampleProxy`.

### Follow-up
Two pre-existing successful runs still store an empty `agent_output` (runs
`279` / `280`, dataset examples `285` / `286`, both in `split9`). Native resume
will not re-run them because Phoenix counts them as successful. The completion
guard now counts them as completed, so experiment `RXhwZXJpbWVudDozMw==` needs a
separate decision for those two samples. No database repair is applied
automatically.

## Visualization produced one chart per JSON instead of a collective chart

### Issue
Passing the whole experiment folder (or multiple JSON files) to the visualization
runner produced a separate bar chart for every chunk JSON, instead of one
collective chart for the whole experiment. The user only wanted per-file charts
when a single JSON is named explicitly.

### Cause
`evals/visualizations/visualizer.py` looped over every resolved runs JSON and
called `draw_chart()` once per file, always writing
`<runs file folder>/visualizations/<runs file stem>_bar_chart.png`.

### Fix
- Added `load_combined_visualization_data()` and `build_combined_output_path()`
  in `evals/visualizations/loader.py`, plus a shared
  `build_visualization_data()` so single-file and combined aggregation use the
  same validation.
- `visualize_runs()` now returns exactly one chart:
  - A single JSON file produces a chart for only that file
    (`<file stem>_bar_chart.png`).
  - A folder, or a list of two or more JSON files, produces one collective chart
    at `<folder>/visualizations/<folder name>_bar_chart.png`, aggregating every
    entry from every resolved file (a folder source still skips the aggregate
    `<dataset>.json`).
- The change lives in the shared visualizer, so it applies to every experiment
  runner (plain Information Retrieval, Conciseness Tool Added, Conciseness Agent
  Added).
- Regenerated the charts: the chunk-level agent charts were removed and replaced
  with `Information_Retrieval_Conciseness_Agent_Added_bar_chart.png`; the Tool
  and plain experiment folders now also hold one collective chart each.

### Verification
- A temporary folder with two chunk JSONs passed all checks: a single file
  produced `a_bar_chart.png`, two files produced one `ExperimentA_bar_chart.png`,
  the folder produced the same single collective chart, and a folder with one
  file produced `ExperimentB_bar_chart.png`.
- The real Conciseness Agent Added folder produced one chart over `100` test
  cases (`88` correct / `10` incorrect / `2` errors; `95` concise / `1` verbose /
  `4` errors).
- All visualization and runner modules import and run without errors.

## Chart legend placement and bar headroom

### Issue
The chart legend sat inside the plot at the upper right as a vertical list, with a
bold white dataset name as its title. It occupied plot space, did not start from
the left, and made the bars look shorter than necessary.

### Fix
- `evals/visualizations/chart.py` now draws the legend above the plot, left
  aligned at the same x as the header.
- Legend entries are horizontal (colour box + evaluator name) and are packed up
  to four per row; extra evaluators wrap to following rows
  (`MAX_LEGEND_COLUMNS = 4`, `LEGEND_ROW_HEIGHT = 0.04`).
- The bold dataset-name legend title was removed; the dataset name still appears
  in the subtitle.
- The y-axis headroom was reduced from `total * 1.3` to `total * 1.18`, so bars
  are taller while value labels still fit.

### Verification
- Regenerated all three charts; the agent chart shows a left-aligned horizontal
  `Correctness` / `Conciseness` legend with no title.
- A synthetic six-evaluator chart wrapped the legend as 4 entries on the first
  row and 2 on the second, starting from the left.
- `evals/visualizations/chart.py` compiles and all three visualization runners
  regenerated their charts.

## Chart level and evaluator names were congested and not customizable

### Issue
In the Conciseness Tool Added chart the x-axis levels (for example
`Called` / `Not called` / `Errors` and `Called Once` / `Called Multiple`) were
long enough to overlap each other, and the evaluator headings
(`CONCISENESS TOOL CALLED`, `CONCISENESS TOOL CALL COUNT`,
`CONCISENESS TOOL IS LAST`) were also longer than needed. There was no way to
rename either without editing the renderer.

### Fix
- `evals/visualizations/chart.py` added `resolve_label()` and
  `resolve_evaluator_name()`, both driven by an optional `label_names` mapping:
  - flat `{stored_label: display_label}` applies a level name to every evaluator;
  - nested `{evaluator_name: {stored_label: display_label}}` overrides a level
    name for one evaluator (takes precedence over the flat entry);
  - the reserved `"evaluator_names": {evaluator_name: display_name}` entry
    renames an evaluator, feeding both the legend entries and the group headings.
- `build_groups(data, label_names)` and `draw_tiles(fig, data, groups,
  label_names)` use the resolved names, so ticks, tiles, legend and headings all
  stay consistent.
- `visualize_runs(runs_source, label_names=None)` forwards the mapping, so the
  option works for every experiment runner and every chart mode.
- When `label_names` is omitted or a key is missing, the previous
  `pretty_label()` output is used, so existing charts are unchanged.
- Added a dummy `LABEL_NAMES` dictionary to
  `evals/visualizations/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_vis.py`
  covering the three evaluator names and their levels.

### Verification
- The Tool Added chart now shows the custom legend/headings `Tool Called`,
  `Call Count`, `Is Last` and the custom ticks/tiles `Called`, `Not called`,
  `0`, `1`, `2+`, `Last`, `Not last`, `Never`.
- The Agent and plain Information Retrieval charts still render their default
  `Correctness` / `Conciseness` names, confirming the no-dictionary fallback.
- `chart.py`, `visualizer.py` and all three visualization runners compile, and
  all three charts were regenerated successfully.

## Chart x-axis labels overlapped and headings sat too close

### Issue
With longer level names the x-axis labels ran into each other (for example
`Called`, `Not called` and `Errors` touched), and the group heading underline
was close enough that a two-line label could collide with it.

### Fix
- `evals/visualizations/chart.py` now measures each tick label with
  `TextPath` (`text_width_px()`, cached) and compares it with the label's slot
  width, derived from the axes width, x range and the nearest neighbour spacing.
- A label that does not fit is split onto two balanced lines by `wrap_label()`
  / `wrap_tick_labels()`: the split point that minimises the wider line is
  chosen, preferring spaces; single long words are split at the most even
  character position.
- Layout room was added: the figure is now `11 x 7.2` inches (was `10 x 6.8`),
  the axes bottom moved to `0.20` with height `0.53`, the x tick padding is `8`,
  and the group heading underline/title moved to `-0.175` / `-0.21` axes units.
- Behaviour without custom labels is unchanged apart from the improved spacing.

### Verification
- Tool Added chart: `Not called` wraps to `Not` / `called`, every tick keeps its
  own slot, and the group headings clear the wrapped labels.
- Agent and plain Information Retrieval charts still show one-line
  `Correct` / `Incorrect` / `Errors` / `Concise` / `Verbose` / `Errors` labels.
- A synthetic chart with labels such as `Called Multiple Times` and
  `Not Called At All` confirmed the two-line cap and balanced splitting.
- `chart.py` compiles and all three charts regenerated successfully.

## Top percentage tiles always highlighted the first label

### Issue
Each top tile showed a big percentage plus one level name, but the level was
always the first alphabetically sorted label of that evaluator. There was no way
to choose which level the tile should highlight, so a tile could show `0%` for a
label the user did not care about.

### Fix
- `evals/visualizations/chart.py` added `select_tile_label(evaluator,
  label_names)`, which returns the stored label and count used by a tile.
- A new reserved entry in the same `label_names` dictionary selects the level:
  `"tile_labels": {evaluator_name: stored_label}`. The value may be the stored
  label (`not_called`) or its resolved display label (`Not called`).
- `draw_tiles()` renders the selected level's count and display name; the
  percentage is computed from that level, so the number always matches the
  caption.
- Without `tile_labels` (or for evaluators not listed) the first sorted label is
  still used, so existing charts are unchanged. An unknown label raises a clear
  `ValueError` listing the valid stored labels.
- The option composes with the existing label/evaluator mappings, and the
  runner comment block documents the new key.

### Verification
- On the Tool Added data, selecting `not_called` / `called_once` / `not_last`
  produced `92% Not Called`, `8% Called Once` and `5% Not Last`, while the
  default selection stayed `8%`, `0%`, `2%`.
- The real Tool, Agent and plain Information Retrieval charts were regenerated;
  none of the runners set `tile_labels`, so their tiles are unchanged.
- `chart.py` and `visualizer.py` compile.

## Top-left title and subtitle were fixed text

### Issue
The header above the chart always read `Browser agent evaluation` with a
subtitle of `<experiment> � <total> test cases`. There was no way to rename
either line when the chart was reused for a different experiment.

### Fix
- `evals/visualizations/chart.py` added `resolve_header(data, label_names)` and
  `replace_header_tokens()`, driven by a new reserved entry in `label_names`:
  `"header": {"title": ..., "subtitle": ...}`.
- Either line can be overridden independently. Both accept `{experiment}` and
  `{total}` placeholders (for example
  `"{experiment} � {total} runs"`), and plain text is shown as-is.
- `draw_header()` now receives the resolved title and subtitle instead of the
  raw experiment name and total.
- Without the `header` entry the previous `Browser agent evaluation` title and
  `<experiment> � <total> test cases` subtitle are used, so existing charts are
  unchanged.
- The runner comment block documents the new key next to `evaluator_names` and
  `tile_labels`.

### Verification
- A probe with `title = "Conciseness Tool Evaluation"` and
  `subtitle = "{experiment} � {total} runs"` rendered exactly those lines on the
  Tool Added chart.
- The default header still resolves to `Browser agent evaluation` /
  `Information Retrieval � 40 test cases` when no override is passed.
- `chart.py` and `visualizer.py` compile, and the real charts regenerate.

## Top area overlapped and spacing was uneven

### Issue
When a custom title/subtitle or level name was supplied, the top area could
overlap: the subtitle could run into the title, long tile captions could run into
the next tile, and the space between the header/tile block and the legend looked
irregular.

### Fix
- `evals/visualizations/chart.py` now wraps the header text (`wrap_text`, greedy
  line fill: words stay on the first line while they fit, the rest go to the next
  line) and anchors the title at the top with the subtitle placed directly below
  it, so the two never collide.
- Tile captions are wrapped into at most two lines (`wrap_text`) and each tile
  is centered in an equal column (`TILE_LEFT` / `TILE_RIGHT`, column padding),
  with the coloured dot placed before the caption.
- The legend and the axes top are now derived from the actual header/tile block
  height (`build_header_layout`, `build_tile_layout`, `LEGEND_GAP`,
  `LEGEND_AXES_GAP`) so the top space adapts instead of leaving odd gaps.
- The chart figure is now `11 x 7.6` inches and the axes occupy from `AXES_BOTTOM`
  upward, keeping bars tall without crowding the top area.

### Verification
- The regenerated Conciseness Tool Added chart renders the title
  `Conciseness Tool Evaluation`, subtitle `Information Retrieval � 40 runs`,
  tiles `8% / 8% / 2%`, and no overlap between any of them.
- All visualisation modules compile and the real charts regenerate.

## Tool selection judge: `available_tools` cannot be recovered from Phoenix traces

### Issue
The Phoenix `ToolSelectionEvaluator` needs the tool list the agent was given, but
no run output, runs JSON or dataset field stores it.

### Cause
`task()` only records `agent_output`, `tool_calls_sequence` and `token_usage`.
The CrewAI instrumentor writes the tool schema to `llm.tools` on LLM spans, but
experiment projects only ingested the root `Task: task` CHAIN span (verified:
zero LLM/TOOL spans across every `Experiment-*` project), so historical runs
have no schema to read back. Importing `agents/browser_automation_agent` to read
`.tools` at evaluation time was rejected because `MCPServerAdapter.__init__`
starts an `npx @playwright/mcp` server on import.

### Fix
- `evals/evaluators/runners/dump_available_tools.py` builds the same tool list
  the agent receives (`FileReadTool`, `prompt_user_input` and the Playwright MCP
  tools) inside a `MCPServerAdapter` context manager and writes it to
  `config/evals/evaluators/available_tools.txt`.
- `evals/evaluators/tool_selection.py::get_available_tools()` reads that
  snapshot, so evaluation never spawns an MCP server.
- The snapshot is refreshed by re-running the generator when the agent's tools
  change.

### Verification
- The generator reports 27 tools and writes a 4.2 KB snapshot.
- `[judge_row] incorrect | score=0.0` on a real split1 run, with a coherent
  explanation, so the judge receives a usable `available_tools` value.

## Tool selection judge: snapshot tool names did not match the run's tool calls

### Issue
The first snapshot listed `Read a file's content`, while `tool_calls_sequence`
recorded `read_a_files_content`. The judge treats a name that is absent from
`available_tools` as a hallucinated tool, so every file read would have been
scored as an incorrect selection.

### Cause
CrewAI exposes the display name on `BaseTool.name` and sends a sanitized name to
the model (`crewai.utilities.string_utils.sanitize_tool_name`).

### Fix
- `dump_available_tools.py` renders each tool through `sanitize_tool_name()`, so
  the snapshot uses the exact names the model sees.

### Verification
- All tool names used by the split1 runs (`browser_navigate`, `browser_click`,
  `browser_find`, `browser_snapshot`, `browser_run_code_unsafe`,
  `read_a_files_content`) are present in the regenerated snapshot.
