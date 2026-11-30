"""Smoke test: one real task through the fork's own loop on a fixture page.

usage: probe_agent.py [model] [mode]
"""
import sys
from browser_use import Agent, Browser, ChatOpenAI

model = sys.argv[1] if len(sys.argv) > 1 else 'openai/gpt-4o-mini'
mode = sys.argv[2] if len(sys.argv) > 2 else 'default'
llm = ChatOpenAI(model, base_url='https://openrouter.ai/api/v1')

agent = Agent(
    "Go to http://127.0.0.1:8797/click.html . Press the button labelled 'Press me',"
    " then type hello into the text box. Then report the exact text of the paragraph with id 'o'.",
    llm=llm,
    browser=Browser('chromium'),
    judge=False,
    mode=mode,
)
res = agent.run_sync(max_steps=10)
print('MODEL:', model, 'MODE:', mode)
print('RESULT:', res.final_result())
print('COST:', res.cost_usd)
