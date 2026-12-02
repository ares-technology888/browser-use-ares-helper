"""Helpers injected into the agent's REPL (browser-harness loads this file).

The use case lives here: audit the page the agent is on with the extension's own
analyzer and rubric, and hand back graded findings as text.
"""
import json
import os
import subprocess

from browser_harness import helpers as H

HERE = os.environ.get('ARES_DIR') or os.path.dirname(os.path.abspath(__file__))
_EXT = os.path.expanduser('~/Desktop/sentinel/lib')


def audit_page(full: bool = False) -> str:
    """Audit the attached page. Returns graded findings, worst first.

    Uses the extension's collector, analyzer and severity rubric, so a finding
    here is the same finding the extension makes. Prints a summary; pass
    full=True for the markdown report.
    """
    collect = open(os.path.join(HERE, 'collect.txt')).read()  # read as text: no package import needed

    snap = H.js(collect)
    if not isinstance(snap, dict) or not snap.get('url'):
        return 'collector returned nothing — is a page attached?'
    headers = {}
    try:
        headers = H.js("fetch(location.href,{method:'HEAD'}).then(r=>Object.fromEntries([...r.headers]))") or {}
    except Exception:
        pass

    payload = json.dumps({'snap': snap, 'headers': headers})
    p = subprocess.run(['node', os.path.join(HERE, 'audit.mjs')], input=payload,
                       capture_output=True, text=True, env={**os.environ, 'ARES_LIB': _EXT})
    if p.returncode != 0:
        return f'audit failed: {p.stderr.strip()[:300]}'
    rep = json.loads(p.stdout)
    if full and rep.get('markdown'):
        return rep['markdown']

    t = rep['tally']
    rank = {k: t.get(k, 0) for k in ('crit', 'high', 'med', 'low', 'info')}
    lines = [f"{rep['url']} — {rep['title'][:60]}",
             'counts: crit %d · high %d · med %d · low %d · info %d' % tuple(rank[k] for k in rank)]
    if rep.get('calibration'):
        lines.append(f'! {rep["calibration"]}')
    for f in rep['findings'][:40]:
        line = f'[{f["severity"]}] {f["rule"]} — {f["title"]}'
        if f['actual']:
            line += f' (actual: {f["actual"]})'
        lines.append(line)
    if len(rep['findings']) > 40:
        lines.append(f'… {len(rep["findings"]) - 40} more')
    lines.append(f'findings: {len(rep["findings"])}')
    return '\n'.join(lines)


def save_report(path: str = 'report.md') -> str:
    """Write the full markdown report for the attached page to the workspace."""
    md = audit_page(full=True)
    open(path, 'w').write(md)
    return f'wrote {path} ({len(md)} bytes)'
