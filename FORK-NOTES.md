# Fork notes — getting it running as our prototype

Local fork of `browser-use/browser-use` at `1.0.10`, kept as the working engine.
Nothing here is upstream-facing yet; this file is the setup record so a fresh
machine takes minutes instead of an afternoon.

## Setup (macOS)

```
git clone https://github.com/ares-technology888/browser-use.git ares-bu-proto
cd ares-bu-proto
uv python install 3.12
uv sync
uv pip install -e .        # REQUIRED: the REPL worker spawns a bare `python -m
                           # browser_use.repl.worker` from a temp workspace, so a
                           # source checkout needs the package importable from anywhere
```

`.env` (gitignored): `OPENAI_API_KEY`, `OPENAI_BASE_URL=https://openrouter.ai/api/v1`,
`ANONYMIZED_TELEMETRY=false`, `BROWSER_USE_LOGGING_LEVEL=warning`.

Running the console script directly needs `PYTHONPATH=.`; `uv run` was flaky
across calls, so prefer `.venv/bin/python`.

## Traps found the hard way

- **`uv pip install -e .` is silently inert here, and the cause is the dot.** This
  Python skips every `.pth` in site-packages when a path component starts with a
  dot — `.venv` does. `python -v` shows it as `Skipping hidden .pth file`, the
  `_editable_impl_browser_use.pth` uv writes never loads, and the symptom is
  `No module named 'browser_use'` from anywhere but the repo root. Fix used:
  `export PYTHONPATH=/Users/TJ/Desktop/ares-bu-proto` in the launching shell (the
  REPL worker inherits it). The proper fix is a venv not named `.venv`.
- **Without an importable package every run dies** at step 1: `REPL worker failed
  to start` / `No module named 'browser_use'`. The worker log is under the run's
  workspace at `.browser-use/worker.log`.
- **`max_steps` is not an `Agent()` argument** — it belongs to `run()`/`run_sync()`.
  The error names the right place.
- **The CLI is not a task-taking agent.** `browser-use` pipes Python from stdin
  into a REPL with ~49 helpers pre-imported (`js`, `click_at_xy`, `fill_input`,
  `type_text`, `wait_for_element`, `cdp`, `capture_screenshot`). There is no
  built-in UI to sit next to — our UI has to be the UI.
- **`new_tab` races `js`.** Call `wait_for_load()` first or the first evaluation
  hits a null element. Every helper call needs its own wait.
- **`--doctor` reports `remote debugging off`** and falls back to its own
  Chromium. Port 9222 being open is not enough: `Browser('chrome')` needs the
  one-time `chrome://inspect/#remote-debugging` tick, or `browser-use mac-approve`.

## Model choice, measured on the same fixture task

| model | mode | steps | cost | outcome |
|---|---|---|---|---|
| `openai/gpt-4o-mini` | default | 8 | $0.0017 | wrong — guessed `click_at_xy(600,450)`, missed |
| `openai/gpt-4o-mini` | ultrafast | 8 | $0.0040 | wrong — `KeyError: 'name'`, then a CDP param error |
| `openai/gpt-4.1` | default | 9 | $0.0331 | correct |
| `openai/gpt-4.1` | ultrafast | 3 | $0.0132 | correct |

`ultrafast` acts on accessibility-tree ids and is roughly 3× cheaper and 2× faster
than the default coordinate path. It needs a model that can write the `bu`
helper calls without fumbling, so gpt-4o-mini is out. In default mode a weak
model guesses viewport coordinates and misses — the same weakness we hit in the
extension, which is why the page-AX-with-real-coordinates approach is worth
carrying over.

## Bench

`bench/` scores the loop on page state, never on the model's own answer:

```
.venv/bin/python bench/make_pages.py          # writes the five fixtures
.venv/bin/python bench/serve.py               # 127.0.0.1:8798, records /log
.venv/bin/python bench/run.py [model] [mode] [reps]   # mode 'auto' = engine default
```

Five fixtures: button press, two-field form + submit, native select, list
extraction, two-page journey. Each page reports to `/log`; the runner reads
`/state` and asserts. Results append to `bench/results.jsonl`.

Baseline, `openai/gpt-4.1`, engine default mode, 2 reps: **10/10 pass**, 2–4 steps
and ~8 s per task, $0.0132 each. Default mode was changed to `ultrafast` in
`agent/service.py` — the coordinate path spends its steps guessing pixels and
only wins on models the AX path cannot help.

