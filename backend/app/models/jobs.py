from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

class ATSType(str, Enum):
    GREENHOUSE = "greenhouse"
    LEVER = "lever"
    ASHBY = "ashby"
    WORKDAY = "workday"
    CUSTOM = "custom"

class CompanyScanStatus(str, Enum):
    IDLE = "idle"
    SCANNING = "scanning"
    COMPLETED = "completed"
    ERROR = "error"

class JobStatus(str, Enum):
    NEW = "new"
    QUEUED = "queued"
    TAILORING = "tailoring"
    APPLIED = "applied"
    ACTION_REQUIRED = "action_required"
    SKIPPED = "skipped"
    FAILED = "failed"

# --- Request Schemas ---

class CompanyCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, description="Company name, e.g., Anthropic")
    careers_url: str = Field(..., min_length=5, description="Direct URL to company's careers or job board page")
    industry: str | None = "Technology"
    priority: str = "Medium"

class BulkCompanyCreateRequest(BaseModel):
    companies: list[CompanyCreateRequest]

class ApplyAllRequest(BaseModel):
    job_ids: list[str] | None = None
    min_score: int = Field(default=70, ge=0, le=100)
    auto_submit: bool = True

class UpdateJobStatusRequest(BaseModel):
    status: JobStatus

# --- Response / Entity Schemas ---

class TargetCompanyResponse(BaseModel):
    id: str
    name: str
    careers_url: str
    ats_type: ATSType
    industry: str | None = "Technology"
    priority: str = "Medium"
    status: CompanyScanStatus = CompanyScanStatus.IDLE
    jobs_found_count: int = 0
    matched_jobs_count: int = 0
    last_scanned_at: datetime | None = None
    error_message: str | None = None

class DiscoveredJobResponse(BaseModel):
    id: str
    company_id: str
    company_name: str
    title: str
    location: str = "Remote / Flexible"
    department: str | None = None
    job_url: str
    ats_type: ATSType
    description_preview: str
    match_score: int = 0
    recommended_resume: str = "master"
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    fit_summary: str = ""
    status: JobStatus = JobStatus.NEW
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SkillBridgeResponse(BaseModel):
    job_id: str
    job_title: str
    missing_skills: list[str]
    transferable_angles: list[str]
    upskill_plan: list[dict[str, str]]
    resume_positioning_tip: str

class JobApplicationResponse(BaseModel):
    id: str
    job_id: str
    company_name: str
    job_title: str
    job_url: str
    recommended_resume: str
    tailored_latex: str
    pdf_available: bool = False
    screening_answers: dict[str, str] = Field(default_factory=dict)
    submission_mode: str = "auto"
    status: JobStatus
    status_reason: str | None = None
    applied_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
