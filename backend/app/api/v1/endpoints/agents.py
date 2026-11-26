import logging
from typing import Any
from fastapi import APIRouter, HTTPException, status
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from app.agents.graph import picket_graph

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["Multi-Agent Orchestrator"])

class AgentChatRequest(BaseModel):
    message: str = Field(..., description="User query or command for the agent orchestrator")
    target_role: str = Field("master", description="Role focus: master, ai, fullstack, mobile")
    user_id: str = "samarth"

class TailorResumeRequest(BaseModel):
    job_description: str = Field(..., min_length=20, description="Full text of the target job posting")
    target_role: str = Field("master", description="Target role category: ai, fullstack, mobile, master")
    company_name: str | None = None
    user_id: str = "samarth"

class ColdOutreachRequest(BaseModel):
    company_name: str = Field(..., description="Name of the company or prospective client")
    client_domain: str = Field(..., description="Industry or focus area (e.g. HealthTech, AgriTech, SaaS)")
    notes: str = Field("", description="Specific observations or requirements from client profile")
    target_role: str = Field("master", description="Pitch positioning: ai, fullstack, mobile")
    user_id: str = "samarth"

def handle_agent_error(e: Exception) -> HTTPException:
    error_str = str(e)
    logger.error(f"Agent workflow error: {error_str}", exc_info=True)
    if "API key" in error_str or "api_key" in error_str or isinstance(e, ValueError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AI Provider API Key is not configured. Please add GOOGLE_API_KEY=your_key in your backend/.env file to activate AI capabilities.",
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Agent workflow execution error: {error_str}",
    )

@router.post("/chat", status_code=status.HTTP_200_OK)
async def chat_with_agents(payload: AgentChatRequest):
    """
    Executes the multi-agent LangGraph workflow for an arbitrary user query.
    The SLM orchestrator determines intent and dispatches to specialized nodes.
    """
    initial_state = {
        "messages": [HumanMessage(content=payload.message)],
        "user_id": payload.user_id,
        "target_role": payload.target_role,
        "intent": "general_chat",
        "next_agent": "orchestrator",
        "job_description": None,
        "client_domain": None,
        "company_name": None,
        "retrieved_context": None,
        "resume_template": None,
        "generated_output": None,
        "metadata": {},
    }

    try:
        final_state = await picket_graph.ainvoke(initial_state)
        return {
            "status": "success",
            "intent": final_state.get("intent"),
            "target_role": final_state.get("target_role"),
            "output": final_state.get("generated_output"),
        }
    except Exception as e:
        raise handle_agent_error(e)

@router.post("/tailor-resume", status_code=status.HTTP_200_OK)
async def tailor_resume(payload: TailorResumeRequest):
    """
    Directly triggers the Resume Tailor Agent:
    Retrieves the targeted LaTeX template from Knowledge Base and adapts experience & projects
    specifically to match the provided Job Description.
    """
    initial_state = {
        "messages": [HumanMessage(content=f"Tailor my resume for this JD: {payload.job_description}")],
        "user_id": payload.user_id,
        "target_role": payload.target_role,
        "intent": "tailor_resume",
        "next_agent": "context_agent",
        "job_description": payload.job_description,
        "client_domain": None,
        "company_name": payload.company_name,
        "retrieved_context": None,
        "resume_template": None,
        "generated_output": None,
        "metadata": {},
    }

    try:
        final_state = await picket_graph.ainvoke(initial_state)
        return {
            "status": "success",
            "target_role": final_state.get("target_role"),
            "tailored_latex_resume": final_state.get("generated_output"),
        }
    except Exception as e:
        raise handle_agent_error(e)

@router.post("/cold-outreach", status_code=status.HTTP_200_OK)
async def generate_cold_outreach(payload: ColdOutreachRequest):
    """
    Directly triggers the Cold Outreach Agent:
    Synthesizes relevant verified projects (Ingestion Pipeline, Kisan Setu, FinSense)
    into a personalized, high-converting B2B outreach email.
    """
    user_prompt = f"Draft cold outreach for {payload.company_name} ({payload.client_domain}). Notes: {payload.notes}"
    initial_state = {
        "messages": [HumanMessage(content=user_prompt)],
        "user_id": payload.user_id,
        "target_role": payload.target_role,
        "intent": "cold_outreach",
        "next_agent": "context_agent",
        "job_description": None,
        "client_domain": payload.client_domain,
        "company_name": payload.company_name,
        "retrieved_context": None,
        "resume_template": None,
        "generated_output": None,
        "metadata": {},
    }

    try:
        final_state = await picket_graph.ainvoke(initial_state)
        return {
            "status": "success",
            "company_name": payload.company_name,
            "cold_email_draft": final_state.get("generated_output"),
        }
    except Exception as e:
        raise handle_agent_error(e)
