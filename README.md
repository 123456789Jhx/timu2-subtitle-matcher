# AI 字幕分析与素材匹配平台

## 项目概述

用户粘贴视频字幕文本后，系统通过 AI 自动将字幕按语义分段、提取关键词，并从素材库中为每段字幕智能推荐匹配的图片或视频素材。用户可以人工替换素材，最终保存字幕与素材的对应关系。

## 系统架构

```
┌─────────────────┐     HTTP          ┌──────────────────┐     DeepSeek API      ┌─────────────┐
│   Vue 3 前端     │ ◄──────────────► │  FastAPI 后台      │ ◄──────────────────► │  DeepSeek AI │
│   :5174          │                  │  :8003 (SQLite)   │                      │  语义分析     │
└─────────────────┘                  └──────────────────┘                      └─────────────┘
```

| 组件 | 技术栈 | 说明 |
|---|---|---|
| 前端 | Vue 3 + Element Plus + Axios | 字幕输入、素材管理、匹配展示 |
| 后台 | Python FastAPI + SQLite | REST API，AI 服务封装 |
| AI 服务 | DeepSeek Chat API | 语义分段、关键词提取、素材匹配 |

## 项目结构

```
D:\Project\121\timu2\
├── backend/
│   ├── app/
│   │   ├── main.py                 FastAPI 入口
│   │   ├── models.py              SQLAlchemy 模型
│   │   ├── schemas.py             Pydantic Schema
│   │   ├── database.py            DB 连接
│   │   ├── ai_service.py          DeepSeek API 封装
│   │   └── routers/
│   │       ├── subtitles.py       字幕解析/分段/匹配
│   │       └── materials.py       素材上传/管理
│   ├── uploads/materials/         素材文件存储
│   └── generate_demo_data.py      演示数据生成脚本
├── frontend/
│   └── src/
│       ├── views/
│       │   ├── Home.vue           字幕输入+任务列表
│       │   ├── TaskDetail.vue     片段查看+编辑
│       │   ├── MatchView.vue      匹配结果展示
│       │   └── Materials.vue      素材库管理
│       ├── api.js                 API 封装
│       └── router.js              Vue Router
└── README.md
```

## 核心流程

```
1. 用户粘贴字幕文本 → 提交解析
2. DeepSeek 语义分段 → 每段提取关键词
3. 用户在素材库上传图片（自动生成 AI 标签）
4. 点击「匹配素材」→ 系统为每段字幕推荐 3 个最佳素材
5. 展示匹配分数和理由（关键词重叠 + AI 语义评分混合）
6. 用户可点击选中素材，刷新后选择仍在
```

## AI 匹配策略

### 策略：关键词重叠 + DeepSeek 语义评分混合

| 阶段 | 方法 | 说明 |
|---|---|---|
| 初筛 | 关键词重叠匹配 | 字幕关键词 vs 素材标签/关键词，每个重叠词 +25 分 |
| 补齐 | 标签部分匹配 | 标签部分重叠，每个重叠标签 +15 分 |
| 语义兜底 | DeepSeek 直接匹配 | 关键词匹配不足 3 个时，AI 从全部素材中语义选择 |
| 精排 | DeepSeek 语义重排序 | 候选 ≥3 个时，AI 评估语义相关性重新打分排序 |

### 降级方案

- DeepSeek API 不可用时：纯关键词匹配
- 关键词匹配 0 结果时：返回素材库前 3 个作为兜底推荐
- 降级模式下界面会显示「降级模式」标签

### 选择理由

- 关键词匹配保证基础可用性和速度
- DeepSeek 语义评分提供智能推荐和可解释的匹配理由
- 混合方案兼顾准确性和鲁棒性

## API 接口

### 字幕

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /api/subtitles/parse | 提交字幕，AI 分段 |
| GET | /api/subtitles/tasks | 任务列表 |
| GET | /api/subtitles/tasks/{id} | 任务详情+分段 |
| PUT | /api/subtitles/segments/{id} | 编辑片段 |
| POST | /api/subtitles/tasks/{id}/match | 执行素材匹配 |
| GET | /api/subtitles/tasks/{id}/matches | 查看匹配结果 |
| POST | /api/matches/{id}/select | 选中素材 |

