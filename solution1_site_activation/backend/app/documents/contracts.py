from html import escape
from pathlib import Path
from .base import doc_header, doc_footer, doc_meta


def generate_master_cta(state: dict) -> tuple[str, str]:
    """The master CTA template."""

    master_path = Path(__file__).parent.parent / "data" / "master_cta.md"
    master_text = master_path.read_text() if master_path.exists() else "Master CTA template not found."

    html = doc_header("Master Clinical Trial Agreement Template", "Avacare Network Standard CTA")
    html += doc_meta(state)
    html += "<h2>Template Content</h2>"
    html += f"<pre>{escape(master_text)}</pre>"
    html += doc_footer(state.get("activation_id", ""))
    return ("02_contracts/cta_template_master.html", html)


def generate_site_cta(state: dict, site, redline) -> tuple[str, str]:
    """Per-site redlined CTA showing deviations applied."""

    ss = state.get("site_selection")
    sites = ss.ranked_sites if ss else []
    try:
        site_idx = sites.index(site) + 1
    except ValueError:
        site_idx = 1

    filename = f"02_contracts/site_{str(site_idx).zfill(3)}_cta.html"

    if redline is None:
        status_badge = '<span class="badge badge-green">Auto-approved (no deviations)</span>'
    else:
        status_badge = {
            "approved": '<span class="badge badge-green">Approved</span>',
            "modified": '<span class="badge badge-teal">Operator Modified</span>',
            "rejected_manual_handling": '<span class="badge badge-red">Manual Handling Required</span>',
            "ai_default": '<span class="badge badge-green">Auto-approved</span>',
        }.get(redline.status, '<span class="badge badge-green">Auto-approved</span>')

    html = doc_header(
        f"Clinical Trial Agreement — {site.name}",
        f"Site #{site_idx} of {len(sites)}"
    )
    html += doc_meta(state)

    html += f"""
<h2>Site Information</h2>
<table>
  <tr><th>Site Name</th><td>{escape(site.name)}</td></tr>
  <tr><th>Country</th><td>{escape(site.country)}</td></tr>
  <tr><th>Principal Investigator</th><td>{escape(site.principal_investigator)}</td></tr>
  <tr><th>CTA Status</th><td>{status_badge}</td></tr>
</table>
"""

    if redline and redline.deviations:
        html += f"<h2>Deviations Applied ({len(redline.deviations)})</h2>"
        for dev in redline.deviations:
            sev = dev.severity.upper()
            sev_class = {"MAJOR": "red", "MODERATE": "amber", "MINOR": "green"}.get(sev, "amber")
            operator_text = redline.operator_modifications.get(dev.clause_id)
            final_text = operator_text if operator_text else dev.proposed_text
            html += f"""
<div class="clause">
  <h3>{escape(dev.clause_title)} <span class="badge badge-{sev_class}">{sev}</span></h3>
  <p><em>{escape(dev.reason)}</em></p>
  <p><strong>Original:</strong> <span class="clause-deleted">{escape(dev.original_text)}</span></p>
  <p><strong>Redline:</strong> <span class="clause-added">{escape(final_text)}</span></p>
</div>"""
    else:
        html += "<p>No deviations from master template. Standard Avacare CTA applies as-is.</p>"

    if redline and redline.status == "rejected_manual_handling":
        html += """
<h2>Manual Handling Notice</h2>
<div class="clause" style="border-left-color: #991b1b;">
  This site has been flagged for manual legal review. The AI-proposed redlines have been rejected.
  Site activation for this location requires direct engagement between IQVIA legal counsel and
  the site's legal team to negotiate contract terms per country-specific requirements.
</div>"""

    html += doc_footer(state.get("activation_id", ""))
    return (filename, html)


def generate_all_contracts(state: dict) -> list[tuple[str, str]]:
    """Generate master + all per-site CTAs."""
    docs = [generate_master_cta(state)]

    contract = state.get("contract")
    ss = state.get("site_selection")
    if contract and contract.redlines and ss:
        redlines_by_site = {r.site_id: r for r in contract.redlines}
        for site in ss.ranked_sites:
            redline = redlines_by_site.get(site.site_id)
            docs.append(generate_site_cta(state, site, redline))

    return docs