## The use case, wired — on their seams, not around them

`ares/` is ours and holds all of it: `agent_helpers.py` (`audit_page`,
`save_report`), `prompt.py`, `collect.txt`, `audit.mjs`, `run.py`. Nothing of ours
lives in `browser_use/` except two hunks (below). The analyzer and rubric are the
extension's own, reached over node — one rule set, not two.

- **Helpers go through `BH_AGENT_WORKSPACE`.** `repl/session.py` copies
  `ARES_HELPERS` into `<state>/agent-workspace/agent_helpers.py`; browser-harness
  imports it on start. That is their documented hook (their comment: the per-run
  workspace, never the user's global one, so a prompt-injected run cannot plant
  helpers for later runs). The copy gets a real `__file__`, and `ARES_DIR` carries
  the sibling assets. An earlier fork exec'd the file into `worker.py`'s
  namespace from a hardcoded path — that hook is gone.
- **The prompt goes through `extend_system_message`.** MIGRATING.md: the core
  prompt is fixed, this adds to it. It is redacted against `sensitive_data` for
  free, and leaves the stock prompt byte-identical when unset. An earlier fork
  patched the f-string in `loop.py`; that patch is gone.

`ares/run.py <url>` is the runner. On the `leaky.html` fixture: tally
`crit 0 · high 0 · med 1 · low 5 · info 2`, worst rule
`header-missing:content-security-policy`, 3 steps, 6 s.

Bench has six tasks including the audit, scored on the tally it must reproduce:
**6/6** at gpt-4.1 after the 1.0.11 merge.

## Divergence from upstream: three hunks, all deliberate

1. `agent/service.py` — mode default `ultrafast` (upstream defaults `default`).
2. `agent/loop.py` — `build_agent`'s own mode default follows it. Without this,
   an agent built with no explicit mode sent the *coordinate* prompt into a Repl
   started in ultrafast: the bu helpers were advertised and half the cells were
   hostile to them.
3. `repl/session.py` — the helper copy above.

`tests/ci/test_ultrafast.py` and `test_search.py` are edited to match (default
mode, the pinned prompt hash on an explicit `mode='default'`). Everything else in
`browser_use/` is upstream's, so a merge of `upstream/main` is cheap.

## Updating from upstream

```
git fetch upstream main && git merge upstream/main      # merge, never rebase: our hunks stay put
uv sync && PYTHONPATH=$PWD uv run pytest tests/ci -m "not chrome"
PYTHONPATH=$PWD uv run ruff check && uv run pyright
```

Run the suite with an **absolute** `PYTHONPATH`. With `PYTHONPATH=.` the worker
resolves `.` against its own temp cwd and ~112 tests fail at startup looking like
real breakage. Re-check the two hunks and the test edits after any merge that
touches `service.py` or `session.py`.

**Baseline with the same `.env`.** A worktree has no `.env`, and the repo's
`OPENAI_BASE_URL=https://openrouter.ai/api/v1` changes what several `test_llm.py`
tests resolve: pydantic_ai now demands an `openai/`-prefixed OpenRouter name, so a
clean worktree "passes" tests our tree fails purely on configuration. Copy `.env`
into the worktree before comparing, or the control is worthless.

Matched, upstream fails **15** of these on this machine (llm/browser/telemetry
preflight tests using bare model names like `'m'`, plus a flaky repl-cancel). They
are `.env`-driven, not code: the fork's own runs pass `openai/gpt-4.1`, which is
the prefixed form OpenRouter wants. Move `.env` aside to see them green; don't
"fix" them in code.

## Not proven yet

- Attaching to the real Chrome profile (logins). Everything so far ran its own
  throwaway Chromium.
- Any page that is not a local fixture: SPA, iframes, logins, uploads.
- Cost at real-task length. 9 steps on one paragraph is $0.03 at gpt-4.1.

## Where our pieces attach

- Consent gate: wrap the model call (`ChatOpenAI` is ours to subclass/wrap).
- Graded readout: our analyzer and grader as `@tools.action` tools.
- Scope: `Browser(allowed_domains=…)` exists but is a guard, not a sandbox.
- UI: a local app over the same helpers the CLI pipes; `uvicorn`/`starlette` are
  already dependencies, so panes can stream updates.
