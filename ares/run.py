"""Run the use case: audit a page and report it.

usage: ares/run.py <url> [model]
"""
import os
import sys
from pathlib import Path

from ares.prompt import ARES_PROMPT
from browser_use import Agent, Browser, ChatOpenAI

HERE = Path(__file__).resolve().parent
os.environ.setdefault('ARES_HELPERS', str(HERE / 'agent_helpers.py'))  # session copies it into the run's workspace
url = sys.argv[1]
model = sys.argv[2] if len(sys.argv) > 2 else 'openai/gpt-4.1'

agent = Agent(
    f'Open {url} and audit it with audit_page(). Report the tally first, then the worst finding with its rule and evidence.',
    llm=ChatOpenAI(model, base_url='https://openrouter.ai/api/v1'),
    browser=Browser('chromium'),
    workspace=str(HERE),
    judge=False,
    extend_system_message=ARES_PROMPT,
)
res = agent.run_sync(max_steps=10)
print('\nRESULT:', res.final_result())
print('COST:', res.cost_usd)
