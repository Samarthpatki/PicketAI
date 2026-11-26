import logging
from pathlib import Path
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase
from app.core.config import settings
from app.db.session import db_manager
from app.models.jobs import (
    ApplyAllRequest,
    BulkCompanyCreateRequest,
    CompanyCreateRequest,
    DiscoveredJobResponse,
    JobApplicationResponse,
    SkillBridgeResponse,
    TargetCompanyResponse,
    UpdateJobStatusRequest,
)
from app.services.job_service import JobSearchService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jobs", tags=["Job Search & Auto-Apply"])


def get_job_service() -> JobSearchService:
    db: AsyncDatabase = db_manager.get_database(settings.DATABASE_NAME)
    return JobSearchService(db)


def _handle_job_error(e: Exception) -> HTTPException:
    msg = str(e)
    if "API key" in msg or "api_key" in msg:
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AI Provider API Key is not configured. Please add GOOGLE_API_KEY or GEMINI_API_KEY in backend/.env.",
        )
    if "not found" in msg.lower():
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=msg)
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=msg)


# --- Target Companies ---

@router.post("/companies", response_model=list[TargetCompanyResponse], status_code=status.HTTP_201_CREATED)
async def add_target_companies(
    payload: BulkCompanyCreateRequest | CompanyCreateRequest,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    items = payload.companies if isinstance(payload, BulkCompanyCreateRequest) else [payload]
    return await service.add_companies(user_id=user_id, items=items)


@router.post("/companies/seed-defaults", status_code=status.HTTP_200_OK)
async def seed_default_companies(
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    """Populates 50 curated AI, DevTools, SaaS, and Enterprise companies."""
    return await service.seed_default_companies(user_id=user_id)


@router.get("/companies", response_model=list[TargetCompanyResponse])
async def list_target_companies(
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    return await service.list_companies(user_id=user_id)


@router.delete("/companies/{company_id}", status_code=status.HTTP_200_OK)
async def delete_target_company(
    company_id: str,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    deleted = await service.delete_company(user_id=user_id, company_id=company_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Company not found")
    return {"status": "deleted", "company_id": company_id}


@router.post("/companies/{company_id}/scan", response_model=TargetCompanyResponse)
async def scan_company_careers(
    company_id: str,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    """
    Triggers Agent 1 (Job Scout & Matcher) to scrape the company's career page
    and score all open roles against Samarth's Context Layer.
    """
    try:
        return await service.scan_company(user_id=user_id, company_id=company_id)
    except Exception as e:
        raise _handle_job_error(e)


@router.post("/scan-all")
async def scan_all_companies(
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    companies = await service.list_companies(user_id=user_id)
    results = []
    errors = []
    for c in companies:
        try:
            updated = await service.scan_company(user_id=user_id, company_id=c.id)
            results.append(updated)
        except Exception as e:
            errors.append({"company": c.name, "error": str(e)})
    return {"scanned": len(results), "errors": errors, "companies": results}


# --- Discovered Jobs & Matching ---

@router.get("", response_model=list[DiscoveredJobResponse])
async def list_discovered_jobs(
    service: Annotated[JobSearchService, Depends(get_job_service)],
    company_id: str | None = Query(None),
    min_score: int = Query(0, ge=0, le=100),
    status_filter: str | None = Query(None, alias="status"),
    recommended_resume: str | None = Query(None),
    user_id: str = "samarth",
):
    return await service.list_jobs(
        user_id=user_id,
        company_id=company_id,
        min_score=min_score,
        status_filter=status_filter,
        recommended_resume=recommended_resume,
    )


@router.patch("/{job_id}/status", response_model=DiscoveredJobResponse)
async def update_job_status(
    job_id: str,
    payload: UpdateJobStatusRequest,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    try:
        return await service.update_job_status(user_id=user_id, job_id=job_id, new_status=payload.status)
    except Exception as e:
        raise _handle_job_error(e)


@router.post("/{job_id}/skill-bridge", response_model=SkillBridgeResponse)
async def bridge_skill_gap(
    job_id: str,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    try:
        return await service.build_skill_bridge(user_id=user_id, job_id=job_id)
    except Exception as e:
        raise _handle_job_error(e)


# --- Agent 2: Apply & Apply All ---

@router.post("/{job_id}/apply", response_model=JobApplicationResponse)
async def apply_to_single_job(
    job_id: str,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    auto_submit: bool = Query(True),
    user_id: str = "samarth",
):
    """
    Triggers Agent 2 (Application Executor) for a single matched job:
    Tailors LaTeX resume -> Compiles PDF -> Generates screening Q&A -> Autofills form.
    """
    try:
        return await service.apply_to_job(user_id=user_id, job_id=job_id, auto_submit=auto_submit)
    except Exception as e:
        raise _handle_job_error(e)


@router.post("/apply-all")
async def apply_all_jobs(
    payload: ApplyAllRequest,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    """
    Batch-applies to selected job_ids or all NEW/QUEUED jobs meeting min_score.
    """
    try:
        return await service.apply_all_matching(
            user_id=user_id,
            job_ids=payload.job_ids,
            min_score=payload.min_score,
            auto_submit=payload.auto_submit,
        )
    except Exception as e:
        raise _handle_job_error(e)


# --- Application Tracker & PDF Download ---

@router.get("/applications", response_model=list[JobApplicationResponse])
async def list_job_applications(
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    return await service.list_applications(user_id=user_id)


@router.get("/applications/{app_id}/resume-pdf")
async def download_application_pdf(
    app_id: str,
    service: Annotated[JobSearchService, Depends(get_job_service)],
    user_id: str = "samarth",
):
    pdf_path_str = await service.get_application_pdf_path(user_id=user_id, app_id=app_id)
    if not pdf_path_str or not Path(pdf_path_str).exists():
        raise HTTPException(status_code=404, detail="Generated PDF resume not found")
    return FileResponse(
        path=pdf_path_str,
        media_type="application/pdf",
        filename=Path(pdf_path_str).name,
    )
