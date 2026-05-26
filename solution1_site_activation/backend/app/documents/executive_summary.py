from .base import doc_header, doc_footer, doc_meta


def generate_executive_summary(state: dict) -> tuple[str, str]:
    """One-page executive overview of the activation."""

    ss = state.get("site_selection")
    budget = state.get("budget")
    exceptions = state.get("exceptions", [])

    site_count = len(ss.ranked_sites) if ss else 0
    countries = sorted(set(s.country for s in ss.ranked_sites)) if ss else []
    budget_total = budget.total_program_cost_usd if budget else 0
    budget_savings = budget.savings_vs_baseline_usd if budget else 0
    budget_savings_pct = budget.savings_vs_baseline_pct if budget else 0
    exception_count = len(exceptions)

    html = doc_header("Site Activation — Executive Summary",
                       "Phase III Clinical Trial Activation Package")
    html += doc_meta(state)

    html += f"""
<h2>Activation Outcome</h2>
<table>
  <tr><th>Metric</th><th>Value</th></tr>
  <tr><td>Sites Activated</td><td><strong>{site_count}</strong></td></tr>
  <tr><td>Countries</td><td>{', '.join(countries)}</td></tr>
  <tr><td>Total Program Budget</td><td>${budget_total:,.0f}</td></tr>
  <tr><td>CRO Baseline Estimate</td><td>${budget_total + budget_savings:,.0f}</td></tr>
  <tr><td>Projected Savings</td><td><strong>${budget_savings:,.0f} ({budget_savings_pct:.1f}%)</strong></td></tr>
  <tr><td>Exceptions Resolved</td><td>{exception_count}</td></tr>
</table>

<h2>Activation Workflow</h2>
<p>Six AI agents coordinated the activation under human supervision:</p>
<ul>
  <li><strong>Site Selection Agent</strong> — Ranked {site_count} sites across {len(countries)} countries from the Avacare Network</li>
  <li><strong>Feasibility Agent</strong> — Assessed portfolio feasibility and risk concentration</li>
  <li><strong>Contract Agent</strong> — Generated CTA redlines per site, escalated complex deviations for legal review</li>
  <li><strong>Budget Agent</strong> — Calculated per-site budgets against GrantPlan benchmarks ({budget_savings_pct:.1f}% under CRO baseline)</li>
  <li><strong>Regulatory Agent</strong> — Built country-specific submission packets for {len(countries)} authorities</li>
  <li><strong>IRB Agent</strong> — Prepared localized informed consent forms across all countries</li>
</ul>

<h2>Next Steps</h2>
<ol>
  <li>Review redlined CTAs and route to DocuSign for execution</li>
  <li>Send opening budget proposals to each site's finance contact</li>
  <li>File regulatory submissions with respective authorities</li>
  <li>Distribute ICFs to ethics committees for approval</li>
</ol>

<h2>Package Contents</h2>
<p>This activation package includes:</p>
<ul>
  <li>Site selection rankings and feasibility report</li>
  <li>{site_count} redlined Clinical Trial Agreements</li>
  <li>Per-site budget breakdowns with benchmark variance analysis</li>
  <li>{len(countries)} country-specific regulatory submission packets</li>
  <li>Localized ICFs across all countries and required languages</li>
  <li>Complete audit trail of decisions and exceptions</li>
</ul>
"""
    html += doc_footer(state.get("activation_id", ""))
    return ("00_executive_summary.html", html)
