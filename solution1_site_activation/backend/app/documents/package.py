import io
import zipfile
from .executive_summary import generate_executive_summary
from .site_rankings import generate_site_rankings
from .feasibility_report import generate_feasibility_report
from .contracts import generate_all_contracts
from .budgets import generate_budget_summary, generate_budget_detail
from .regulatory import generate_all_regulatory
from .icf import generate_all_icfs
from .audit_trail import generate_audit_trail
from .readme import generate_readme


def build_activation_package(state: dict) -> bytes:
    """Build a ZIP archive containing all activation documents."""

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        docs: list[tuple[str, str]] = []

        docs.append(generate_executive_summary(state))
        docs.append(generate_site_rankings(state))
        docs.append(generate_feasibility_report(state))
        docs.extend(generate_all_contracts(state))
        docs.append(generate_budget_summary(state))
        docs.append(generate_budget_detail(state))
        docs.extend(generate_all_regulatory(state))
        docs.extend(generate_all_icfs(state))
        docs.append(generate_audit_trail(state))
        docs.append(generate_readme(state))

        for path, content in docs:
            zf.writestr(path, content.encode("utf-8"))

    return buf.getvalue()
