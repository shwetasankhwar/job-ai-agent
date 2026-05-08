from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

@dataclass(frozen=True)
class Job:
    source: str
    source_id: str
    title: str
    company: Optional[str] = field(default=None)
    location: Optional[str] = field(default=None)
    url: str = field(default="")
    description: Optional[str] = field(default=None)
    tags: Optional[List[str]] = field(default=None)
    published_at: Optional[datetime] = field(default=None)

@dataclass(frozen=True)
class ScoredJob:
    job: Job
    score: int
    reason: str
    summary: str
    skills: List[str]
