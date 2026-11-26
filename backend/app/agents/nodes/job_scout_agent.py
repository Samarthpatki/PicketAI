import logging
import re
from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from app.core.llm import ModelTier, invoke_with_retry_and_fallback

logger = logging.getLogger("picketai.job_scout")


class ExtractedJobItem(BaseModel):
    title: str
    location: str = "Remote / Flexible"
    department: str | None = None
    job_url: str
    description_summary: str = Field(..., description="Concise summary of the role requirements")
    match_score: int = Field(..., ge=0, le=100, description="0-100 fit score against Samarth's profile")
    recommended_resume: str = Field(..., description="Best resume track: 'ai', 'fullstack', 'mobile', or 'master'")
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    fit_summary: str = Field(..., description="1-2 sentence rationale explaining the match score")


class JobMatchBatch(BaseModel):
    jobs: list[ExtractedJobItem] = Field(default_factory=list)


class SkillBridgePlan(BaseModel):
    transferable_angles: list[str] = Field(..., description="How Samarth's existing projects already cover or relate to these skills")
    upskill_plan: list[dict[str, str]] = Field(..., description="List of {'skill': ..., 'action': ...} 30-min crash-course / mini-project steps")
    resume_positioning_tip: str = Field(..., description="Specific advice on how to frame this on the resume")


SCOUT_SYSTEM_PROMPT = """You are Agent 1 (Job Scout & Matcher) for PicketAI, operating on behalf of Samarth Patki.
Your task is to evaluate job openings from a target company against Samarth's verified Knowledge Base (profile, 20+ projects, 4 specialized tracks: AI, Full-Stack, Mobile, Master).

CRITICAL DATA INTEGRITY RULES:
1. NEVER invent or hallucinate jobs or URLs. Every returned job MUST come directly from the provided scraped job list or extracted page links.
2. Score strictly and realistically (0-100) based on Samarth's actual skills:
   - High Fit (75-100): AI/GenAI Engineer (LangGraph, LangChain, RAG, FastAPI, Python), Full-Stack (Next.js, React, TypeScript, Node.js, MongoDB/PostgreSQL), Mobile (Flutter, Android/Kotlin, Jetpack Compose).
   - Medium Fit (50-74): Adjacent backend, cloud, or software engineering roles with partial stack overlap.
   - Low Fit (<50): Unrelated roles (e.g., Sales, HR, Legal Counsel, Hardware Embedded, Staff 10+ yrs).
3. Select `recommended_resume`: 'ai', 'fullstack', 'mobile', or 'master'.
4. Extract `matched_skills` (skills Samarth has) and `missing_skills` (skills requested in JD that Samarth should highlight/upskill).
5. Return up to 15 of the most relevant engineering/AI/product roles found.
"""


def _deterministic_score_fallback(company_name: str, jobs: list[dict[str, Any]]) -> list[ExtractedJobItem]:
    """Fallback scorer when external LLM APIs hit daily quota or transient 503 errors."""
    samarth_skills = [
        "Python", "FastAPI", "LangChain", "LangGraph", "RAG", "AI", "LLM", "TypeScript",
        "React", "Next.js", "Node.js", "MongoDB", "PostgreSQL", "Flutter", "Android", "Kotlin", "Docker",
    ]
    scored = []
    for j in jobs[:15]:
        text = f"{j.get('title', '')} {j.get('description', '')}".lower()
        matched = [s for s in samarth_skills if s.lower() in text]
        score = min(92, 50 + len(matched) * 7)
        track = (
            "ai"
            if any(k in text for k in ("ai", "llm", "ml", "rag", "agent"))
            else ("mobile" if any(k in text for k in ("android", "flutter", "mobile", "kotlin")) else "fullstack")
        )
        scored.append(
            ExtractedJobItem(
                title=j["title"],
                location=j.get("location", "Remote / Flexible"),
                department=j.get("department"),
                job_url=j["job_url"],
                description_summary=(j.get("description") or "")[:240],
                match_score=score,
                recommended_resume=track,
                matched_skills=matched[:8],
                missing_skills=[],
                fit_summary=f"Matched {len(matched)} core skills for {j['title']} at {company_name} (offline fallback matcher).",
            )
        )
    return scored


def _extract_custom_jobs_fallback(company_name: str, raw_content: str) -> list[ExtractedJobItem]:
    """Extracts job-like links from scraped custom page content when LLM quota is exhausted."""
    links = re.findall(r"- \[(.*?)\]\((https?://[^\)]+)\)", raw_content)
    job_pattern = re.compile(
        r"\b(engineer|developer|architect|analyst|scientist|manager|lead|intern|consultant|specialist|ai|ml|data|full\s*stack|fullstack|backend|frontend|mobile|android|flutter|python|java)\b",
        re.IGNORECASE,
    )
    skip_labels = ("skip to", "sign in", "log in", "français", "español", "deutsch", "cookie", "privacy")
    candidates = []
    for label, url in links:
        lower_label = label.lower()
        lower_url = url.lower()
        if any(s in lower_label for s in skip_labels):
            continue
        if job_pattern.search(label) or "/job/" in lower_url:
            if len(label) <= 120:
                candidates.append({"title": label, "job_url": url, "description": label, "location": "See Portal"})
    return _deterministic_score_fallback(company_name, candidates)


