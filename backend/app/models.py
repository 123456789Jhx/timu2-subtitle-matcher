import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey, Float, Boolean
from app.database import Base


class SubtitleTask(Base):
    __tablename__ = "subtitle_tasks"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), default="未命名任务")
    raw_text = Column(Text, nullable=False)
    status = Column(String(20), default="pending")  # pending/processing/done/failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class SubtitleSegment(Base):
    __tablename__ = "subtitle_segments"
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("subtitle_tasks.id"), nullable=False)
    index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    keywords = Column(JSON, default=[])  # ["关键词1", "关键词2"]
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Material(Base):
    __tablename__ = "materials"
    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(500), nullable=False)
    original_name = Column(String(500), nullable=False)
    title = Column(String(200), nullable=False)
    tags = Column(JSON, default=[])  # ["标签1", "标签2"]
    keywords = Column(JSON, default=[])  # ["关键词1", "关键词2"]
    file_path = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class MatchResult(Base):
    __tablename__ = "match_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    segment_id = Column(Integer, ForeignKey("subtitle_segments.id"), nullable=False)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    rank = Column(Integer, default=0)  # 排名 1-3
    score = Column(Float, default=0.0)
    reason = Column(Text, default="")
    is_selected = Column(Boolean, default=False)  # 用户选中
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
