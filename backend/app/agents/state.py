from typing import Annotated, Any
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    # Core conversational history with LangGraph message reducer
    messages: Annotated[list[BaseMessage], add_messages]
    
    # Context & User Attributes
    user_id: str
    target_role: str  # "master", "ai", "fullstack", "mobile"
    
    # Intent & Routing Controls
    intent: str  # "context_query", "tailor_resume", "cold_outreach", "general_chat"
    next_agent: str
    
    # Input payloads
    job_description: str | None
    client_domain: str | None
    company_name: str | None
    
    # Intermediate & Output artifacts
    retrieved_context: str | None
    resume_template: str | None
    generated_output: str | None
    metadata: dict[str, Any]
