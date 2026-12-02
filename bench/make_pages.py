"""Writes the fixture family: each page reports what happened to /log.

Every fixture carries one job, one post-condition, and a `log()` helper that a
test reads back — so a run is scored on the page's state, never on the model's
own account of it.
"""

import pathlib

PAGES = pathlib.Path(__file__).with_name('pages')
PAGES.mkdir(exist_ok=True)

HEAD = """<!doctype html><meta charset=utf-8><title>{t}</title>
<script>
const P = new URLSearchParams(location.search).get('p') || '{k}';
const log = (e) => fetch('/log?p=' + P + '&e=' + encodeURIComponent(e));
</script>
<h1>{t}</h1>"""

# 1. press a button
(PAGES / 'click.html').write_text(
	HEAD.format(t='Click', k='click')
	+ """
<p id=o>not clicked</p>
<button id=b onclick="document.getElementById('o').textContent='CLICKED';log('clicked')">Press me</button>
"""
)

# 2. fill two fields and submit
(PAGES / 'form.html').write_text(
	HEAD.format(t='Form', k='form')
	+ """
<form onsubmit="event.preventDefault();log('sent:'+n.value+'/'+e.value);document.getElementById('o').textContent='SENT'">
<input id=n oninput="log('n='+this.value)" placeholder="Name">
<input id=e oninput="log('e='+this.value)" placeholder="Email">
<button id=s type=submit>Send</button></form>
<p id=o>not sent</p>
"""
)

# 3. pick a native select option
(PAGES / 'select.html').write_text(
	HEAD.format(t='Select', k='select')
	+ """
<select id=s onchange="log('picked:'+this.value)"><option value="">Choose…</option>
<option value=eu>Europe</option><option value=us>United States</option></select>
"""
)

# 4. extract a list of five rows
rows = ''.join(f'<tr class=row><td>Item {i}</td><td>£{i * 3}</td></tr>' for i in range(1, 6))
(PAGES / 'list.html').write_text(
	HEAD.format(t='List', k='list')
	+ f"""
<table id=t><tr><th>Name</th><th>Price</th></tr>{rows}</table>
"""
)

# 5. two-page journey: follow the link, then press the button there
(PAGES / 'step1.html').write_text(
	HEAD.format(t='Step one', k='step1')
	+ """
<a id=go href="/p/step2.html?p=step2" onclick="log('followed')">Continue</a>
"""
)
(PAGES / 'step2.html').write_text(
	HEAD.format(t='Step two', k='step2')
	+ """
<p id=o>idle</p>
<button id=b onclick="document.getElementById('o').textContent='ARRIVED';log('arrived')">Finish</button>
"""
)

print('\n'.join(sorted(p.name for p in PAGES.iterdir())))
