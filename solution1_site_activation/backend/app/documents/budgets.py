from html import escape
from .base import doc_header, doc_footer, doc_meta


def generate_budget_summary(state: dict) -> tuple[str, str]:
    """Program-level budget summary with site totals."""

    budget = state.get("budget")
    if not budget:
        return ("03_budgets/budget_summary.html", "<p>No budget data.</p>")

    html = doc_header("Budget Summary", "Program-Level Cost Overview")
    html += doc_meta(state)

    savings_color = "green" if budget.savings_vs_baseline_usd > 0 else "red"

    html += f"""
<h2>Program Financial Overview</h2>
<table>
  <tr><th>Metric</th><th>Value</th></tr>
  <tr><td>Total Program Cost</td><td><strong>${budget.total_program_cost_usd:,.0f}</strong></td></tr>
  <tr><td>CRO Baseline Estimate</td><td>${budget.cro_baseline_cost_usd:,.0f}</td></tr>
  <tr><td>Projected Savings</td>
      <td><strong class="badge badge-{savings_color}">${budget.savings_vs_baseline_usd:,.0f} ({budget.savings_vs_baseline_pct:.1f}%)</strong></td></tr>
</table>

<h2>Summary</h2>
<p>{escape(budget.summary)}</p>

<h2>Per-Site Cost Overview</h2>
<table>
  <tr><th>Site</th><th>Country</th><th>Total Cost</th><th>Variance vs Benchmark</th></tr>
"""

    for sb in budget.site_budgets:
        var_pct = sb.variance_from_benchmark_pct
        var_class = "green" if var_pct <= 0 else "amber" if var_pct <= 10 else "red"
        var_sign = "+" if var_pct > 0 else ""
        html += f"""
  <tr>
    <td><strong>{escape(sb.site_name)}</strong></td>
    <td>{escape(sb.country)}</td>
    <td>${sb.total_cost_usd:,.0f}</td>
    <td><span class="badge badge-{var_class}">{var_sign}{var_pct:.1f}%</span></td>
  </tr>"""

    html += "</table>"
    html += doc_footer(state.get("activation_id", ""))
    return ("03_budgets/budget_summary.html", html)


def generate_budget_detail(state: dict) -> tuple[str, str]:
    """Per-site procedure-level budget breakdowns."""

    budget = state.get("budget")
    if not budget:
        return ("03_budgets/budget_detail.html", "<p>No budget data.</p>")

    html = doc_header("Budget Detail", "Per-Site Procedure Cost Breakdown")
    html += doc_meta(state)

    for sb in budget.site_budgets:
        var_pct = sb.variance_from_benchmark_pct
        var_class = "green" if var_pct <= 0 else "amber" if var_pct <= 10 else "red"
        var_sign = "+" if var_pct > 0 else ""

        html += f"""
<h2>{escape(sb.site_name)} <span class="badge badge-{var_class}">{var_sign}{var_pct:.1f}% vs benchmark</span></h2>
<p><strong>Country:</strong> {escape(sb.country)} &nbsp;|&nbsp; <strong>Total:</strong> ${sb.total_cost_usd:,.0f}</p>
<table>
  <tr><th>Procedure</th><th>Qty</th><th>Unit Cost</th><th>Total</th><th>Benchmark</th><th>Variance</th></tr>"""

        for proc in sb.procedure_breakdown:
            pvar = proc.variance_pct
            pvar_class = "green" if pvar <= 0 else "amber" if pvar <= 10 else "red"
            pvar_sign = "+" if pvar > 0 else ""
            html += f"""
  <tr>
    <td>{escape(proc.procedure_name)}</td>
    <td>{proc.quantity}</td>
    <td>${proc.unit_cost_usd:,.0f}</td>
    <td>${proc.total_usd:,.0f}</td>
    <td>${proc.benchmark_median_usd:,.0f}</td>
    <td><span class="badge badge-{pvar_class}">{pvar_sign}{pvar:.1f}%</span></td>
  </tr>"""

        html += "</table>"

    html += doc_footer(state.get("activation_id", ""))
    return ("03_budgets/budget_detail.html", html)
