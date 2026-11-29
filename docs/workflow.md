# 工作流

## 1. 分支与提交

- `main`：可运行、可展示的稳定线。
- `dev`：日常创作线。本次从空仓库直接建立 `dev`。
- 功能分支（可选）：`feat/<topic>`，完成后 squash 回 `dev`。

提交信息使用 Conventional Commits：

```
feat(web): add character index filters
feat(api): expose story chapters with evidence
data: import 91 character snapshots from BWIKI
docs: define analysis content model
fix(web): keep portrait ratio on narrow cards
chore: add dev scripts and env sample
```

一次提交只做一件事；数据导入与 UI 改动分开；生成物与脚本同批提交，保证可复现。

## 2. 本地启动

```powershell
# 后端
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/build_db.py
uvicorn app.main:app --reload --port 8000

# 前端（另开终端）
cd frontend
npm install
npm run dev
```

前端默认 `http://127.0.0.1:5173`，通过 Vite proxy 把 `/api` 转发到 `8000`。

## 3. 数据管线

```
BWIKI MediaWiki API
      │  scripts/import_bwiki.py（一次性/手动刷新）
      ▼
backend/app/data/*.json   ← 人工校对层（剧情卷宗、分析专题）
      │  scripts/build_db.py
      ▼
backend/app/data/wiki.sqlite3（运行时只读）
      │  FastAPI
      ▼
Vue 3 前端
```

规则：

1. **抓取脚本不进入运行时。** 线上不依赖 BWIKI 可用性。
2. **快照可追溯。** `meta.json` 记录抓取时间、页面数、来源。
3. **人工内容单独存放。** `stories.json` / `insights.json` 不被抓取覆盖。
4. **不编造。** 不确定的设定标注「待考」；分析必须标注置信度与反证。
5. **原文节选克制。** 引用只保留必要短句，其余改写并注明出处。

## 4. 内容工作流（新增一篇分析）

1. 在 `backend/app/data/insights.json` 新建条目，填写 `question`、`thesis`、`confidence`。
2. 每条 `evidence` 必须包含 `source`（页面/章节/推演）与 `type`（原文/整理/推论）。
3. 至少写一条 `counterpoints`，避免单边论证。
4. 在 `stories.json` 的相关章节里挂 `insight_slugs`。
5. 跑 `python scripts/build_db.py`，检查 `/api/insights/{slug}`。
6. 前端验证：专题页、章节页互链、移动端折行。
7. 提交：`content: add <topic> analysis`。

## 5. 完成定义（DoD）

- 代码：类型检查/构建通过；关键 API 有 200 响应。
- 内容：来源、置信度、反证齐全；无「官方未确认却写成事实」。
- 视觉：浅色体系内；桌面/移动端各截图一次；无水平滚动。
- 文档：需求/架构/数据源有变更时同步更新。
- 提交：信息可读，范围单一。

## 6. 验证命令

```powershell
cd backend
python -m pytest -q

cd ..\frontend
npm run typecheck
npm run build
```

如需本地预览生产构建：`npm run preview`。
