"""Our use case as REPL helpers: audit the page, grade it, report.

Loaded into the agent's namespace by browser-harness when agent_helpers.py is in
the workspace. Prompt text below is appended to the system prompt always.
"""

ARES_PROMPT = """

ARES (this build's own helpers, in addition to the browser primitives):
- audit_page(full=False) runs the page collector and the extension's analyzer over the attached page and returns graded findings, worst first: a tally of crit/high/med/low/info then one line per finding. Pass full=True for the markdown report. It makes no network calls of its own and sends nothing anywhere.
- save_report(path='report.md') writes the full report as markdown into the workspace.
- Rules: audit after the page has settled, not mid-navigation. Never restate a finding the tool did not return, and never raise a severity. Report the tally before the detail. If audit_page returns an error, say what it said.
"""
