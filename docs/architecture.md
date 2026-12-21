# 技术架构

## 1. 选型结论

| 层 | 选择 | 理由 |
|:--|:--|:--|
| 后端 | **Python 3.10 + FastAPI** | 数据清洗、抓取、文本处理都在 Python 生态；Pydantic 输出契约清晰；本地启动成本低 |
| 数据库 | **SQLite（只读）** | 单机资料站足够；零运维；便于把快照一并提交/复制 |
| 前端 | **Vue 3 + TypeScript + Vite** | 单页交互（筛选、图谱、阅读器）开发快；SFC 适合做细颗粒版式；生态轻 |
| 样式 | **原生 CSS + Design Tokens** | 不引入 UI 框架，避免「后台管理系统」观感；版式完全可控 |
| 图谱 | **手写 SVG** | 节点量小（< 120），无需图库；交互与视觉统一 |
| 状态 | **组合式函数 + URL 查询参数** | 筛选可分享；MVP 不需要 Pinia |

> 为什么不是 Java：本项目 90% 的工作是内容建模与文本管线，Spring 的启动/模板成本换不来收益。若未来要多用户协作编辑，再引入独立内容服务即可，前端契约不变。

## 2. 目录

```
identityv-wiki/
├── AGENTS.md
├── docs/
│   ├── requirements.md
│   ├── workflow.md
│   ├── architecture.md
│   ├── data-sources.md
│   └── design-system.md
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI 入口、CORS、静态资源
│   │   ├── db.py              # SQLite 连接与查询
│   │   ├── schemas.py         # Pydantic 响应模型
│   │   ├── repository.py      # 查询/组装
│   │   ├── routers/           # characters / stories / insights / graph / search
│   │   └── data/              # JSON 快照 + portraits + wiki.sqlite3
│   ├── scripts/
│   │   ├── import_bwiki.py
│   │   ├── import_catalog.py
│   │   ├── import_role_days.py
│   │   └── build_db.py
│   └── tests/
└── frontend/
    ├── src/
    │   ├── api/
    │   ├── components/          # 展示组件；ViewportPager = 固定底部分页条
    │   ├── composables/         # useViewportPagination = 动态每页条数
    │   ├── views/
    │   ├── styles/
    │   ├── router.ts
    │   └── types.ts
    └── vite.config.ts
```

## 3. 数据流

1. `import_bwiki.py` 从 BWIKI 拉取角色列表、角色页、关系网页、立绘缩略图。
2. 清洗结果写入 `app/data/characters.json` 与 `app/data/portraits/*.webp`。
3. `import_catalog.py` 从 `分类:时装` / `分类:随身物品` 抓取 3000 余件单件条目（模板 `单时装`、`单随身物品` 等），写入 `app/data/cosmetics.json` 与 `app/data/gallery/<kind>/*.webp` 展示缩略图。
4. `import_role_days.py` 抓 `<角色>信件` 的年份块与七类角色日奖励分类，写入 `app/data/role_days.json` 与 `app/data/role_day/*.webp`。
5. 人工维护 `stories.json`、`insights.json`，通过 `slug` 与角色关联。
6. `build_db.py` 将五份 JSON 写入 SQLite：`characters`、`relations`、`stories`、`chapters`、`insights`、`cosmetics`；角色页的 `skins` / `accessories` 在导入时按名称与品质与图鉴条目对齐（补齐 slug、图片、描述、备注），`role_day_letters` / `role_day_rewards` 按 slug 合并进角色行。
7. API 从 SQLite 读取，复杂字段以 JSON 文本存储，响应时反序列化。
8. 前端启动时拉取 `/api/meta`、页面数据；筛选在客户端完成。

## 4. API 约定

Base：`/api`

| 方法 | 路径 | 说明 |
|:--|:--|:--|
| GET | `/health` | 健康检查 |
| GET | `/meta` | 数据统计、快照日期、来源 |
| GET | `/characters` | 支持 `q/faction/role/difficulty/sort` |
| GET | `/characters/{slug}` | 角色详情 + 关系 + 章节 |
| GET | `/stories` | 卷宗列表（含章节数） |
| GET | `/stories/{slug}` | 卷宗 + 章节摘要 |
| GET | `/chapters/{slug}` | 章节全文、证据、人物、上下章 |
| GET | `/insights` | 分析专题列表 |
| GET | `/insights/{slug}` | 专题详情 |
| GET | `/graph` | 节点与边；支持 `faction` 过滤 |
| GET | `/cosmetics` | 时装与随身物品图鉴；支持 `kind/quality/character/limited/series/season/q/sort` |
| GET | `/cosmetics/{slug}` | 单件藏品详情（含相关条目与所属角色） |
| GET | `/search?q=` | 跨角色/章节/专题/图鉴聚合搜索 |

错误统一为 `{ "detail": "..." }`；所有列表响应带轻量分页字段（MVP 默认全量）。

列表页的分页在客户端完成：API 返回全量快照，`useViewportPagination` 按视口高度与栅格列数算出每页条数，只把当前页渲染进 DOM。图鉴页藏品量大（3000+），改用「加载更多」每次追加 48 条，避免 100 多页翻页；筛选与搜索仍在客户端完成，接口契约不变。

## 5. 部署形态

- 开发：Vite `5205` + Uvicorn `8206`，Vite proxy。
- 生产：`npm run build` 产出 `frontend/dist`，由 FastAPI 挂载为静态站点；同一端口提供 `/api`。
- 也可拆为 Nginx 静态站 + 独立 API，CORS 白名单配置在 `app/config.py`。

图片与其他二进制资产使用 **Git LFS** 管理（规则见 `.gitattributes`）。部署时需要先 `git lfs pull`，否则立绘只会是 130 字节的指针文件。

## 6. 风险与取舍

| 风险 | 处理 |
|:--|:--|
| BWIKI 页面结构变化 | 导入脚本容错；已提交 JSON 快照不依赖线上 |
| 立绘体积大 | 只保存 760px WebP 缩略图，透明底 |
| 剧情设定存在矛盾/吃书 | 分析标注「官方原文/整理/推论」三级；写反证 |
| 版权 | 非商业、署名、禁止批量下载；关于页显著声明 |
| 中文长文本搜索 | MVP 用 `LIKE`；P1 上 FTS5 + 分词 |
