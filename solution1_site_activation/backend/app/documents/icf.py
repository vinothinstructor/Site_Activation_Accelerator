from html import escape
from .base import doc_header, doc_footer, doc_meta


def generate_icf_document(state: dict, country_status) -> tuple[str, str]:
    """Per-country ICF document."""

    code = country_status.country.lower().replace(" ", "_")
    filename = f"05_icf/{code}_icf.html"

    icf_status = country_status.icf_status
    status_class = {"ready": "green", "draft": "amber", "pending": "red"}.get(icf_status, "amber")

    html = doc_header(
        f"Informed Consent Form — {country_status.country}",
        "Localized ICF Package"
    )
    html += doc_meta(state)

    localizations = country_status.localizations or []
    languages_display = ", ".join(escape(lang) for lang in localizations) if localizations else "—"

    html += f"""
<h2>ICF Status</h2>
<table>
  <tr><th>Country</th><td>{escape(country_status.country)}</td></tr>
  <tr><th>Status</th><td><span class="badge badge-{status_class}">{icf_status.title()}</span></td></tr>
  <tr><th>Languages</th><td>{languages_display}</td></tr>
  <tr><th>Estimated Ready</th><td>{country_status.estimated_ready_days} days</td></tr>
  <tr><th>Notes</th><td>{escape(country_status.notes)}</td></tr>
</table>
"""

    if localizations:
        html += "<h2>Language Localizations</h2><ul>"
        for lang in localizations:
            html += f"<li>{escape(lang)}</li>"
        html += "</ul>"

    html += doc_footer(state.get("activation_id", ""))
    return (filename, html)


def generate_all_icfs(state: dict) -> list[tuple[str, str]]:
    """Generate one ICF document per country."""

    irb = state.get("irb")
    if not irb:
        return []

    docs = []
    for cs in irb.country_icf_statuses:
        docs.append(generate_icf_document(state, cs))
    return docs
