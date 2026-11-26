import logging
from langchain_core.messages import HumanMessage, SystemMessage
from app.agents.state import AgentState
from app.core.llm import ModelTier, get_llm

logger = logging.getLogger(__name__)

RESUME_TAILOR_PROMPT = """You are an Expert Technical Resume Strategist and LaTeX Engineer for Samarth Patki.
Your goal is to tailor Samarth's LaTeX resume to achieve maximum ATS keyword match and relevance for the provided Job Description (JD).

RULES:
1. Ground every claim strictly in Samarth's verified background and projects:
   - Projects to draw from: Enterprise Multimodal Ingestion Pipeline (Admin Panel for AI), ReportsVault (Legal AI), Kisan Setu AI, WashAgents (IoT), FinSense, StoryLoomTV.
   - Core metrics to keep: 35% latency reduction, 25% cost reduction, 10k+ monthly diagnostics at Indus Health Plus, University Topper Rank 1.
2. LATEX INTEGRITY:
   - Preserve all LaTeX document structure, preamble, formatting commands, and macros (\\resumeSubheading, \\resumeProjectHeading, \\resumeItem).
   - Escape special LaTeX characters properly (e.g. use \\& instead of &, use \\% instead of %, use \\_ instead of _).
   - Keep the resume concise and targeted for a 1-page fit.
3. OUTPUT FORMAT:
   - Return the complete, updated LaTeX code ready for pdflatex compilation.
"""

async def resume_agent_node(state: AgentState) -> dict:
    """
    Cognitive-heavy LLM worker node that tailors the LaTeX resume for the target Job Description.
    """
    job_description = state.get("job_description", "")
    retrieved_context = state.get("retrieved_context", "")
    template = state.get("resume_template", "")

    prompt = f"""Target Job Description:
{job_description}

Verified Candidate Context & Case Studies:
{retrieved_context}

Base LaTeX Template to Tailor:
```latex
{template}
```

Please tailor the experience bullet points, highlighted projects, and skills to align directly with the Job Description while preserving compilable LaTeX syntax."""

    llm = get_llm(tier=ModelTier.REASONING, temperature=0.1)
    response = await llm.ainvoke([
        SystemMessage(content=RESUME_TAILOR_PROMPT),
        HumanMessage(content=prompt),
    ])

    return {
        "generated_output": response.content,
        "next_agent": "__end__",
    }
