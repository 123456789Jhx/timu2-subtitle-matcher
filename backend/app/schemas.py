from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SubtitleInput(BaseModel):
    title: str = "未命名任务"
    raw_text: str


class SegmentResponse(BaseModel):
    id: int
    task_id: int
    index: int
    text: str
    keywords: List[str] = []


class TaskResponse(BaseModel):
    id: int
    title: str
    status: str
    created_at: datetime
    segments: List[SegmentResponse] = []


class MaterialCreate(BaseModel):
    title: str
    tags: List[str] = []
    keywords: List[str] = []


class MaterialResponse(BaseModel):
    id: int
    title: str
    filename: str
    original_name: str
    tags: List[str]
    keywords: List[str]
    file_path: str
    created_at: datetime


class MatchResponse(BaseModel):
    id: int
    segment_id: int
    material_id: int
    rank: int
    score: float
    reason: str
    is_selected: bool
    material: Optional[MaterialResponse] = None


class SegmentWithMatches(BaseModel):
    segment: SegmentResponse
    matches: List[MatchResponse] = []


class SelectMatchRequest(BaseModel):
    match_id: int


class UpdateSegmentRequest(BaseModel):
    text: Optional[str] = None
    keywords: Optional[List[str]] = None
