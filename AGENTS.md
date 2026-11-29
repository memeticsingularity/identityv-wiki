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
3. **全站最小字号 16px。** 不新增小于 16px 的文字；长页面必须提供页内目录（桌面侧栏 + 移动端可展开）。
4. **不替代 BWIKI 的攻略职能。** 不做排位数据、赛事、实时公告。
5. **版权边界。** 非商业；不提交游戏原始资源包；立绘只保留展示用缩略图。
6. **图片与大文件走 Git LFS。** `*.webp`、`*.png`、`*.jpg`、`*.psd`、压缩包等必须由 LFS 管理。
7. **接口契约优先。** 改 API 同步改 `docs/architecture.md` 与前端 `types.ts`。
8. **数据与 UI 分开提交。** 导入脚本、JSON 快照、页面改动分别 commit。
9. **每次交付可运行。** 后端能起、前端能 build；不要留半截路由。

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

## 6. 提交规范

提交信息用中文，前缀标明范围：

```
文档：定义需求与视觉系统
数据：导入角色快照
后端：增加章节接口
前端：重做人物索引
修复：移动端字号溢出
```

一次提交只做一件事；数据导入与 UI 改动分开；生成物与脚本同批提交，保证可复现。

## 7. 提交前检查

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

## 8. 当前里程碑

- [x] 需求 / 工作流 / 架构 / 设计系统
- [x] 91 角色快照、立绘、特质描述、时装与随身物品
- [x] API + SQLite
- [x] 前端主页面
- [x] 主线 4 卷 + 支线 1 卷，共 20 章
- [x] 8 篇叙事分析
- [x] 正文字号 ≥ 16px 与全站目录
- [x] Git LFS 迁移与校验
- [x] 截图验收与提交
