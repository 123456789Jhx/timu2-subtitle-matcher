import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Material
from app.schemas import MaterialCreate, MaterialResponse
from app.ai_service import generate_material_tags

router = APIRouter(prefix="/api/materials", tags=["materials"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", "materials")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("", response_model=MaterialResponse)
async def upload_material(
    title: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """上传素材，自动生成标签和关键词"""
    ext = os.path.splitext(file.filename or "image.png")[1] or ".png"
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(await file.read())

    # AI 自动生成标签和关键词
    display_title = title or (file.filename or "未命名素材")
    ai_result = await generate_material_tags(display_title)
    tags = ai_result.get("tags", [])
    keywords = ai_result.get("keywords", [display_title])

    material = Material(
        filename=filename,
        original_name=file.filename or filename,
        title=display_title,
        tags=tags,
        keywords=keywords,
        file_path=f"/uploads/materials/{filename}",
    )
    db.add(material)
    db.commit()
    db.refresh(material)

    return MaterialResponse(
        id=material.id,
        title=material.title,
        filename=material.filename,
        original_name=material.original_name,
        tags=material.tags or [],
        keywords=material.keywords or [],
        file_path=material.file_path,
        created_at=material.created_at,
    )


@router.get("", response_model=list[MaterialResponse])
def list_materials(search: str = "", db: Session = Depends(get_db)):
    """素材列表，支持关键词搜索"""
    query = db.query(Material).order_by(Material.created_at.desc())
    if search:
        q = f"%{search}%"
        query = query.filter(
            (Material.title.contains(search)) |
            (Material.tags.contains(search)) |
            (Material.keywords.contains(search))
        )
    materials = query.all()
    return [
        MaterialResponse(
            id=m.id,
            title=m.title,
            filename=m.filename,
            original_name=m.original_name,
            tags=m.tags or [],
            keywords=m.keywords or [],
            file_path=m.file_path,
            created_at=m.created_at,
        )
        for m in materials
    ]


@router.put("/{material_id}", response_model=MaterialResponse)
def update_material(material_id: int, data: MaterialCreate, db: Session = Depends(get_db)):
    """编辑素材信息"""
    m = db.query(Material).filter(Material.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Material not found")
    m.title = data.title
    m.tags = data.tags
    m.keywords = data.keywords
    db.commit()
    db.refresh(m)
    return MaterialResponse(
        id=m.id, title=m.title, filename=m.filename,
        original_name=m.original_name, tags=m.tags or [],
        keywords=m.keywords or [], file_path=m.file_path,
        created_at=m.created_at,
    )


@router.delete("/{material_id}")
def delete_material(material_id: int, db: Session = Depends(get_db)):
    m = db.query(Material).filter(Material.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Material not found")
    # 删除文件
    filepath = os.path.join(UPLOAD_DIR, m.filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    db.delete(m)
    db.commit()
    return {"status": "ok"}
