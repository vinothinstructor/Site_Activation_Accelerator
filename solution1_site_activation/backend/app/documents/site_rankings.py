from html import escape
from .base import doc_header, doc_footer, doc_meta


def generate_site_rankings(state: dict) -> tuple[str, str]:
    """Ranked site list with selection reasoning."""

    ss = state.get("site_selection")
    if not ss:
        return ("01_site_selection/site_rankings.html", "<p>No site selection data.</p>")

    sites = ss.ranked_sites
    html = doc_header("Site Selection — Ranked Site Profiles")
    html += doc_meta(state)

    summary = getattr(ss, "summary", "")
    if summary:
        html += f"<h2>Selection Summary</h2><p>{escape(summary)}</p>"

    html += f"""
<h2>Ranked Sites ({len(sites)})</h2>
<table>
  <tr>
    <th>Rank</th>
    <th>Site</th>
    <th>Country</th>
    <th>PI</th>
    <th>Score</th>
    <th>Avacare</th>
  </tr>
"""
    for i, site in enumerate(sites, 1):
        avacare_badge = '<span class="badge badge-teal">Member</span>' if site.avacare_network_member else '—'
        html += f"""
  <tr>
    <td>{i}</td>
    <td><strong>{escape(site.name)}</strong><br><small>{escape(site.city)}</small></td>
    <td>{escape(site.country)}</td>
    <td>{escape(site.principal_investigator)}</td>
    <td><strong>{site.score}</strong></td>
    <td>{avacare_badge}</td>
  </tr>"""

    html += "</table>"

    html += "<h2>Selection Reasoning per Site</h2>"
    for i, site in enumerate(sites, 1):
        reasoning = getattr(site, "reasoning", "No reasoning available")
        html += f"""
<div class="clause">
  <strong>Rank {i}: {escape(site.name)}</strong> &nbsp; (Score: {site.score})<br>
  {escape(reasoning)}
</div>"""

    html += doc_footer(state.get("activation_id", ""))
    return ("01_site_selection/site_rankings.html", html)
