import logging
from datetime import datetime, timezone
from typing import Any
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from app.agents.nodes.job_apply_agent import execute_job_application
from app.agents.nodes.job_scout_agent import (
    extract_and_score_custom_page,
    generate_skill_bridge,
    score_structured_jobs,
)
from app.context_layer.service import ContextService
from app.models.jobs import (
    CompanyCreateRequest,
    CompanyScanStatus,
    DiscoveredJobResponse,
    JobApplicationResponse,
    JobStatus,
    SkillBridgeResponse,
    TargetCompanyResponse,
)
from app.services.default_companies import DEFAULT_50_COMPANIES
from app.services.job_scraper import detect_ats_type, normalize_careers_url, scrape_company_jobs

logger = logging.getLogger("picketai.job_service")


class JobSearchService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.companies_col = self.db["target_companies"]
        self.jobs_col = self.db["discovered_jobs"]
        self.apps_col = self.db["job_applications"]
        self.context_service = ContextService(db)

    def _to_company_response(self, doc: dict[str, Any]) -> TargetCompanyResponse:
        return TargetCompanyResponse(
            id=str(doc["_id"]),
            name=doc["name"],
            careers_url=doc["careers_url"],
            ats_type=doc.get("ats_type", "custom"),
            industry=doc.get("industry", "Technology"),
            priority=doc.get("priority", "Medium"),
            status=doc.get("status", CompanyScanStatus.IDLE.value),
            jobs_found_count=doc.get("jobs_found_count", 0),
            matched_jobs_count=doc.get("matched_jobs_count", 0),
            last_scanned_at=doc.get("last_scanned_at"),
            error_message=doc.get("error_message"),
        )

    def _to_job_response(self, doc: dict[str, Any]) -> DiscoveredJobResponse:
        return DiscoveredJobResponse(
            id=str(doc["_id"]),
            company_id=doc["company_id"],
            company_name=doc["company_name"],
            title=doc["title"],
            location=doc.get("location", "Remote / Flexible"),
            department=doc.get("department"),
            job_url=doc["job_url"],
            ats_type=doc.get("ats_type", "custom"),
            description_preview=(doc.get("description", "")[:240] + "...") if doc.get("description") else "",
            match_score=doc.get("match_score", 0),
            recommended_resume=doc.get("recommended_resume", "master"),
            matched_skills=doc.get("matched_skills", []),
            missing_skills=doc.get("missing_skills", []),
            fit_summary=doc.get("fit_summary", ""),
            status=doc.get("status", JobStatus.NEW.value),
            discovered_at=doc.get("discovered_at", datetime.now(timezone.utc)),
        )

    async def add_companies(self, user_id: str, items: list[CompanyCreateRequest]) -> list[TargetCompanyResponse]:
        created = []
        for item in items:
            url_clean = normalize_careers_url(item.careers_url)
            ats = detect_ats_type(url_clean)
            now = datetime.now(timezone.utc)
            doc = {
                "user_id": user_id,
                "name": item.name.strip(),
                "careers_url": url_clean,
                "ats_type": ats.value,
                "industry": item.industry or "Technology",
                "priority": item.priority,
                "status": CompanyScanStatus.IDLE.value,
                "jobs_found_count": 0,
                "matched_jobs_count": 0,
                "last_scanned_at": None,
                "error_message": None,
                "created_at": now,
            }
            existing = await self.companies_col.find_one({"user_id": user_id, "careers_url": url_clean})
            if existing:
                created.append(self._to_company_response(existing))
            else:
                res = await self.companies_col.insert_one(doc)
                doc["_id"] = res.inserted_id
                created.append(self._to_company_response(doc))
        return created

    async def seed_default_companies(self, user_id: str) -> dict[str, int]:
        requests = [
            CompanyCreateRequest(
                name=c["name"],
                careers_url=c["careers_url"],
                industry=c.get("industry", "Technology"),
            )
            for c in DEFAULT_50_COMPANIES
        ]
        before = await self.companies_col.count_documents({"user_id": user_id})
        await self.add_companies(user_id=user_id, items=requests)
        after = await self.companies_col.count_documents({"user_id": user_id})
        logger.info(f"[JobService] Seeded default companies: added {after - before}, total={after}")
        return {"added": after - before, "total": after}

    async def list_companies(self, user_id: str) -> list[TargetCompanyResponse]:
        cursor = self.companies_col.find({"user_id": user_id}).sort("created_at", -1)
        return [self._to_company_response(doc) async for doc in cursor]

    async def delete_company(self, user_id: str, company_id: str) -> bool:
        res = await self.companies_col.delete_one({"_id": ObjectId(company_id), "user_id": user_id})
        if res.deleted_count > 0:
            await self.jobs_col.delete_many({"company_id": company_id, "user_id": user_id})
            return True
        return False

    async def scan_company(self, user_id: str, company_id: str) -> TargetCompanyResponse:
        company = await self.companies_col.find_one({"_id": ObjectId(company_id), "user_id": user_id})
        if not company:
            raise ValueError("Target company not found.")

        logger.info(f"[Scan] Starting scan for '{company['name']}' ({company['careers_url']})")
        await self.companies_col.update_one(
            {"_id": ObjectId(company_id)},
            {"$set": {"status": CompanyScanStatus.SCANNING.value, "error_message": None}},
        )

        try:
            scrape_res = await scrape_company_jobs(company["careers_url"])
            ats_type = scrape_res["ats_type"]
            raw_jobs = scrape_res["jobs"]
            raw_content = scrape_res["raw_content"]

            logger.info(
                f"[Scan] '{company['name']}' scrape complete: ats={ats_type.value}, raw_jobs={len(raw_jobs)}, raw_content_len={len(raw_content)}"
            )

            candidate_context = await self.context_service.get_compact_context_digest()

            if raw_jobs:
                scored_items = await score_structured_jobs(company["name"], raw_jobs, candidate_context)
                desc_by_url = {j["job_url"]: j.get("description", "") for j in raw_jobs}
            elif raw_content.strip():
                scored_items = await extract_and_score_custom_page(
                    company["name"], company["careers_url"], raw_content, candidate_context
                )
                desc_by_url = {}
            else:
                logger.warning(f"[Scan] '{company['name']}' returned no readable content; skipping LLM call.")
                scored_items = []
                desc_by_url = {}

            logger.info(f"[Scan] '{company['name']}' AI Scout returned {len(scored_items)} scored jobs")

            now = datetime.now(timezone.utc)
            for item in scored_items:
                full_desc = desc_by_url.get(item.job_url) or item.description_summary
                await self.jobs_col.update_one(
                    {"user_id": user_id, "job_url": item.job_url},
                    {
                        "$set": {
                            "user_id": user_id,
                            "company_id": company_id,
                            "company_name": company["name"],
                            "title": item.title,
                            "location": item.location,
                            "department": item.department,
                            "job_url": item.job_url,
                            "ats_type": ats_type.value,
                            "description": full_desc,
                            "match_score": item.match_score,
                            "recommended_resume": item.recommended_resume,
                            "matched_skills": item.matched_skills,
                            "missing_skills": item.missing_skills,
                            "fit_summary": item.fit_summary,
                            "discovered_at": now,
                        },
                        "$setOnInsert": {"status": JobStatus.NEW.value},
                    },
                    upsert=True,
                )

            info_msg = None
            if len(scored_items) == 0:
                info_msg = (
                    "No direct open job listings extracted (portal may use dynamic JS search or require a direct Greenhouse/Lever/Ashby board URL)."
                )

            await self.companies_col.update_one(
                {"_id": ObjectId(company_id)},
                {
                    "$set": {
                        "ats_type": ats_type.value,
                        "status": CompanyScanStatus.COMPLETED.value,
                        "jobs_found_count": len(raw_jobs) if raw_jobs else len(scored_items),
                        "matched_jobs_count": len(scored_items),
                        "last_scanned_at": now,
                        "error_message": info_msg,
                    }
                },
            )
        except Exception as e:
            logger.error(f"[Scan] Error scanning company '{company['name']}': {e}", exc_info=True)
            await self.companies_col.update_one(
                {"_id": ObjectId(company_id)},
                {"$set": {"status": CompanyScanStatus.ERROR.value, "error_message": str(e)}},
            )
            raise

        updated = await self.companies_col.find_one({"_id": ObjectId(company_id)})
        return self._to_company_response(updated)

    async def list_jobs(
        self,
        user_id: str,
        company_id: str | None = None,
        min_score: int = 0,
        status_filter: str | None = None,
        recommended_resume: str | None = None,
    ) -> list[DiscoveredJobResponse]:
        query: dict[str, Any] = {"user_id": user_id, "match_score": {"$gte": min_score}}
        if company_id:
            query["company_id"] = company_id
        if status_filter:
            query["status"] = status_filter
        if recommended_resume:
            query["recommended_resume"] = recommended_resume

        cursor = self.jobs_col.find(query).sort("match_score", -1).limit(150)
        return [self._to_job_response(doc) async for doc in cursor]

    async def update_job_status(self, user_id: str, job_id: str, new_status: JobStatus) -> DiscoveredJobResponse:
        await self.jobs_col.update_one(
            {"_id": ObjectId(job_id), "user_id": user_id},
            {"$set": {"status": new_status.value}},
        )
        doc = await self.jobs_col.find_one({"_id": ObjectId(job_id), "user_id": user_id})
        if not doc:
            raise ValueError("Job not found.")
        return self._to_job_response(doc)

    async def build_skill_bridge(self, user_id: str, job_id: str) -> SkillBridgeResponse:
        job = await self.jobs_col.find_one({"_id": ObjectId(job_id), "user_id": user_id})
        if not job:
            raise ValueError("Job not found.")

        context_digest = await self.context_service.get_compact_context_digest()
        plan = await generate_skill_bridge(
            job_title=job["title"],
            company_name=job["company_name"],
            missing_skills=job.get("missing_skills", []),
            candidate_context=context_digest,
        )
        return SkillBridgeResponse(
            job_id=job_id,
            job_title=job["title"],
            missing_skills=job.get("missing_skills", []),
            transferable_angles=plan.transferable_angles,
            upskill_plan=plan.upskill_plan,
            resume_positioning_tip=plan.resume_positioning_tip,
        )

    async def apply_to_job(self, user_id: str, job_id: str, auto_submit: bool = True) -> JobApplicationResponse:
        job = await self.jobs_col.find_one({"_id": ObjectId(job_id), "user_id": user_id})
        if not job:
            raise ValueError("Job not found.")

        await self.jobs_col.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": JobStatus.TAILORING.value}},
        )

        try:
            role_track = job.get("recommended_resume", "master")
            template = await self.context_service.get_resume_template(role_track) or ""
            context_digest = await self.context_service.get_compact_context_digest(role_track)

            result = await execute_job_application(
                job_id=job_id,
                company_name=job["company_name"],
                job_title=job["title"],
                job_url=job["job_url"],
                job_description=job.get("description") or job.get("fit_summary", ""),
                base_latex_template=template,
                candidate_context=context_digest,
                auto_submit=auto_submit,
            )

            now = datetime.now(timezone.utc)
            final_status: JobStatus = result["status"]

            app_doc = {
                "user_id": user_id,
                "job_id": job_id,
                "company_name": job["company_name"],
                "job_title": job["title"],
                "job_url": job["job_url"],
                "recommended_resume": role_track,
                "tailored_latex": result["tailored_latex"],
                "pdf_path": result["pdf_path"],
                "pdf_available": result["pdf_available"],
                "screening_answers": result["screening_answers"],
                "submission_mode": "auto" if auto_submit else "manual_assist",
                "status": final_status.value,
                "status_reason": result["status_reason"],
                "applied_at": now,
            }
            ins = await self.apps_col.insert_one(app_doc)
            await self.jobs_col.update_one(
                {"_id": ObjectId(job_id)},
                {"$set": {"status": final_status.value}},
            )

            return JobApplicationResponse(
                id=str(ins.inserted_id),
                job_id=job_id,
                company_name=app_doc["company_name"],
                job_title=app_doc["job_title"],
                job_url=app_doc["job_url"],
                recommended_resume=role_track,
                tailored_latex=app_doc["tailored_latex"],
                pdf_available=app_doc["pdf_available"],
                screening_answers=app_doc["screening_answers"],
                submission_mode=app_doc["submission_mode"],
                status=final_status,
                status_reason=app_doc["status_reason"],
                applied_at=now,
            )
        except Exception:
            await self.jobs_col.update_one(
                {"_id": ObjectId(job_id)},
                {"$set": {"status": JobStatus.FAILED.value}},
            )
            raise

    async def apply_all_matching(
        self,
        user_id: str,
        job_ids: list[str] | None = None,
        min_score: int = 70,
        auto_submit: bool = True,
    ) -> dict[str, Any]:
        if job_ids:
            target_jobs = [
                doc
                async for doc in self.jobs_col.find(
                    {"_id": {"$in": [ObjectId(jid) for jid in job_ids]}, "user_id": user_id}
                )
            ]
        else:
            target_jobs = [
                doc
                async for doc in self.jobs_col.find(
                    {
                        "user_id": user_id,
                        "match_score": {"$gte": min_score},
                        "status": {"$in": [JobStatus.NEW.value, JobStatus.QUEUED.value]},
                    }
                ).limit(15)
            ]

        applied_count = 0
        action_required_count = 0
        failed_count = 0

        for job in target_jobs:
            try:
                res = await self.apply_to_job(user_id, str(job["_id"]), auto_submit=auto_submit)
                if res.status == JobStatus.APPLIED:
                    applied_count += 1
                else:
                    action_required_count += 1
            except Exception as e:
                logger.error(f"Batch apply failed for {job.get('title')}: {e}")
                failed_count += 1

        return {
            "processed": len(target_jobs),
            "applied": applied_count,
            "action_required": action_required_count,
            "failed": failed_count,
        }

    async def list_applications(self, user_id: str) -> list[JobApplicationResponse]:
        cursor = self.apps_col.find({"user_id": user_id}).sort("applied_at", -1).limit(100)
        results = []
        async for doc in cursor:
            results.append(
                JobApplicationResponse(
                    id=str(doc["_id"]),
                    job_id=doc["job_id"],
                    company_name=doc["company_name"],
                    job_title=doc["job_title"],
                    job_url=doc["job_url"],
                    recommended_resume=doc.get("recommended_resume", "master"),
                    tailored_latex=doc.get("tailored_latex", ""),
                    pdf_available=doc.get("pdf_available", False),
                    screening_answers=doc.get("screening_answers", {}),
                    submission_mode=doc.get("submission_mode", "auto"),
                    status=doc.get("status", JobStatus.ACTION_REQUIRED.value),
                    status_reason=doc.get("status_reason"),
                    applied_at=doc.get("applied_at", datetime.now(timezone.utc)),
                )
            )
        return results

    async def get_application_pdf_path(self, user_id: str, app_id: str) -> str | None:
        doc = await self.apps_col.find_one({"_id": ObjectId(app_id), "user_id": user_id})
        if doc and doc.get("pdf_path"):
            return doc["pdf_path"]
        return None
