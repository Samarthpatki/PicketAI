import logging
from langchain_core.messages import HumanMessage, SystemMessage
from app.agents.state import AgentState
from app.core.llm import ModelTier, get_llm

logger = logging.getLogger(__name__)

OUTREACH_PROMPT = """You are an Elite B2B Client Outreach Strategist writing personalized cold emails on behalf of Samarth Patki.
Samarth is a Fullstack AI Engineer specializing in production Multi-Agent Workflows (LangGraph), RAG pipelines, and Web/Mobile systems.

PITCH STRATEGY & RELEVANT CASE STUDIES:
- If client needs AI document processing / media pipelines: Highlight the "Enterprise Multimodal Ingestion Pipeline" (parsing PDF/DOCX/Audio/Video/YT/Zoom into RAG).
- If client is in AgriTech / Rural / Decision Intelligence: Highlight "Kisan Setu AI" (voice-first agronomic yield diagnostics).
- If client needs Agentic / Legal / SaaS: Highlight "ReportsVault" (LangGraph multi-agent legal analysis, cutting latency 35% & costs 25%).
- If client is IoT / Mobile: Highlight "WashAgents" (MQTT + Flutter + Agentic scheduling) or "FinSense".

EMAIL STRUCTURE:
1. Hook: Specific observation about their business or domain problem.
2. Value Proposition & Social Proof: 1-2 sentence reference to a directly relevant project with concrete metrics.
3. Low-Friction Call-to-Action (CTA): Suggest a brief 10-15 min discovery chat or a custom demo walkthrough.
4. Keep it concise (under 150 words), conversational, direct, and non-salesy.
"""

async def outreach_agent_node(state: AgentState) -> dict:
    """
    Cognitive-heavy LLM worker node that generates personalized, high-converting cold outreach proposals.
    """
    company_name = state.get("company_name", "Target Client")
    client_domain = state.get("client_domain", "Tech")
    retrieved_context = state.get("retrieved_context", "")
    
    messages = state.get("messages", [])
    user_notes = messages[-1].content if messages else ""

    prompt = f"""Target Company / Client: {company_name}
Domain / Focus: {client_domain}
Additional User Notes: {user_notes}

Verified Case Studies & Background:
{retrieved_context}

Please draft a compelling, hyper-personalized cold outreach email that pitches Samarth's capabilities relevant to this client."""

    llm = get_llm(tier=ModelTier.REASONING, temperature=0.3)
    response = await llm.ainvoke([
        SystemMessage(content=OUTREACH_PROMPT),
        HumanMessage(content=prompt),
    ])

    return {
        "generated_output": response.content,
        "next_agent": "__end__",
    }