### 素材

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | /api/materials | 上传素材（自动生成标签） |
| GET | /api/materials | 素材列表（支持搜索） |
| PUT | /api/materials/{id} | 编辑素材信息 |
| DELETE | /api/materials/{id} | 删除素材 |

## 启动方法

### 1. 后台

```bash
cd D:\Project\121\timu2\backend
pip install fastapi uvicorn sqlalchemy httpx python-multipart pillow aiofiles

# 设置 DeepSeek API Key
set DEEPSEEK_API_KEY=sk-xxxxx   # Windows CMD
# 或
export DEEPSEEK_API_KEY=sk-xxxxx  # Git Bash

# 生成演示数据（首次运行）
python generate_demo_data.py

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload
```

### 2. 前端

```bash
cd D:\Project\121\timu2\frontend
npm install
npx vite --host 0.0.0.0 --port 5174
```

浏览器打开 http://localhost:5174

## 测试步骤

1. 打开 http://localhost:5174
2. 粘贴一段字幕文本（建议 5-10 句，中英文均可）
3. 点击「提交解析」，等待 AI 分段完成
4. 查看分段结果和提取的关键词
5. 切换到「素材库」标签，确认 12 个演示素材已就绪
6. 返回任务列表，点击「匹配素材」
7. 点击「重新匹配」，等待 AI 匹配完成
8. 查看每段字幕下方推荐的 3 个素材及匹配理由
9. 点击某张素材卡片进行选中（绿色边框）
10. 刷新页面验证选中结果仍在

## 演示环境

- 演示字幕：见测试步骤中的 AI 生成文本
- 演示素材：12 张涵盖科技/商务/自然/AI/数据/设计/云服务/用户等主题的占位图
- AI 服务：需配置 DeepSeek API Key

## 技术决策

| 决策 | 选择 | 理由 |
|---|---|---|
| 后台框架 | FastAPI + SQLite | 与题目一统一技术栈 |
| 前端 | Vue 3 + Element Plus | 后台管理组件丰富 |
| AI 服务 | DeepSeek Chat API | 性价比高，中文能力强 |
| 匹配策略 | 关键词+语义混合 | 兼顾准确性和鲁棒性 |
| 异步方式 | async/await | FastAPI 原生支持 |
| 素材存储 | 本地文件系统 | 简单直接 |

## 语音识别方案说明

本系统以「粘贴字幕文本」作为稳定演示入口。如需接入真实语音识别，推荐方案：

1. **DeepSeek 多模态**（如支持）：直接上传音频文件
2. **Whisper API**（OpenAI）：开源且准确率高
3. **阿里云语音识别**：国内服务，中文识别效果好

接入方式：在后台新增 `/api/upload-audio` 端点，调用语音识别 API 获得文本后，复用现有的字幕分段和素材匹配流程。

## AI 辅助开发范围

- **架构设计**：Claude 主导技术选型和模块划分
- **代码生成**：Claude 生成全部 Python/Vue 代码
- **问题排查**：Claude 辅助前端路由调试和 API 联调
- **人工负责**：决策选型、配置 DeepSeek API、验收测试

## 已知问题

1. 无用户登录认证，管理后台公开访问
2. 仅支持粘贴文本输入，语音识别需额外接入
3. 素材仅支持图片上传，视频素材需扩展
4. 大素材量（>1000）时匹配性能需优化
5. 未配置 HTTPS（公网演示通过 ngrok 隧道提供）

## 后续优化方向

- [ ] 语音/视频上传 + 自动语音识别
- [ ] 视频时间轴预览
- [ ] 拖动排序字幕片段
- [ ] 素材批量上传
- [ ] 匹配结果导出
- [ ] 自动化测试
- [ ] Docker 部署方案
