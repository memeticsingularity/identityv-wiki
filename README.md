# 夜莺档案 · Nightingale Archive

第五人格（Identity V）非官方剧情资料站。从 BWIKI 的角色与剧情整理出发，重做为更适合**读剧情、看证据、做推论**的浅色编辑式页面。

- 人物索引：91 位角色，支持阵营 / 定位 / 难度 / 关键词筛选
- 角色索引使用方头像；详情页保留全身立绘
- 角色档案：人物侧写、特质（含描述）、推演、角色日、关系网、登场章节、时装/随身物品索引
- 剧情卷宗：5 卷 20 章，事件节拍 + 证据卡 + 分析 + 反证
- 叙事分析：8 篇专题，带置信度、证据链、反证与未解问题
- 关系图谱：交互式 SVG，按阵营与关系类型筛选
- 全局搜索：`Ctrl / Cmd + K`

> 非商业同人项目。角色、立绘与游戏文本版权归网易 / Identity V 项目组所有；资料整理来源见 [docs/data-sources.md](docs/data-sources.md)。

## 技术栈

| 层 | 选择 |
|:--|:--|
| 前端 | Vue 3 + TypeScript + Vite + 原生 CSS |
| 后端 | Python 3.10 + FastAPI |
| 数据 | JSON 快照 → SQLite 只读库 |
| 图谱 | 手写 SVG + 轻量力导向布局 |

选择理由与目录说明见 [docs/architecture.md](docs/architecture.md)。

## 本地运行

需要 Node.js 20+、Python 3.10+，以及 **Git LFS**（立绘等图片以 LFS 指针提交）。

```powershell
# 0. 首次克隆后拉取图片
git lfs install
git lfs pull

# 1. 后端
cd backend
pip install -r requirements.txt
python scripts/build_db.py
uvicorn app.main:app --reload --port 8206

# 2. 前端（另开终端）
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5205>。Vite 会把 `/api`、`/portraits`、`/avatars`、`/gallery-assets`、`/role-day-assets` 代理到 `8206`。

生产构建：

```powershell
cd frontend
npm run build
# FastAPI 会自动挂载 frontend/dist，可直接访问 http://127.0.0.1:8206
```

## 一键启动（Windows）

桌面快捷方式「夜莺档案」使用官方图标（`bin/identityv.ico`），双击后会调用 `bin/start-nightingale.ps1`：

- 仅在 8206 / 5205 未监听时启动对应服务，已在运行则跳过；
- 启动日志写入 `work/logs/`（`backend.*.log`、`frontend.*.log`）；
- 两个端口都就绪后自动打开 <http://127.0.0.1:5205/>；任一服务启动失败会弹窗提示并给出日志目录。

```powershell
# 手动启动 / 停止
powershell -ExecutionPolicy Bypass -File bin\start-nightingale.ps1
powershell -ExecutionPolicy Bypass -File bin\stop-nightingale.ps1
```

新增 `-NoBrowser` 参数可只起服务、不打开浏览器。

## 数据刷新

```powershell
cd backend
python scripts/import_bwiki.py     # 使用本地缓存；--refresh 强制回源
python scripts/import_catalog.py   # 时装 / 随身物品图鉴与缩略图
python scripts/import_role_days.py # 角色日信件正文与每年奖励图标
python scripts/build_db.py
```

`import_bwiki.py` 会抓取角色页、关系网页与 760px 立绘，写入 `backend/app/data/`；`stories.json` 与 `insights.json` 是人工维护内容，不会被覆盖。`import_catalog.py` 从 BWIKI 的 `分类:时装` / `分类:随身物品` 抓取单件条目，写入 `cosmetics.json` 与 `app/data/gallery/`（260px WebP 缩略图）。`import_role_days.py` 抓 `<角色>信件` 页面与七类角色日奖励分类，写入 `role_days.json` 与 `app/data/role_day/`。

## 图片与大文件

- 立绘、截图、PSD、压缩包、视频等二进制文件由 **Git LFS** 管理，规则写在 `.gitattributes`。
- 新增图片后确认 `git lfs ls-files` 能看到对应文件；不要把大文件直接塞进普通 Git 历史。
- 本仓库已用 `git lfs migrate import` 将历史立绘迁移为 LFS 对象。

## 文档

- [需求文档](docs/requirements.md)
- [工作流](docs/workflow.md)
- [技术架构](docs/architecture.md)
- [数据来源与版权](docs/data-sources.md)
- [视觉系统](docs/design-system.md)
- [协作说明](AGENTS.md)

## 目录

```
backend/    FastAPI、SQLite 构建、BWIKI 导入脚本、数据快照
frontend/   Vue 3 页面、设计 token、关系图谱
docs/       需求 / 工作流 / 架构 / 数据源 / 设计系统
```

## 状态

内容版已可运行：91 位角色、5 卷 20 章（主线四卷 + 支线《终场演出》）、8 篇分析专题，角色页包含特质描述、时装与随身物品索引。后续可继续扩展活动剧情长文、证据全文检索、个人批注与阅读进度。
