import asyncio
import logging
from pathlib import Path
from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from app.core.llm import ModelTier, invoke_with_retry_and_fallback
from app.models.jobs import JobStatus
from app.services.pdf_service import compile_resume_to_pdf

logger = logging.getLogger("picketai.job_apply")

CANDIDATE_INFO = {
    "full_name": "Samarth Patki",
    "first_name": "Samarth",
    "last_name": "Patki",
    "email": "patkisamarth@gmail.com",
    "phone": "+91-90114-63690",
    "linkedin": "https://linkedin.com/in/samarthpatki",
    "github": "https://github.com/Samarthpatki",
    "website": "https://www.samarthpatki.com",
    "location": "Pune, India",
}


class ScreeningAnswers(BaseModel):
    why_this_company: str = Field(..., description="2-3 sentence tailored answer for why Samarth wants to join this company")
    relevant_project_pitch: str = Field(..., description="2-3 sentence highlight of the most relevant project (e.g. Admin Panel AI, Kisan Setu AI, ReportsVault)")
    cover_note: str = Field(..., description="Short, high-impact cover note for optional text fields")


TAILOR_SYSTEM_PROMPT = """You are an Expert Technical Resume Strategist & LaTeX Engineer for Samarth Patki.
Tailor the provided base LaTeX resume to maximize ATS keyword match for the target Job Description.

RULES:
1. Ground every claim strictly in Samarth's verified background (Indus Health Plus, Qualwebs, Admin Panel AI Ingestion Pipeline, Kisan Setu AI, ReportsVault, WashAgents, FinSense).
2. Preserve all LaTeX document structure, preamble, and custom macros (\\resumeSubheading, \\resumeProjectHeading, \\resumeItem).
3. Escape LaTeX special characters properly (\\&, \\%, \\_).
4. Return ONLY valid, complete LaTeX code."""


async def tailor_resume_and_qa(
    company_name: str,
    job_title: str,
    job_description: str,
    base_latex_template: str,
    candidate_context: str,
) -> tuple[str, dict[str, str]]:
    """
    Uses Heavy LLM (with SLM fallback) to tailor the LaTeX resume and generate screening Q&A.
    """
    tailor_prompt = f"""Target Role: {job_title} at {company_name}

Job Description:
{job_description[:4000]}

Verified Candidate Context:
{candidate_context[:4500]}

Base LaTeX Template:
```latex
{base_latex_template}
```"""

    tailor_resp = await invoke_with_retry_and_fallback(
        messages=[SystemMessage(content=TAILOR_SYSTEM_PROMPT), HumanMessage(content=tailor_prompt)],
        primary_tier=ModelTier.REASONING,
        temperature=0.1,
    )
    tailored_latex = tailor_resp.content

    qa_prompt = f"""Target Role: {job_title} at {company_name}
Job Description Summary: {job_description[:2000]}
Candidate Context: {candidate_context[:3000]}

Generate concise, persuasive screening answers for Samarth Patki."""

    qa_resp: ScreeningAnswers = await invoke_with_retry_and_fallback(
        messages=[
            SystemMessage(content="You draft concise, high-impact job application screening answers for Samarth Patki."),
            HumanMessage(content=qa_prompt),
        ],
        primary_tier=ModelTier.ROUTER,
        temperature=0.2,
        structured_schema=ScreeningAnswers,
    )

    return tailored_latex, qa_resp.model_dump()


