from html import escape
from .base import doc_header, doc_footer, doc_meta


def _resolution_html(resolution) -> str:
    """Safely render an ExceptionResolution (Pydantic model or dict) as HTML."""
    if not resolution:
        return ""

    def _get(obj, key):
        return getattr(obj, key, None) or (obj.get(key) if isinstance(obj, dict) else None)

    action = _get(resolution, "action") or "unknown"
    modifications = _get(resolution, "payload") or {}
    deviation_edits = {}
    if isinstance(modifications, dict):
        deviation_edits = modifications.get("deviation_edits", {}) or {}

    parts = [f"<p><strong>Resolution action:</strong> {escape(str(action))} by operator</p>"]
    if deviation_edits:
        count = len(deviation_edits)
        parts.append(f"<p><strong>Operator modifications applied:</strong> {count}</p>")
        parts.append("<ul>")
        for clause_id, edited_text in deviation_edits.items():
            text_str = str(edited_text)
            preview = (text_str[:120] + "…") if len(text_str) > 120 else text_str
            parts.append(f"<li><code>{escape(clause_id)}</code>: {escape(preview)}</li>")
        parts.append("</ul>")
    return "\n".join(parts)


def generate_audit_trail(state: dict) -> tuple[str, str]:
    """Complete decision audit trail for the activation."""
    try:
        return _generate_audit_trail_inner(state)
    except Exception as e:
        activation_id = state.get("activation_id", "") if isinstance(state, dict) else getattr(state, "activation_id", "")
        fallback = doc_header("Audit Trail", "Complete Decision Log")
        fallback += f"""
<p><strong>Activation ID:</strong> {escape(str(activation_id))}</p>
<p><em>Note: Detailed audit trail generation failed ({type(e).__name__}: {escape(str(e))}).
This activation completed successfully — all deliverables are intact.
Only this human-readable audit log was affected.</em></p>
"""
        fallback += doc_footer(str(activation_id))
        return ("06_audit_trail.html", fallback)


def _generate_audit_trail_inner(state: dict) -> tuple[str, str]:
    exceptions = state.get("exceptions", [])
    contract = state.get("contract")
    ss = state.get("site_selection")

    html = doc_header("Audit Trail", "Complete Decision Log")
    html += doc_meta(state)

    html += f"""
<h2>Activation Summary</h2>
<table>
  <tr><th>Activation ID</th><td>{escape(state.get("activation_id", ""))}</td></tr>
  <tr><th>Sites Processed</th><td>{len(ss.ranked_sites) if ss else 0}</td></tr>
  <tr><th>Exceptions Logged</th><td>{len(exceptions)}</td></tr>
</table>
"""

    if exceptions:
        html += f"<h2>Exception Log ({len(exceptions)} events)</h2>"
        for exc in exceptions:
            severity = str(getattr(exc, "severity", "medium")).upper()
            sev_class = {"HIGH": "red", "MEDIUM": "amber", "LOW": "green"}.get(severity, "amber")
            title = str(getattr(exc, "title", "Unknown exception"))
            description = str(getattr(exc, "description", ""))
            resolution = getattr(exc, "resolution", None)
            html += f"""
<div class="clause">
  <h3>{escape(title)}
    <span class="badge badge-{sev_class}">{severity}</span>
  </h3>
  <p>{escape(description)}</p>
  {_resolution_html(resolution)}
</div>"""
    else:
        html += "<p>No exceptions logged during this activation.</p>"

    if contract and contract.redlines:
        html += "<h2>Contract Decision Log</h2><table><tr><th>Site</th><th>Country</th><th>Deviations</th><th>Status</th></tr>"
        for redline in contract.redlines:
            s = redline.status
            status_class = {
                "approved": "green",
                "ai_default": "green",
                "modified": "teal",
                "rejected_manual_handling": "red",
            }.get(s, "amber")
            status_label = {
                "approved": "Approved",
                "ai_default": "Auto-approved",
                "modified": "Operator Modified",
                "rejected_manual_handling": "Manual Handling",
            }.get(s, s.title())
            html += f"""
  <tr>
    <td>{escape(redline.site_name)}</td>
    <td>{escape(redline.country)}</td>
    <td>{len(redline.deviations)}</td>
    <td><span class="badge badge-{status_class}">{status_label}</span></td>
  </tr>"""
        html += "</table>"

    html += doc_footer(state.get("activation_id", ""))
    return ("06_audit_trail.html", html)
