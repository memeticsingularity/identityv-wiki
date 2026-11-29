# AGENTS.md · 夜莺档案

本文件面向在此仓库工作的 AI/人类协作者。先读它，再读 `docs/`。

## 1. 项目是什么

第五人格（Identity V）非官方剧情资料站。前后端分离：

- `backend/`：Python 3.10、FastAPI、SQLite、Pydantic。
- `frontend/`：Vue 3、TypeScript、Vite、原生 CSS。
- 数据快照来自 BWIKI（2026-11-29），运行时不回源。

站点名：**夜莺档案 / Nightingale Archive**。视觉：浅色纸感、衬线标题、细线、松绿 + 陶土。

## 2. 必须遵守

1. **浅色优先。** 不引入深色主题作为默认；不使用紫蓝渐变/玻璃拟态。
2. **不编造设定。** 官方原文、整理、推论三级必须可区分；分析要有反证和置信度。
3. **不替代 BWIKI 的攻略职能。** 不做排位数据、赛事、实时公告。
4. **版权边界。** 非商业；不提交游戏原始资源包；立绘只保留展示用缩略图。
5. **接口契约优先。** 改 API 同步改 `docs/architecture.md` 与前端 `types.ts`。
6. **数据与 UI 分开提交。** 导入脚本、JSON 快照、页面改动分别 commit。
7. **每次交付可运行。** 后端能起、前端能 build；不要留半截路由。

## 3. 常用命令

```powershell
# 后端
cd backend
pip install -r requirements.txt
python scripts/build_db.py
uvicorn app.main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev
npm run typecheck
npm run build
```

## 4. 目录职责

| 路径 | 职责 |
|:--|:--|
| `backend/app/main.py` | FastAPI 实例、CORS、静态挂载 |
| `backend/app/db.py` | SQLite 连接、行转 dict |
| `backend/app/repository.py` | 查询与响应组装 |
| `backend/app/routers/` | 路由层，保持薄 |
| `backend/app/data/characters.json` | 角色快照（抓取 + 少量人工补丁） |
| `backend/app/data/stories.json` | 人工维护的卷宗/章节 |
| `backend/app/data/insights.json` | 人工维护的分析专题 |
| `backend/scripts/import_bwiki.py` | 抓取、清洗、下载立绘 |
| `frontend/src/views/` | 页面级组件 |
| `frontend/src/components/` | 可复用展示组件 |
| `frontend/src/styles/tokens.css` | 设计 token，唯一色值来源 |

## 5. 内容写作规范

- 章节摘要 80–160 字；事件节拍每条 40–90 字。
- 分析段落避免「众所周知」「官方暗示」这类无出处措辞。
- 证据卡字段：`label`、`type`、`source`、`excerpt`、`note`。
- 角色关系写作：`A —[关系]→ B`，附一句证据说明；不确定用「待考」。
- 标题不使用感叹号；引文用中文引号「」；编号用 `01`。

## 6. 提交前检查

```powershell
git status --short
cd backend; python -m pytest -q
cd ..\frontend; npm run typecheck; npm run build
```

- [ ] 没有把 `node_modules`、`.venv`、SQLite 临时文件提交
- [ ] 新页面在 390px 宽无横向滚动
- [ ] 新图片已转 WebP 且 < 300KB
- [ ] 新增分析有 `counterpoints`
- [ ] 文档与实现没有明显漂移

## 7. 当前里程碑

- [x] 需求 / 工作流 / 架构 / 设计系统
- [ ] 91 角色快照与立绘
- [ ] API + SQLite
- [ ] 前端五个主页面
- [ ] 截图验收与提交
