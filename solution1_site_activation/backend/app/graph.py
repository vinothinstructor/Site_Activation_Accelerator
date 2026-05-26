"""
LangGraph supervisor — Phase 3.

Topology (per PHASE3_DESIGN.md §2.1):
  START → site_selection → [feasibility, contract, budget, regulatory] (parallel via Send)
       → irb → END

The post_step_hook is NOT a LangGraph native hook in 1.x. Instead, version
increment and KPI recomputation are performed in the router's _merge_delta()
function after each state delta is applied. See PHASE3A_NOTES.md for details.
"""

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import Send

from app.agents.budget import BudgetAgent
from app.agents.contract import ContractAgent
from app.agents.feasibility import FeasibilityAgent
from app.agents.irb import IRBAgent
from app.agents.regulatory import RegulatoryAgent
from app.agents.site_selection import SiteSelectionAgent
from app.state.types import ActivationState


def build_graph():
    graph = StateGraph(ActivationState)

    # Instantiate each agent ONCE — reused across activations (stateless across invocations)
    graph.add_node("site_selection", SiteSelectionAgent())
    graph.add_node("feasibility", FeasibilityAgent())
    graph.add_node("contract", ContractAgent())
    graph.add_node("budget", BudgetAgent())
    graph.add_node("regulatory", RegulatoryAgent())
    graph.add_node("irb", IRBAgent())

    graph.set_entry_point("site_selection")

    # Fan-out via Send API — true parallel execution
    graph.add_conditional_edges(
        "site_selection",
        lambda state: [
            Send("feasibility", state),
            Send("contract", state),
            Send("budget", state),
            Send("regulatory", state),
        ],
    )

    # Implicit join — LangGraph waits for all four before invoking irb
    graph.add_edge("feasibility", "irb")
    graph.add_edge("contract", "irb")
    graph.add_edge("budget", "irb")
    graph.add_edge("regulatory", "irb")

    graph.add_edge("irb", END)

    return graph.compile(checkpointer=MemorySaver())
