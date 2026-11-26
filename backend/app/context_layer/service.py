import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from pymongo.asynchronous.database import AsyncDatabase
from app.context_layer.models import ArtifactCategory, KnowledgeArtifact

logger = logging.getLogger(__name__)

class ContextService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.collection = self.db["knowledge_artifacts"]
        # Resolve backend/data/knowledge_base relative to this file
        # this file is at: backend/app/context_layer/service.py -> parents[2] is backend/
        self.base_data_path = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"

    async def seed_local_knowledge_base(self) -> dict[str, int]:
        """
        Scans backend/data/knowledge_base/ and upserts all profiles,
        project breakdowns, and LaTeX resume templates into MongoDB.
        """
        counts = {"profile": 0, "projects": 0, "resumes": 0}

        if not self.base_data_path.exists():
            logger.warning(f"Knowledge base data path does not exist: {self.base_data_path}")
            return counts

        # 1. Ingest Profile
        profile_path = self.base_data_path / "profile" / "profile.md"
        if profile_path.exists():
            content = profile_path.read_text(encoding="utf-8")
            await self.collection.update_one(
                {"slug": "samarth-patki-master-profile"},
                {
                    "$set": {
                        "category": ArtifactCategory.PROFILE.value,
                        "title": "Samarth Patki - Master Professional Profile",
                        "slug": "samarth-patki-master-profile",
                        "content": content,
                        "metadata": {"source": "profile.md", "type": "master_bio"},
                        "updated_at": datetime.now(timezone.utc),
                    },
                    "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
                },
                upsert=True,
            )
            counts["profile"] += 1

        # 2. Ingest Projects
        projects_dir = self.base_data_path / "projects"
        if projects_dir.exists():
            for proj_file in projects_dir.glob("*.md"):
                content = proj_file.read_text(encoding="utf-8")
                slug = f"project-{proj_file.stem}"
                await self.collection.update_one(
                    {"slug": slug},
                    {
                        "$set": {
                            "category": ArtifactCategory.PROJECT.value,
                            "title": proj_file.stem.replace("_", " ").title(),
                            "slug": slug,
                            "content": content,
                            "metadata": {"source": proj_file.name},
                            "updated_at": datetime.now(timezone.utc),
                        },
                        "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
                    },
                    upsert=True,
                )
                counts["projects"] += 1

        # 3. Ingest LaTeX Resumes
        resumes_dir = self.base_data_path / "resumes"
        if resumes_dir.exists():
            for resume_file in resumes_dir.glob("*.tex"):
                content = resume_file.read_text(encoding="utf-8")
                
                # Determine role tag from filename
                role_tag = "master"
                name_lower = resume_file.name.lower()
                if "ai" in name_lower:
                    role_tag = "ai"
                elif "fullstack" in name_lower:
                    role_tag = "fullstack"
                elif "mobile" in name_lower:
                    role_tag = "mobile"

                slug = f"resume-{role_tag}"
                await self.collection.update_one(
                    {"slug": slug},
                    {
                        "$set": {
                            "category": ArtifactCategory.RESUME.value,
                            "title": f"Resume Template - {role_tag.upper()}",
                            "slug": slug,
                            "content": content,
                            "metadata": {
                                "source": resume_file.name,
                                "role": role_tag,
                                "format": "latex",
                            },
                            "updated_at": datetime.now(timezone.utc),
                        },
                        "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
                    },
                    upsert=True,
                )
                counts["resumes"] += 1

        return counts

    async def get_resume_template(self, role: str = "master") -> str | None:
        """
        Retrieves the exact LaTeX resume template for the requested role (master, ai, fullstack, mobile).
        """
        slug = f"resume-{role.lower()}"
        doc = await self.collection.find_one({"slug": slug})
        if not doc and role.lower() != "master":
            # Fallback to master if specialized role template not found
            doc = await self.collection.find_one({"slug": "resume-master"})
        return doc["content"] if doc else None

    async def get_compact_context_digest(self, target_role: str = "master") -> str:
        """
        Builds a compact, high-signal knowledge digest specifically tailored for
        downstream LangGraph agents (Job Hunter & Cold Outreach).
        Prevents prompt bloat while ensuring high ATS keyword match.
        """
        # Fetch profile
        profile_doc = await self.collection.find_one({"category": ArtifactCategory.PROFILE.value})
        profile_text = profile_doc["content"] if profile_doc else ""

        # Fetch projects
        projects_cursor = self.collection.find({"category": ArtifactCategory.PROJECT.value})
        project_texts = []
        async for proj in projects_cursor:
            project_texts.append(proj["content"])
        all_projects_text = "\n\n".join(project_texts)

        digest = f"""=== CANDIDATE PROFILE ===
{profile_text}

=== VERIFIED PROJECT CASE STUDIES ===
{all_projects_text}
"""
        return digest

    async def search_knowledge(
        self, query: str, category: str | None = None, limit: int = 5
    ) -> list[dict[str, Any]]:
        """
        Retrieves knowledge artifacts matching the query terms.
        """
        filter_dict: dict[str, Any] = {}
        if category:
            filter_dict["category"] = category

        # Regex search over title and content
        if query:
            regex_query = {"$regex": re.escape(query), "$options": "i"}
            filter_dict["$or"] = [{"title": regex_query}, {"content": regex_query}]

        cursor = self.collection.find(filter_dict).limit(limit)
        results = []
        async for doc in cursor:
            results.append({
                "id": str(doc["_id"]),
                "category": doc.get("category"),
                "title": doc.get("title"),
                "slug": doc.get("slug"),
                "metadata": doc.get("metadata", {}),
                "preview": doc.get("content", "")[:300] + "...",
            })
        return results
