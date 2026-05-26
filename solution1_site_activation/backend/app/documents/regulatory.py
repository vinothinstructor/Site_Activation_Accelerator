from html import escape

from .base import doc_footer, doc_header, doc_meta

_EXTRA_CSS = """
<style>
  .authority-block {
    background: #f9fafb;
    padding: 16px 20px;
    border-left: 4px solid #1a2b4a;
    margin: 16px 0 24px;
  }
  .authority-line, .submission-line { margin: 4px 0; }
  .authority-label { font-weight: 600; color: #475569; margin-right: 8px; }
  .authority-value { font-weight: 700; color: #1a2b4a; }
  .authority-full { color: #6b7280; font-size: 0.9em; margin-left: 8px; }
  .risks-block {
    background: #fef3c7;
    border-left: 4px solid #d97706;
    padding: 16px 20px;
    border-radius: 4px;
    margin: 8px 0;
  }
  .risk-item {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 6px 0;
    font-size: 0.95em;
  }
  .risk-icon { color: #d97706; font-weight: bold; flex-shrink: 0; }
  .risk-text { color: #1a2b4a; }
  .notes-block {
    background: #f0f9ff;
    border-left: 4px solid #0d9488;
    padding: 16px 20px;
    border-radius: 4px;
    margin: 8px 0;
  }
  .notes-block p { margin: 0; line-height: 1.6; color: #1a2b4a; }
</style>
"""


def _item_days(item_status: str, base: int) -> int:
    if item_status == "complete":
        return 0
    elif item_status == "in_progress":
        return max(7, base // 4)
    elif item_status == "blocked":
        return base
    return base // 2


def generate_regulatory_submission(state: dict, country_status) -> tuple[str, str]:
    """Per-country regulatory submission packet."""
    from app.utils.regulatory_rules import get_regulatory_playbook

    code = country_status.country.lower().replace(" ", "_")
    filename = f"04_regulatory/{code}_submission_packet.html"

    # Look up YAML rule for authority info and realistic timelines
    playbook = get_regulatory_playbook()
    rule = playbook.get_rule(country_status.country)

    status = country_status.overall_status
    status_class = {"green": "green", "amber": "amber", "red": "red"}.get(status, "amber")
    status_label = {"green": "On Track", "amber": "At Risk", "red": "Blocked"}.get(status, status.title())

    html = doc_header(
        f"Regulatory Submission — {country_status.country_name}",
        f"Country Code: {country_status.country}"
    )
    html += _EXTRA_CSS
    html += doc_meta(state)

    # 3a: Authority block
    if rule:
        html += f"""
<div class="authority-block">
  <div class="authority-line">
    <span class="authority-label">Authority:</span>
    <span class="authority-value">{escape(rule.authority)}</span>
    <span class="authority-full">({escape(rule.authority_full)})</span>
  </div>
  <div class="submission-line">
    <span class="authority-label">Submission Type:</span>
    <span class="authority-value">{escape(rule.submission_type_full)}</span>
  </div>
  <div class="submission-line">
    <span class="authority-label">Typical Timeline:</span>
    <span class="authority-value">{rule.timeline_days} days</span>
  </div>
</div>
"""

    html += f"""
<h2>Regulatory Status</h2>
<table>
  <tr><th>Country</th><td>{escape(country_status.country_name)}</td></tr>
  <tr><th>Overall Status</th><td><span class="badge badge-{status_class}">{status_label}</span></td></tr>
</table>

<h2>Submission Checklist</h2>
<table>
  <tr><th>Item</th><th>Status</th><th>Est. Days</th><th>Note</th></tr>"""

    base_days = rule.timeline_days if rule else 14
    for item in country_status.checklist:
        s = item.status
        item_class = {"complete": "green", "in_progress": "amber", "blocked": "red"}.get(s, "amber")
        item_label = {"complete": "Complete", "in_progress": "In Progress", "blocked": "Blocked"}.get(s, s.title())
        # 3b: Real timelines
        days = _item_days(s, base_days)
        days_display = "&#10003; done" if days == 0 else f"{days}d"
        html += f"""
  <tr>
    <td>{escape(item.item)}</td>
    <td><span class="badge badge-{item_class}">{item_label}</span></td>
    <td>{days_display}</td>
    <td>{escape(item.note)}</td>
  </tr>"""

    html += "</table>"

    # 3d: Submission notes
    notes = getattr(country_status, "submission_notes", "") or ""
    if notes:
        html += f"""
<h2>Country-Specific Submission Notes</h2>
<div class="notes-block"><p>{escape(notes)}</p></div>
"""

    # 3c: Risks identified
    risks = getattr(country_status, "risks_identified", []) or []
    if risks:
        html += "\n<h2>Risks Identified</h2>\n<div class=\"risks-block\">"
        for risk in risks:
            html += f'\n  <div class="risk-item"><span class="risk-icon">&#9888;</span> <span class="risk-text">{escape(risk)}</span></div>'
        html += "\n</div>\n"

    html += doc_footer(state.get("activation_id", ""))
    return (filename, html)


def generate_all_regulatory(state: dict) -> list[tuple[str, str]]:
    """Generate one submission packet per country."""
    regulatory = state.get("regulatory")
    if not regulatory:
        return []

    docs = []
    for cs in regulatory.country_statuses:
        docs.append(generate_regulatory_submission(state, cs))
    return docs
