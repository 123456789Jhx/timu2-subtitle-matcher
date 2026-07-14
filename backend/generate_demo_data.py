"""生成演示数据：10张占位素材 + 导入数据库"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from PIL import Image, ImageDraw, ImageFont
from app.database import SessionLocal, engine, Base
from app.models import Material

# 确保表存在
Base.metadata.create_all(bind=engine)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads", "materials")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# 10个演示素材定义
MATERIALS = [
    {"title": "科技蓝背景", "tags": ["科技", "蓝色", "背景"], "keywords": ["科技", "发布会", "数码", "互联网", "AI"],
     "color": (41, 128, 185)},
    {"title": "商务办公场景", "tags": ["商务", "办公", "职场"], "keywords": ["商务", "办公", "会议", "职场", "企业"],
     "color": (52, 73, 94)},
    {"title": "自然风景", "tags": ["自然", "风景", "清新"], "keywords": ["自然", "风景", "户外", "清新", "绿色"],
     "color": (39, 174, 96)},
    {"title": "产品特写", "tags": ["产品", "特写", "宣传"], "keywords": ["产品", "特写", "宣传", "展示", "细节"],
     "color": (230, 126, 34)},
    {"title": "城市建筑", "tags": ["城市", "建筑", "现代"], "keywords": ["城市", "建筑", "现代", "都市", "高楼"],
     "color": (149, 165, 166)},
    {"title": "数据图表", "tags": ["数据", "图表", "分析"], "keywords": ["数据", "图表", "分析", "增长", "统计"],
     "color": (155, 89, 182)},
    {"title": "团队协作", "tags": ["团队", "协作", "沟通"], "keywords": ["团队", "协作", "沟通", "合作", "办公"],
     "color": (231, 76, 60)},
    {"title": "创意设计", "tags": ["创意", "设计", "艺术"], "keywords": ["创意", "设计", "艺术", "创新", "视觉"],
     "color": (241, 196, 15)},
    {"title": "手机App界面", "tags": ["移动端", "App", "UI"], "keywords": ["手机", "App", "界面", "UI", "移动端"],
     "color": (26, 188, 156)},
    {"title": "云计算服务", "tags": ["云服务", "技术", "基础设施"], "keywords": ["云计算", "服务", "SaaS", "技术", "数据"],
     "color": (108, 92, 231)},
    {"title": "人工智能概念", "tags": ["AI", "智能", "未来"], "keywords": ["人工智能", "AI", "智能", "机器", "未来"],
     "color": (253, 121, 168)},
    {"title": "用户笑脸", "tags": ["用户", "体验", "满意"], "keywords": ["用户", "体验", "满意", "评价", "反馈"],
     "color": (72, 219, 251)},
]


def generate_image(title: str, color: tuple, filename: str):
    """生成简单的占位素材图片"""
    img = Image.new("RGB", (800, 600), color)
    draw = ImageDraw.Draw(img)

    # 添加文字
    try:
        font = ImageFont.truetype("C:\\Windows\\Fonts\\msyh.ttc", 48)
        font_small = ImageFont.truetype("C:\\Windows\\Fonts\\msyh.ttc", 24)
    except Exception:
        font = ImageFont.load_default()

    # 居中显示标题
    bbox = draw.textbbox((0, 0), title, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((800 - tw) / 2, (600 - th) / 2 - 30), title, fill="white", font=font)

    # 副标题
    subtitle = "AI Subtitle Matcher Demo"
    bbox2 = draw.textbbox((0, 0), subtitle, font=font_small)
    sw, sh = bbox2[2] - bbox2[0], bbox2[3] - bbox2[1]
    draw.text(((800 - sw) / 2, (600 - sh) / 2 + 30), subtitle, fill="white", font=font_small)

    img.save(os.path.join(UPLOAD_DIR, filename))


def main():
    db = SessionLocal()

    # 清空旧数据
    db.query(Material).delete()
    db.commit()

    for item in MATERIALS:
        filename = f"demo_{item['title']}.png"
        generate_image(item["title"], item["color"], filename)

        m = Material(
            filename=filename,
            original_name=filename,
            title=item["title"],
            tags=item["tags"],
            keywords=item["keywords"],
            file_path=f"/uploads/materials/{filename}",
        )
        db.add(m)
        print(f"[OK] {item['title']} - tags: {item['tags']}")

    db.commit()
    db.close()
    print(f"\n[DONE] Generated {len(MATERIALS)} demo materials in {UPLOAD_DIR}")


if __name__ == "__main__":
    main()
