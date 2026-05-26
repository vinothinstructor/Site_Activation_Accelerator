from html import escape
from .base import doc_header, doc_footer, doc_meta


def generate_feasibility_report(state: dict) -> tuple[str, str]:
    """Feasibility summary with risk flags."""

    feas = state.get("feasibility")
    if not feas:
        return ("01_site_selection/feasibility_report.html", "<p>No feasibility data.</p>")

    level = feas.overall_feasibility.upper()
    level_class = "green" if feas.overall_feasibility == "high" else "amber" if feas.overall_feasibility == "moderate" else "red"

    html = doc_header("Feasibility Assessment Report")
    html += doc_meta(state)

    html += f"""
<h2>Overall Assessment</h2>
<p>{escape(feas.summary)}</p>

<p><strong>Feasibility Level:</strong>
<span class="badge badge-{level_class}">{level}</span></p>

<h2>Risk Flags</h2>
"""
    flags = feas.risk_flags or []
    if not flags:
        html += "<p>No risk flags identified.</p>"
    else:
        html += "<table><tr><th>Site ID</th><th>Risk Type</th><th>Severity</th><th>Note</th></tr>"
        for flag in flags:
            sev = flag.severity.upper()
            sev_class = {"HIGH": "red", "MEDIUM": "amber", "LOW": "green"}.get(sev, "amber")
            html += f"""
<tr>
  <td>{escape(flag.site_id)}</td>
  <td>{escape(flag.risk_type)}</td>
  <td><span class="badge badge-{sev_class}">{sev}</span></td>
  <td>{escape(flag.note)}</td>
</tr>"""
        html += "</table>"

    html += doc_footer(state.get("activation_id", ""))
    return ("01_site_selection/feasibility_report.html", html)
