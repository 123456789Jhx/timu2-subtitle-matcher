from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import SubtitleTask, SubtitleSegment, MatchResult, Material
from app.schemas import (
    SubtitleInput, TaskResponse, SegmentResponse,
    UpdateSegmentRequest, MatchResponse, MaterialResponse,
)
from app.ai_service import segment_subtitles, match_materials

router = APIRouter(prefix="/api/subtitles", tags=["subtitles"])


@router.post("/parse", response_model=TaskResponse)
async def parse_subtitles(data: SubtitleInput, db: Session = Depends(get_db)):
    """提交字幕文本，AI分段+提取关键词"""
    # 创建任务
    task = SubtitleTask(title=data.title, raw_text=data.raw_text, status="processing")
    db.add(task)
    db.commit()
    db.refresh(task)

    try:
        # AI 分段
        segments = await segment_subtitles(data.raw_text)
        for i, seg in enumerate(segments):
            s = SubtitleSegment(
                task_id=task.id,
                index=i,
                text=seg["text"],
                keywords=seg.get("keywords", []),
            )
            db.add(s)
        task.status = "done"
    except Exception as e:
        task.status = "failed"
        task.error_message = str(e)
    db.commit()
    db.refresh(task)

    return _task_response(task, db)


@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(db: Session = Depends(get_db)):
    """任务列表"""
    tasks = db.query(SubtitleTask).order_by(SubtitleTask.created_at.desc()).all()
    return [_task_response(t, db) for t in tasks]


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """任务详情含分段"""
    task = db.query(SubtitleTask).filter(SubtitleTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return _task_response(task, db)


@router.put("/segments/{segment_id}", response_model=SegmentResponse)
def update_segment(segment_id: int, data: UpdateSegmentRequest, db: Session = Depends(get_db)):
    """编辑字幕片段"""
    seg = db.query(SubtitleSegment).filter(SubtitleSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")
    if data.text is not None:
        seg.text = data.text
    if data.keywords is not None:
        seg.keywords = data.keywords
    db.commit()
    db.refresh(seg)
    return SegmentResponse(id=seg.id, task_id=seg.task_id, index=seg.index, text=seg.text, keywords=seg.keywords or [])


@router.put("/segments/{segment_id}/reorder")
def reorder_segment(segment_id: int, new_index: int, db: Session = Depends(get_db)):
    """调整片段顺序"""
    seg = db.query(SubtitleSegment).filter(SubtitleSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")
    # 简单交换：将目标位置的片段交换过来
    target = db.query(SubtitleSegment).filter(
        SubtitleSegment.task_id == seg.task_id,
        SubtitleSegment.index == new_index,
    ).first()
    if target:
        old_index = seg.index
        seg.index = new_index
        target.index = old_index
    db.commit()
    return {"status": "ok"}


@router.post("/tasks/{task_id}/match", response_model=list[dict])
async def run_matching(task_id: int, db: Session = Depends(get_db)):
    """为任务的所有片段匹配素材"""
    task = db.query(SubtitleTask).filter(SubtitleTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    segments = db.query(SubtitleSegment).filter(
        SubtitleSegment.task_id == task_id
    ).order_by(SubtitleSegment.index).all()

    materials = db.query(Material).all()
    mat_list = [
        {
            "id": m.id,
            "title": m.title,
            "tags": m.tags or [],
            "keywords": m.keywords or [],
        }
        for m in materials
    ]

    # 清除旧匹配
    db.query(MatchResult).filter(
        MatchResult.segment_id.in_([s.id for s in segments])
    ).delete()

    results = []
    for seg in segments:
        matched = await match_materials(seg.text, seg.keywords or [], mat_list)
        for rank, m in enumerate(matched, 1):
            mr = MatchResult(
                segment_id=seg.id,
                material_id=m["material_id"],
                rank=rank,
                score=m["score"],
                reason=m["reason"],
            )
            db.add(mr)
        results.append({
            "segment_id": seg.id,
            "matches": matched,
        })

    db.commit()
    return results


@router.get("/tasks/{task_id}/matches", response_model=list[dict])
def get_matches(task_id: int, db: Session = Depends(get_db)):
    """获取任务匹配结果"""
    segments = db.query(SubtitleSegment).filter(
        SubtitleSegment.task_id == task_id
    ).order_by(SubtitleSegment.index).all()

    results = []
    for seg in segments:
        matches = db.query(MatchResult).filter(
            MatchResult.segment_id == seg.id
        ).order_by(MatchResult.rank).all()

        match_list = []
        for mr in matches:
            mat = db.query(Material).filter(Material.id == mr.material_id).first()
            match_list.append({
                "id": mr.id,
                "segment_id": mr.segment_id,
                "material_id": mr.material_id,
                "rank": mr.rank,
                "score": mr.score,
                "reason": mr.reason,
                "is_selected": mr.is_selected,
                "material": {
                    "id": mat.id,
                    "title": mat.title,
                    "filename": mat.filename,
                    "file_path": mat.file_path,
                    "tags": mat.tags or [],
                    "keywords": mat.keywords or [],
                } if mat else None,
            })

        results.append({
            "segment": {
                "id": seg.id,
                "task_id": seg.task_id,
                "index": seg.index,
                "text": seg.text,
                "keywords": seg.keywords or [],
            },
            "matches": match_list,
        })

    return results


@router.post("/matches/{match_id}/select")
def select_match(match_id: int, db: Session = Depends(get_db)):
    """选择某个匹配结果"""
    mr = db.query(MatchResult).filter(MatchResult.id == match_id).first()
    if not mr:
        raise HTTPException(status_code=404, detail="Match not found")
    # 取消同段其他选择
    db.query(MatchResult).filter(
        MatchResult.segment_id == mr.segment_id
    ).update({"is_selected": False})
    mr.is_selected = True
    db.commit()
    return {"status": "ok"}


def _task_response(task: SubtitleTask, db: Session) -> dict:
    segments = db.query(SubtitleSegment).filter(
        SubtitleSegment.task_id == task.id
    ).order_by(SubtitleSegment.index).all()

    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "created_at": task.created_at,
        "segments": [
            {
                "id": s.id,
                "task_id": s.task_id,
                "index": s.index,
                "text": s.text,
                "keywords": s.keywords or [],
            }
            for s in segments
        ],
    }
