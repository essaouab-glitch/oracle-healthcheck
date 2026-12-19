"""HTML report built from the JSON report (a dictionary).

Rules
- The page is built only from the report dictionary, so the same JSON always gives the
  same HTML. Nothing time dependent is added (no date, no random value).
- Jinja2 autoescape is on: every text coming from the report is escaped. The status is
  also mapped to a fixed CSS class, so it can never inject markup or a class name.
- One self-contained file: no script, no external font, image or stylesheet.
- A status is always written in words. The colour is only a help.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from jinja2 import Environment, StrictUndefined

from .exceptions import HealthCheckError

STATUSES = ("OK", "WARNING", "CRITICAL", "UNKNOWN")
_CSS = {"OK": "ok", "WARNING": "warning", "CRITICAL": "critical", "UNKNOWN": "unknown"}
_UNSAFE_NAME_CHARS = re.compile(r"[^A-Za-z0-9._-]")

_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Oracle health check - {{ target }} - {{ run_id }}</title>
<style>
body { font-family: Arial, Helvetica, sans-serif; margin: 1.5rem; color: #1b1b1b; background: #ffffff; }
h1 { font-size: 1.4rem; margin-bottom: .3rem; }
.meta { color: #444444; margin-top: 0; }
.summary { list-style: none; padding: 0; display: flex; gap: .6rem; flex-wrap: wrap; }
.summary li, .badge { padding: .2rem .6rem; border-radius: .3rem; font-weight: bold; border: 1px solid #888888; }
.ok { background: #e3f4e3; color: #14501a; border-color: #14501a; }
.warning { background: #fff0cc; color: #6b4500; border-color: #6b4500; }
.critical { background: #fbe0e0; color: #8a0f0f; border-color: #8a0f0f; }
.unknown { background: #e8e8e8; color: #333333; border-color: #333333; }
.wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #bbbbbb; padding: .4rem .6rem; text-align: left; vertical-align: top; }
th { background: #f2f2f2; }
pre { margin: .3rem 0 0; white-space: pre-wrap; }
.rec { margin-top: .3rem; }
</style>
</head>
<body>
<h1>Oracle health check report</h1>
<p class="meta">Target <strong>{{ target }}</strong> &middot; run <code>{{ run_id }}</code> &middot; {{ timestamp_utc }} (UTC) &middot; duration {{ duration_ms }} ms &middot; exit code <strong>{{ exit_code }}</strong></p>
<ul class="summary">
{% for label, count, css in counts %}
<li class="{{ css }}">{{ label }}: {{ count }}</li>
{% endfor %}
</ul>
<div class="wrap">
<table>
<thead><tr><th>Indicator</th><th>Status</th><th>Value</th><th>Message and recommendation</th><th>Details</th></tr></thead>
<tbody>
{% for r in rows %}
<tr>
<td>{{ r["id"] }}<br>{{ r["name"] }}</td>
<td><span class="badge {{ r["css"] }}">{{ r["status"] }}</span></td>
<td>{{ r["value_text"] }}</td>
<td>{{ r["message"] }}{% if r["recommendation"] %}<div class="rec"><strong>Recommendation:</strong> {{ r["recommendation"] }}</div>{% endif %}</td>
<td><details><summary>Details ({{ r["duration_ms"] }} ms)</summary><pre>{{ r["details_text"] }}</pre></details></td>
</tr>
{% endfor %}
</tbody>
</table>
</div>
</body>
</html>
"""

_PAGE = Environment(autoescape=True, undefined=StrictUndefined, trim_blocks=True,
                    lstrip_blocks=True).from_string(_TEMPLATE)


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _details_text(details: Any) -> str:
    try:
        return json.dumps(details if details else {}, indent=2, sort_keys=True,
                          ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return "(details cannot be displayed)"


def _row(item: dict) -> dict:
    status = _text(item.get("status"))
    value = item.get("value")
    return {
        "id": _text(item.get("indicator_id")),
        "name": _text(item.get("name")),
        "status": status,
        "css": _CSS.get(status, "unknown"),
        "value_text": "" if value is None else f"{value} {_text(item.get('unit'))}".strip(),
        "message": _text(item.get("message")),
        "recommendation": _text(item.get("recommendation")),
        "duration_ms": _text(item.get("duration_ms")),
        "details_text": _details_text(item.get("details")),
    }


def render_html(report: Any) -> str:
    """Return the HTML page for a report dictionary (the content of the JSON report)."""
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise HealthCheckError("The report is not valid: a 'results' list is expected.")
    if not all(isinstance(item, dict) for item in report["results"]):
        raise HealthCheckError("The report is not valid: each result must be a dictionary.")
    rows = [_row(item) for item in report["results"]]
    counts = [(s, sum(1 for r in rows if r["status"] == s), _CSS[s]) for s in STATUSES]
    return _PAGE.render(
        target=_text(report.get("target")), run_id=_text(report.get("run_id")),
        timestamp_utc=_text(report.get("timestamp_utc")), duration_ms=_text(report.get("duration_ms")),
        exit_code=_text(report.get("exit_code")), counts=counts, rows=rows,
    )


def write_html(report: Any, directory: Path | str) -> Path:
    """Write the HTML next to the JSON report. An existing file is never overwritten."""
    page = render_html(report)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = "healthcheck_{}_{}".format(
        _UNSAFE_NAME_CHARS.sub("_", _text(report.get("target"))),
        _UNSAFE_NAME_CHARS.sub("_", _text(report.get("run_id"))),
    )
    for attempt in range(100):
        path = directory / (f"{stem}.html" if attempt == 0 else f"{stem}_{attempt}.html")
        try:
            with path.open("x", encoding="utf-8") as handle:
                handle.write(page)
            return path
        except FileExistsError:
            continue
    raise HealthCheckError("Too many reports with the same name.")


def load_report(path: Path | str) -> Any:
    """Read a JSON report file. Errors never repeat the content of the file."""
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        raise HealthCheckError("Report file not found.") from None
    except json.JSONDecodeError:
        raise HealthCheckError("Report file is not valid JSON.") from None
    except (OSError, UnicodeDecodeError):
        raise HealthCheckError("Report file cannot be read.") from None
