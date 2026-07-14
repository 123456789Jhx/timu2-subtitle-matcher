"""
AI 服务：封装 DeepSeek API，提供字幕分段和素材匹配能力
- 字幕分段：将原始文本按语义切分，提取每段关键词
- 素材匹配：给定字幕片段和素材列表，返回排名+匹配理由
- 降级方案：API 不可用时使用纯关键词匹配
"""
import json
import os
import httpx
from typing import Optional

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"


async def segment_subtitles(raw_text: str) -> list[dict]:
    """
    将原始字幕文本按语义分段，返回 [{text, keywords}]。
    降级方案：按句号/换行简单切分，无关键词。
    """
    if not DEEPSEEK_API_KEY:
        return _fallback_segment(raw_text)

    prompt = f"""你是一个专业的视频字幕编辑助手。请将以下字幕文本按语义切分为多个片段。

要求：
1. 每个片段应当是一个完整的语义单元（通常1-3句话）
2. 为每个片段提取3-5个核心关键词
3. 返回JSON格式：[{{"text": "片段文本", "keywords": ["关键词1", "关键词2"]}}]

字幕文本：
{raw_text}

只返回JSON数组，不要有其他内容。"""

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "max_tokens": 4000,
                },
            )
            if resp.status_code != 200:
                return _fallback_segment(raw_text)

            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()

            # 提取JSON
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            segments = json.loads(content)
            return segments

    except Exception:
        return _fallback_segment(raw_text)


def _fallback_segment(raw_text: str) -> list[dict]:
    """降级方案：按句号和换行切分"""
    import re
    parts = re.split(r'(?<=[。！？\n])\s*', raw_text)
    parts = [p.strip() for p in parts if p.strip()]
    chunks, current = [], ""
    for p in parts:
        if len(current) + len(p) < 120:
            current += p
        else:
            if current:
                chunks.append(current)
            current = p
    if current:
        chunks.append(current)
    return [{"text": c, "keywords": []} for c in chunks]


async def match_materials(
    segment_text: str, segment_keywords: list[str], materials: list[dict]
) -> list[dict]:
    """
    为字幕片段匹配素材，返回 [{material_id, score, reason}] (按score降序，取前3)。
    策略：关键词重叠 + DeepSeek语义评分混合。
    """
    if not materials:
        return []

    # 先用关键词重叠做初筛
    scored = []
    for m in materials:
        mat_kw = set(k.lower() for k in m.get("keywords", []))
        seg_kw = set(k.lower() for k in segment_keywords)
        overlap = mat_kw & seg_kw
        keyword_score = len(overlap) * 25  # 每个重叠词加25分
        if keyword_score > 0:
            scored.append({
                "material_id": m["id"],
                "score": min(keyword_score, 80),
                "reason": f"关键词匹配: {', '.join(overlap)}",
            })

    # 补齐到至少6个候选（按标签部分匹配）
    if len(scored) < 6:
        existing_ids = {s["material_id"] for s in scored}
        for m in materials:
            if m["id"] in existing_ids:
                continue
            mat_tags = set(t.lower() for t in m.get("tags", []))
            seg_kw = set(k.lower() for k in segment_keywords)
            tag_overlap = mat_tags & seg_kw
            if tag_overlap:
                scored.append({
                    "material_id": m["id"],
                    "score": len(tag_overlap) * 15,
                    "reason": f"标签匹配: {', '.join(tag_overlap)}",
                })
                existing_ids.add(m["id"])

    # 如果关键词匹配不足3个，使用DeepSeek直接语义匹配所有素材
    if DEEPSEEK_API_KEY and len(scored) < 3:
        try:
            scored = await _deepseek_direct_match(segment_text, materials, scored)
        except Exception:
            pass

    # 如果 DeepSeek 可用且结果足够，用语义评分细化
    if DEEPSEEK_API_KEY and len(scored) >= 3:
        try:
            scored = await _semantic_rerank(segment_text, scored, materials)
        except Exception:
            pass

    # 按分数降序，取前3
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:3]


async def _deepseek_direct_match(segment_text: str, materials: list[dict], existing: list[dict]) -> list[dict]:
    """关键词匹配不足3个时，使用DeepSeek直接从全部素材中匹配"""
    existing_ids = {s["material_id"] for s in existing}

    candidates = [
        {"id": m["id"], "title": m.get("title", ""), "tags": m.get("tags", []), "keywords": m.get("keywords", [])}
        for m in materials if m["id"] not in existing_ids
    ]

    if not candidates:
        return existing

    prompt = f"""你是视频素材匹配专家。为以下字幕片段从候选素材中选择最匹配的3个。

字幕片段："{segment_text}"

候选素材：{json.dumps(candidates, ensure_ascii=False)}

返回JSON数组（最多3个），格式：
[{{"id": 素材id, "score": 0-100, "reason": "匹配理由"}}]

匹配标准：主题相关、场景匹配、风格适配。只返回JSON数组。"""

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{DEEPSEEK_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 1000,
            },
        )
        if resp.status_code != 200:
            # API 失败则给候选随机低分作为兜底
            for c in candidates[:3]:
                existing.append({
                    "material_id": c["id"],
                    "score": 10,
                    "reason": f"候选素材: {c['title']}",
                })
            return existing

        data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        matched = json.loads(content)
        for m in matched:
            existing.append({
                "material_id": m["id"],
                "score": m.get("score", 50),
                "reason": m.get("reason", "AI语义匹配"),
            })
        return existing


async def _semantic_rerank(segment_text: str, scored: list[dict], materials: list[dict]) -> list[dict]:
    """使用DeepSeek对候选素材进行语义重排序"""
    mat_map = {m["id"]: m for m in materials}
    candidates = []
    for s in scored:
        m = mat_map.get(s["material_id"])
        if m:
            candidates.append({
                "id": m["id"],
                "title": m.get("title", ""),
                "tags": m.get("tags", []),
                "keywords": m.get("keywords", []),
            })

    prompt = f"""你是一个视频素材匹配专家。给定字幕片段和候选素材，评估每个素材与字幕的语义相关性。

字幕片段："{segment_text}"

候选素材：{json.dumps(candidates, ensure_ascii=False)}

请为每个素材打分(0-100)并给出匹配理由，返回JSON：
[{{"id": 素材id, "score": 分数, "reason": "匹配理由"}}]

只返回JSON数组。"""

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{DEEPSEEK_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 2000,
            },
        )
        if resp.status_code != 200:
            return scored

        data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        reranked = json.loads(content)
        # 替换分数和理由
        result = []
        for s in scored:
            for r in reranked:
                if r["id"] == s["material_id"]:
                    s["score"] = r["score"]
                    s["reason"] = r["reason"]
                    break
            result.append(s)
        return result

    return scored


async def generate_material_tags(title: str) -> dict:
    """自动为新素材生成标签和关键词（加分项）"""
    if not DEEPSEEK_API_KEY:
        return {"tags": [], "keywords": [title]}

    prompt = f"""为一个素材生成标签和关键词。素材标题："{title}"

返回JSON：{{"tags": ["标签1", "标签2", "标签3"], "keywords": ["关键词1", "关键词2", "关键词3", "关键词4"]}}

只返回JSON。"""

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.5,
                    "max_tokens": 500,
                },
            )
            if resp.status_code != 200:
                return {"tags": [], "keywords": [title]}
            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()
            if "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
    except Exception:
        return {"tags": [], "keywords": [title]}
