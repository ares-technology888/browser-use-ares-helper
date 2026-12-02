// Node side of the audit bridge: the extension's own analyzer and rubric, run
// over a snapshot the page collector produced. Reads {snap, headers} as JSON on
// stdin and writes the graded report as JSON.
//
// ARES_LIB points at the extension's lib/ (default: the checkout beside this repo).
// Static import cannot take a computed specifier, so these are dynamic.
const LIB = 'file://' + (process.env.ARES_LIB || '/Users/TJ/Desktop/sentinel/lib');
const { analyze, toMarkdown } = await import(LIB + '/analyze.js');
const { sortFindings, tally, calibrationWarning } = await import(LIB + '/grade.js');

const chunks = [];
for await (const c of process.stdin) chunks.push(c);
const input = JSON.parse(Buffer.concat(chunks).toString() || '{}');

const snap = { hiddenUi: [], globals: [], resources: [], resourceCount: 0, meta: {}, forms: [], links: [], ...input.snap };
const analysis = analyze(snap, [], input.headers || {});
analysis.findings = sortFindings(analysis.findings);
analysis.tally = tally(analysis.findings);
const warn = calibrationWarning(analysis.findings);
if (warn) analysis.calibration = warn;

const report = {
  url: snap.url,
  title: snap.title,
  counts: {
    inlineScripts: (snap.inlineScripts || []).length,
    scriptTags: (snap.scriptTags || []).length,
    forms: (snap.forms || []).length,
    links: (snap.links || []).length
  },
  tally: analysis.tally,
  calibration: analysis.calibration || null,
  findings: analysis.findings.map(f => ({
    severity: f.severity, rule: f.rule, category: f.category, title: f.title,
    detail: f.detail, actual: f.actual || null, evidence: (f.evidence || []).slice(0, 2)
  }))
};
report.markdown = (() => {
  try {
    return toMarkdown({ analysis, provenance: { url: snap.url, extension_version: 'ares-bridge', rules_version: 'n/a', consent_level: 'none', origin_hash: '' } });
  } catch { return ''; }
})();
process.stdout.write(JSON.stringify(report));
