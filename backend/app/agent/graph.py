"""
NyaayPath — LangGraph Graph Builder

Constructs and compiles the StateGraph that orchestrates the
agent's INTAKE → ANALYSIS → GUIDANCE flow.
"""

from langgraph.graph import StateGraph, START, END

from app.agent.state import AgentState
from app.agent.nodes import (
    router_node,
    route_by_phase,
    intake_node,
    check_intake_complete,
    analysis_node,
    guidance_node,
)


def build_graph():
    """
    Build the NyaayPath agent graph.

    Flow:
      START → router →  intake  → (complete?) → analysis → END
                     →  analysis → END
                     →  guidance → END
    """
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("router", router_node)
    graph.add_node("intake", intake_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("guidance", guidance_node)

    # START always goes to router first
    graph.add_edge(START, "router")

    # Router decides which node based on current_phase
    graph.add_conditional_edges("router", route_by_phase, {
        "intake": "intake",
        "analysis": "analysis",
        "guidance": "guidance",
    })

    # After intake, check if all fields collected
    graph.add_conditional_edges("intake", check_intake_complete, {
        "continue_intake": END,      # Still collecting → return and wait
        "start_analysis": "analysis", # All fields done → auto-analyze
    })

    # Analysis and guidance always end (return response to user)
    graph.add_edge("analysis", END)
    graph.add_edge("guidance", END)

    return graph.compile()


# Compile once at module level for reuse across requests
agent_graph = build_graph()
