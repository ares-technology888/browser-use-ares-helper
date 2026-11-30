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

- **Without `uv pip install -e .` every run dies** at step 1: `REPL worker failed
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
