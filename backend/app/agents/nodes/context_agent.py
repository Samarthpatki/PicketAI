import logging
from app.agents.state import AgentState
from app.context_layer.service import ContextService
from app.core.config import settings
from app.db.session import db_manager

logger = logging.getLogger(__name__)

async def context_agent_node(state: AgentState) -> dict:
    """
    The Context Librarian node.
    Extracts relevant case studies and LaTeX templates from the MongoDB Knowledge Base
    and injects verified metrics and details into the state for downstream workers.
    """
    target_role = state.get("target_role", "master")
    intent = state.get("intent", "context_query")

    db = db_manager.get_database(settings.DATABASE_NAME)
    service = ContextService(db)

    # 1. Fetch compact context digest (Profile + Ingestion Pipeline + Kisan Setu + Other projects)
    digest = await service.get_compact_context_digest(target_role=target_role)

    # 2. Fetch target LaTeX resume template if tailoring resume
    resume_template = None
    if intent == "tailor_resume":
        resume_template = await service.get_resume_template(role=target_role)

    # Determine next worker agent
    if intent == "tailor_resume":
        next_agent = "resume_agent"
    elif intent == "cold_outreach":
        next_agent = "outreach_agent"
    else:
        next_agent = "__end__"

    return {
        "retrieved_context": digest,
        "resume_template": resume_template,
        "next_agent": next_agent,
        "generated_output": digest if intent == "context_query" else None,
    }
