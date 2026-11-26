from typing import Annotated
from fastapi import APIRouter, Depends, Query, status
from pymongo.asynchronous.database import AsyncDatabase
from app.core.config import settings
from app.db.session import db_manager
from app.context_layer.service import ContextService

router = APIRouter(prefix="/context", tags=["Knowledge Base & Context Layer"])

def get_context_service() -> ContextService:
    db: AsyncDatabase = db_manager.get_database(settings.DATABASE_NAME)
    return ContextService(db)

@router.post("/seed", status_code=status.HTTP_200_OK)
async def seed_knowledge_base(
    service: Annotated[ContextService, Depends(get_context_service)]
):
    """
    Scans the local knowledge base (profile, project case studies, and 4 LaTeX resumes)
    and seeds or updates them inside MongoDB.
    """
    counts = await service.seed_local_knowledge_base()
    return {
        "status": "success",
        "message": "Knowledge base artifacts synchronized into MongoDB",
        "artifacts_seeded": counts,
    }

@router.get("/search", status_code=status.HTTP_200_OK)
async def search_knowledge(
    q: str = Query("", description="Query string to search in knowledge base"),
    category: str | None = Query(None, description="Optional filter by category (profile, project, resume)"),
    limit: int = Query(5, ge=1, le=20),
    service: Annotated[ContextService, Depends(get_context_service)] = None,
):
    """
    Searches across stored knowledge base documents and case studies.
    """
    results = await service.search_knowledge(query=q, category=category, limit=limit)
    return {"results": results, "count": len(results)}

@router.get("/resume/{role}", status_code=status.HTTP_200_OK)
async def get_resume_template(
    role: str,
    service: Annotated[ContextService, Depends(get_context_service)],
):
    """
    Fetches the raw LaTeX resume template for a target role (master, ai, fullstack, mobile).
    """
    template = await service.get_resume_template(role=role)
    if not template:
        return {"error": f"Resume template for role '{role}' not found"}
    return {"role": role, "format": "latex", "template": template}

@router.get("/digest", status_code=status.HTTP_200_OK)
async def get_context_digest(
    role: str = Query("master", description="Target role (master, ai, fullstack, mobile)"),
    service: Annotated[ContextService, Depends(get_context_service)] = None,
):
    """
    Returns an optimized, high-signal prompt digest for agent synthesis and LLM consumption.
    """
    digest = await service.get_compact_context_digest(target_role=role)
    return {"role": role, "digest": digest}
