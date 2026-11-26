from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from app.agents.state import AgentState
from app.core.llm import ModelTier, get_llm

class RoutingDecision(BaseModel):
    intent: str = Field(
        ...,
        description="One of: 'tailor_resume' (if job posting / JD is provided), 'cold_outreach' (if pitching a client or company), 'context_query' (asking about experience/projects/profile), 'general_chat'",
    )
    target_role: str = Field(
        default="master",
        description="Detected role category: 'ai', 'fullstack', 'mobile', or 'master'",
    )
    summary_of_task: str = Field(..., description="Concise 1-sentence summary of the task")

ROUTER_SYSTEM_PROMPT = """You are the Lead Orchestrator for PicketAI, an autonomous agent system for AI Engineer & Full-Stack Developer Samarth Patki.
Your job is to analyze incoming user requests and route them to the optimal specialized worker agent.

ROUTING CRITERIA:
1. 'tailor_resume': User wants to adapt, tailor, or customize a resume for a specific job description or role.
2. 'cold_outreach': User wants to pitch a client, draft a cold email, propose services, or reach out to a company.
3. 'context_query': User is querying Samarth's background, past projects, case studies, or tech stack.
4. 'general_chat': Standard conversational greeting or general questions.

TARGET ROLE DETECTION:
- If the target is AI/ML/LLM/RAG -> target_role='ai'
- If Web/Frontend/Backend/Fullstack/MERN/PERN -> target_role='fullstack'
- If Android/Flutter/Mobile/Kotlin/iOS -> target_role='mobile'
- Otherwise -> target_role='master'
"""

async def orchestrator_node(state: AgentState) -> dict:
    """
    Cost-effective SLM supervisor node that classifies intent and determines graph routing.
    """
    messages = state.get("messages", [])
    last_user_message = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage) or msg.type == "human":
            last_user_message = msg.content
            break

    # If job_description or company_name was passed explicitly in state
    if state.get("job_description"):
        last_user_message += f"\nJob Description:\n{state['job_description']}"

    llm = get_llm(tier=ModelTier.ROUTER, temperature=0.0)
    structured_router = llm.with_structured_output(RoutingDecision)

    try:
        decision: RoutingDecision = await structured_router.ainvoke([
            SystemMessage(content=ROUTER_SYSTEM_PROMPT),
            HumanMessage(content=last_user_message or "Hello"),
        ])
        intent = decision.intent
        role = decision.target_role or state.get("target_role", "master")
    except Exception:
        # Graceful fallback heuristic if LLM schema fails
        intent = "tailor_resume" if state.get("job_description") else "context_query"
        role = state.get("target_role", "master")

    # Determine next node in graph
    if intent in ("tailor_resume", "cold_outreach", "context_query"):
        next_agent = "context_agent"
    else:
        next_agent = "__end__"

    return {
        "intent": intent,
        "target_role": role,
        "next_agent": next_agent,
    }