async def score_structured_jobs(
    company_name: str,
    raw_jobs: list[dict[str, Any]],
    candidate_context: str,
) -> list[ExtractedJobItem]:
    """
    Evaluates pre-structured ATS jobs (Greenhouse/Lever/Ashby) against Samarth's Context Layer.
    """
    if not raw_jobs:
        return []

    if len(raw_jobs) > 30:
        tech_keywords = (
            "ai", "ml", "machine learning", "engineer", "developer", "fullstack", "full-stack",
            "full stack", "backend", "frontend", "mobile", "android", "flutter", "python",
            "typescript", "react", "next", "software", "agent", "llm", "rag", "data",
        )
        filtered = [j for j in raw_jobs if any(k in j["title"].lower() for k in tech_keywords)]
        candidates = filtered[:25] if filtered else raw_jobs[:20]
    else:
        candidates = raw_jobs[:25]

    jobs_payload = []
    for idx, j in enumerate(candidates, 1):
        desc_snip = (j.get("description") or "")[:900]
        jobs_payload.append(
            f"[{idx}] Title: {j['title']} | Location: {j.get('location')} | Dept: {j.get('department')} | URL: {j['job_url']}\n"
            f"Description: {desc_snip}\n"
        )

    prompt = f"""Company: {company_name}

=== SAMARTH PATKI VERIFIED CONTEXT ===
{candidate_context[:5000]}

=== SCRAPED OPEN ROLES ===
{"".join(jobs_payload)}

Evaluate and score the relevant roles (prioritize AI, Full-Stack, Mobile, Software Engineering)."""

    try:
        result: JobMatchBatch = await invoke_with_retry_and_fallback(
            messages=[SystemMessage(content=SCOUT_SYSTEM_PROMPT), HumanMessage(content=prompt)],
            primary_tier=ModelTier.ROUTER,
            temperature=0.0,
            structured_schema=JobMatchBatch,
        )
        return result.jobs
    except Exception as e:
        logger.warning(f"[JobScout] LLM scoring unavailable ({e}); using deterministic keyword matcher fallback.")
        return _deterministic_score_fallback(company_name, candidates)


async def extract_and_score_custom_page(
    company_name: str,
    careers_url: str,
    raw_content: str,
    candidate_context: str,
) -> list[ExtractedJobItem]:
    """
    Extracts open roles from a custom HTML/JS career page and scores them against Samarth's Context Layer.
    """
    if not raw_content.strip():
        return []

    prompt = f"""Company: {company_name}
Careers Page URL: {careers_url}

=== SAMARTH PATKI VERIFIED CONTEXT ===
{candidate_context[:4500]}

=== SCRAPED CAREERS PAGE CONTENT & LINKS ===
{raw_content[:12000]}

Extract ONLY real, verified job openings present in the scraped content/links above (do NOT invent URLs). Score each against Samarth's profile."""

    try:
        result: JobMatchBatch = await invoke_with_retry_and_fallback(
            messages=[SystemMessage(content=SCOUT_SYSTEM_PROMPT), HumanMessage(content=prompt)],
            primary_tier=ModelTier.ROUTER,
            temperature=0.0,
            structured_schema=JobMatchBatch,
        )
        return result.jobs
    except Exception as e:
        logger.warning(f"[JobScout] Custom page LLM unavailable ({e}); using deterministic link extractor fallback.")
        return _extract_custom_jobs_fallback(company_name, raw_content)


async def generate_skill_bridge(
    job_title: str,
    company_name: str,
    missing_skills: list[str],
    candidate_context: str,
) -> SkillBridgePlan:
    """
    Skill Gap Bridge ("Get It Done"):
    Generates transferable project angles from Samarth's existing work + a fast upskill action plan.
    """
    prompt = f"""Target Role: {job_title} at {company_name}
Missing / New Skills Flagged: {', '.join(missing_skills) if missing_skills else 'None specified'}

=== SAMARTH PATKI VERIFIED CONTEXT ===
{candidate_context[:5000]}

Provide:
1. Transferable angles: How Samarth's existing systems (Admin Panel AI Ingestion Pipeline, Kisan Setu AI, ReportsVault, WashAgents, FinSense) demonstrate adjacent mastery.
2. Fast upskill plan: Concrete 30-60 minute hands-on steps to close each missing skill gap.
3. A 1-2 sentence resume positioning tip."""

    return await invoke_with_retry_and_fallback(
        messages=[
            SystemMessage(content="You are an elite technical career strategist helping Samarth Patki close skill gaps rapidly."),
            HumanMessage(content=prompt),
        ],
        primary_tier=ModelTier.ROUTER,
        temperature=0.2,
        structured_schema=SkillBridgePlan,
    )
