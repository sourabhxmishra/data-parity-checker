"""HTML report rendering."""
from __future__ import annotations

from jinja2 import Template

TEMPLATE = Template("""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Parity report</title>
<style>
body{font-family:system-ui,sans-serif;margin:2rem;color:#1a1a2e;background:#f7f7fb}
.card{background:#fff;border-radius:12px;padding:1.5rem;margin-bottom:1rem;box-shadow:0 1px 4px rgba(0,0,0,.08)}
.pass{color:#0a7d42}.fail{color:#c0392b}
table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #eee;padding:.4rem .6rem;text-align:left}
code{background:#eef;padding:.1rem .3rem;border-radius:4px}
</style></head><body>
<h1>Data parity report</h1>
<div class="card">
<h2 class="{{ 'pass' if r.passed else 'fail' }}">{{ 'PASS — tables match' if r.passed else 'DIFFERENCES FOUND' }}</h2>
<p>Key column: <code>{{ r.key }}</code> · Total differences: <strong>{{ r.total_differences }}</strong></p>
<table>
<tr><th></th><th>Left (old)</th><th>Right (new)</th></tr>
<tr><td>Rows</td><td>{{ r.left_rows }}</td><td>{{ r.right_rows }}</td></tr>
<tr><td>Distinct keys</td><td>{{ r.left_distinct_keys }}</td><td>{{ r.right_distinct_keys }}</td></tr>
</table></div>
<div class="card"><h2>Schema</h2>
<p>Columns only on left: {{ r.columns_only_left or 'none' }}</p>
<p>Columns only on right: {{ r.columns_only_right or 'none' }}</p>
<p>Type changes: {{ r.type_changes or 'none' }}</p></div>
<div class="card"><h2>Keys</h2>
<p>Only on left ({{ r.keys_only_left|length }}): {{ r.keys_only_left[:20] }}</p>
<p>Only on right ({{ r.keys_only_right|length }}): {{ r.keys_only_right[:20] }}</p></div>
<div class="card"><h2>Column differences</h2>
{% if r.column_diffs %}
<table><tr><th>Column</th><th>Differing rows</th><th>Format-only</th><th>Samples (key: left → right)</th></tr>
{% for col, d in r.column_diffs.items() %}
<tr><td><code>{{ col }}</code></td><td>{{ d.count }}</td><td>{{ d.format_only_count }}</td>
<td>{% for s in d.samples %}{{ s.key }}: {{ s.left }} → {{ s.right }}<br>{% endfor %}</td></tr>
{% endfor %}</table>
{% else %}<p>None.</p>{% endif %}</div>
<div class="card"><h2>What this likely means</h2>
<ul>{% for e in r.explanations %}<li>{{ e }}</li>{% endfor %}</ul></div>
</body></html>""")


def render_html(report) -> str:
    return TEMPLATE.render(r=report)
