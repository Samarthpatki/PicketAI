from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

class ArtifactCategory(str, Enum):
    PROFILE = "profile"
    PROJECT = "project"
    RESUME = "resume"
    NOTE = "note"

class KnowledgeArtifact(BaseModel):
    id: str | None = None
    category: ArtifactCategory
    title: str
    slug: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
