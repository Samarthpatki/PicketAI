from langgraph.graph import END, StateGraph
from app.agents.nodes.context_agent import context_agent_node
from app.agents.nodes.orchestrator import orchestrator_node
from app.agents.nodes.outreach_agent import outreach_agent_node
from app.agents.nodes.resume_agent import resume_agent_node
from app.agents.state import AgentState

def route_orchestrator(state: AgentState) -> str:
    next_agent = state.get("next_agent", "__end__")
    if next_agent == "context_agent":
        return "context_agent"
    return END

def route_context_agent(state: AgentState) -> str:
    next_agent = state.get("next_agent", "__end__")
    if next_agent == "resume_agent":
        return "resume_agent"
    elif next_agent == "outreach_agent":
        return "outreach_agent"
    return END

def create_picket_agent_graph():
    """
    Constructs and compiles the PicketAI multi-agent LangGraph workflow.
    """
    builder = StateGraph(AgentState)

    # 1. Add Agent Nodes
    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("context_agent", context_agent_node)
    builder.add_node("resume_agent", resume_agent_node)
    builder.add_node("outreach_agent", outreach_agent_node)

    # 2. Set Entry Point
    builder.set_entry_point("orchestrator")

    # 3. Add Conditional Routing Edges
    builder.add_conditional_edges(
        "orchestrator",
        route_orchestrator,
        {
            "context_agent": "context_agent",
            END: END,
        },
    )

    builder.add_conditional_edges(
        "context_agent",
        route_context_agent,
        {
            "resume_agent": "resume_agent",
            "outreach_agent": "outreach_agent",
            END: END,
        },
    )

    # 4. Leaf nodes terminate execution
    builder.add_edge("resume_agent", END)
    builder.add_edge("outreach_agent", END)

    return builder.compile()

picket_graph = create_picket_agent_graph()