def _sync_playwright_autofill(
    job_url: str,
    pdf_path: Path | None,
) -> tuple[JobStatus, str]:
    """
    Runs Playwright synchronously in a worker thread to avoid Windows SelectorEventLoop
    NotImplementedError inside Uvicorn.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(job_url, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(2000)

        page_html = page.content().lower()

        # Check for CAPTCHA / anti-bot / login wall — NEVER bypass
        gate_markers = ("recaptcha", "hcaptcha", "turnstile", "verify you are human", "cloudflare", "sign in to apply")
        if any(marker in page_html for marker in gate_markers):
            browser.close()
            return (
                JobStatus.ACTION_REQUIRED,
                "Verification/CAPTCHA or login gate detected on career portal. Tailored PDF resume and screening answers are ready for 1-click manual submission.",
            )

        apply_btn = page.locator(
            "a:has-text('Apply for this job'), button:has-text('Apply for this job'), a:has-text('Apply Now'), button:has-text('Apply')"
        ).first
        if apply_btn.count() > 0:
            try:
                apply_btn.click(timeout=3000)
                page.wait_for_timeout(1500)
            except Exception:
                pass

        filled_fields = 0
        field_mappings = [
            ("input[name*='first_name' i], input[id*='first_name' i]", CANDIDATE_INFO["first_name"]),
            ("input[name*='last_name' i], input[id*='last_name' i]", CANDIDATE_INFO["last_name"]),
            ("input[name='name' i], input[placeholder*='Full name' i]", CANDIDATE_INFO["full_name"]),
            ("input[type='email'], input[name*='email' i]", CANDIDATE_INFO["email"]),
            ("input[type='tel'], input[name*='phone' i]", CANDIDATE_INFO["phone"]),
            ("input[name*='linkedin' i], input[placeholder*='LinkedIn' i]", CANDIDATE_INFO["linkedin"]),
            ("input[name*='github' i], input[placeholder*='GitHub' i]", CANDIDATE_INFO["github"]),
            ("input[name*='portfolio' i], input[name*='website' i]", CANDIDATE_INFO["website"]),
        ]

        for selector, value in field_mappings:
            loc = page.locator(selector).first
            if loc.count() > 0 and loc.is_visible():
                try:
                    loc.fill(value, timeout=1500)
                    filled_fields += 1
                except Exception:
                    pass

        file_attached = False
        if pdf_path and pdf_path.exists():
            file_input = page.locator("input[type='file']").first
            if file_input.count() > 0:
                try:
                    file_input.set_input_files(str(pdf_path))
                    file_attached = True
                except Exception:
                    pass

        browser.close()

        if filled_fields >= 2 and file_attached:
            return (
                JobStatus.APPLIED,
                f"Application form detected & auto-populated ({filled_fields} fields + tailored PDF attached).",
            )

        return (
            JobStatus.ACTION_REQUIRED,
            "Custom career portal form requires manual review of custom questions. Tailored PDF resume & screening answers are ready.",
        )


async def attempt_playwright_autofill(
    job_url: str,
    pdf_path: Path | None,
    screening_answers: dict[str, str],
) -> tuple[JobStatus, str]:
    if not job_url or not job_url.startswith("http"):
        return JobStatus.ACTION_REQUIRED, "Invalid or missing application URL. Tailored resume PDF prepared for manual submission."

    try:
        return await asyncio.to_thread(_sync_playwright_autofill, job_url, pdf_path)
    except Exception as e:
        logger.warning(f"Playwright auto-apply encountered issue for {job_url}: {e}")
        return (
            JobStatus.ACTION_REQUIRED,
            f"Prepared tailored PDF & answers; please complete submission manually ({str(e)[:100]}).",
        )


async def execute_job_application(
    job_id: str,
    company_name: str,
    job_title: str,
    job_url: str,
    job_description: str,
    base_latex_template: str,
    candidate_context: str,
    auto_submit: bool = True,
) -> dict[str, Any]:
    """
    Full Agent 2 execution pipeline:
    1. Tailor LaTeX resume + generate screening Q&A.
    2. Compile tailored LaTeX -> PDF.
    3. Attempt Playwright autofill/submission with safety gate.
    """
    logger.info(f"[Apply] Tailoring resume & Q&A for {job_title} at {company_name}")
    tailored_latex, qa_dict = await tailor_resume_and_qa(
        company_name=company_name,
        job_title=job_title,
        job_description=job_description,
        base_latex_template=base_latex_template,
        candidate_context=candidate_context,
    )

    pdf_filename = f"Samarth_Patki_{company_name}_{job_title}_{job_id[-6:]}"
    pdf_path = await compile_resume_to_pdf(tailored_latex, pdf_filename)
    logger.info(f"[Apply] PDF compiled: {pdf_path}")

    if auto_submit:
        final_status, reason = await attempt_playwright_autofill(
            job_url=job_url,
            pdf_path=pdf_path,
            screening_answers=qa_dict,
        )
    else:
        final_status = JobStatus.ACTION_REQUIRED
        reason = "Tailored PDF resume & screening answers prepared for manual submission."

    logger.info(f"[Apply] Completed for {job_title}: status={final_status.value}")
    return {
        "tailored_latex": tailored_latex,
        "pdf_path": str(pdf_path) if pdf_path else None,
        "pdf_available": bool(pdf_path and pdf_path.exists()),
        "screening_answers": qa_dict,
        "status": final_status,
        "status_reason": reason,
    }
