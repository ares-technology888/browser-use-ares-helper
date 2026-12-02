"""Run the fixture bench against the real loop and score it on page state.

usage: bench/run.py [model] [mode] [reps]
Each task gets its own agent and browser; the pass comes from /state, never from
the model's own answer. Results append to bench/results.jsonl.
"""

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from ares.prompt import ARES_PROMPT
from browser_use import Agent, Browser, ChatOpenAI

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault('ARES_HELPERS', str(ROOT / 'ares' / 'agent_helpers.py'))  # audit task needs the helper
BASE = 'http://127.0.0.1:8798'
RESULTS = Path(__file__).with_name('results.jsonl')

TASKS = [
	('click', f'{BASE}/p/click.html', "Press the button labelled 'Press me'.", {'click': ['clicked']}),
	(
		'form',
		f'{BASE}/p/form.html',
		'Fill the Name field with Ada and the Email field with ada@example.com, then press Send.',
		{'form': ['sent:Ada/ada@example.com']},
	),
	('select', f'{BASE}/p/select.html', 'Choose Europe in the dropdown.', {'select': ['picked:eu']}),
	('list', f'{BASE}/p/list.html', 'List every item name and price in the table, one per line.', {'_answer': ['Item 1', '£15']}),
	(
		'journey',
		f'{BASE}/p/step1.html',
		'Follow the Continue link, then press the Finish button on the next page.',
		{'step2': ['arrived']},
	),
	# the use case: our own helper, scored on the answer it must reproduce
	(
		'audit',
		f'{BASE}/p/leaky.html',
		'Audit this page with audit_page(). Report the tally, then the worst rule.',
		{'_answer': ['content-security-policy', 'info']}  # the worst rule and that info findings were counted: both survive 'med' vs 'Medium'
	),
]


def http(path):
	with urllib.request.urlopen(BASE + path, timeout=5) as r:
		return r.read().decode()


def state():
	return json.loads(http('/state'))


def norm(text):
	"""JSON answers escape non-ASCII ('\u00a33' for £), the same answer written as prose does not."""
	try:
		return json.loads(f'"{text}"'.replace('\n', '\\n')) if '\\u' in (text or '') else (text or '')
	except ValueError:
		return text or ''


def score(expect, st, answer):
	for key, needs in expect.items():
		if key == '_answer':
			if not all(n in norm(answer) for n in needs):
				return False
		elif not all(n in st.get(key, []) for n in needs):
			return False
	return True


def main():
	model = sys.argv[1] if len(sys.argv) > 1 else 'openai/gpt-4.1'
	mode = sys.argv[2] if len(sys.argv) > 2 else 'auto'
	mode = None if mode == 'auto' else mode  # auto = whatever the engine defaults to
	reps = int(sys.argv[3]) if len(sys.argv) > 3 else 1
	llm = ChatOpenAI(model, base_url='https://openrouter.ai/api/v1')

	rows = []
	for rep in range(reps):
		for name, url, task, expect in TASKS:
			http(f'/reset?p={name if name != "journey" else "step2"}')
			if name == 'journey':
				http('/reset?p=step1')
			agent = Agent(
				f'{task} The page is {url}',
				llm=llm,
				browser=Browser('chromium'),
				judge=False,
				mode=mode,
				extend_system_message=ARES_PROMPT,
			)
			t0 = time.time()
			try:
				res = agent.run_sync(max_steps=8)
				answer, err = res.final_result(), ''
			except Exception as e:  # noqa: BLE001
				answer, err = None, f'{type(e).__name__}: {e}'[:120]
			took = round(time.time() - t0, 1)
			st = state()
			ok = score(expect, st, answer)
			row = {
				'model': model,
				'mode': mode or 'auto',
				'task': name,
				'rep': rep,
				'pass': ok,
				'took_s': took,
				'cost_usd': getattr(res, 'cost_usd', None) if err == '' else None,
				'state': st,
				'answer': (answer or '')[:200],
				'err': err,
			}
			rows.append(row)
			RESULTS.open('a').write(json.dumps(row) + '\n')
			print(f'{"PASS" if ok else "FAIL"}  {name:<8} {took:>5}s  {err or (answer or "")[:70]}')

	passed = sum(r['pass'] for r in rows)
	print(f'\n{passed}/{len(rows)} passed  ({model}, {mode})')
	return 0 if passed == len(rows) else 1


if __name__ == '__main__':
	raise SystemExit(main())
