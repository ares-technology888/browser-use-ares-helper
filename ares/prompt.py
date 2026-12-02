"""Prompt text this build adds to the system prompt.

Passed as `extend_system_message=` — the maintained 1.0 seam (MIGRATING.md: "the
core prompt is fixed"). It is redacted against sensitive_data and, being empty
by default, leaves the stock prompt byte-identical when unused.
"""

ARES_PROMPT = """

ARES (this build's own helpers, in addition to the browser primitives):
- audit_page(full=False) runs the page collector and the extension's analyzer over the attached page and returns graded findings, worst first: a tally of crit/high/med/low/info then one line per finding. Pass full=True for the markdown report. It makes no network calls of its own and sends nothing anywhere.
- save_report(path='report.md') writes the full report as markdown into the workspace.
- Rules: audit after the page has settled, not mid-navigation. Never restate a finding the tool did not return, and never raise a severity. Report the tally before the detail. If audit_page returns an error, say what it said.
"""
