<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ArrowUpRight, Database, HeartHandshake, ShieldCheck } from 'lucide-vue-next'
import { api } from '../api'
import type { Meta } from '../types'
import TableOfContents from '../components/TableOfContents.vue'

const meta = ref<Meta | null>(null)
const snapshot = ref('2026.11.29')

const tocItems = [
  { id: 'why', label: '为什么另做一个页面' },
  { id: 'sources', label: '资料从哪里来' },
  { id: 'evidence', label: '证据分级' },
  { id: 'rights', label: '版权与使用边界' },
  { id: 'stack', label: '技术与更新' },
]

onMounted(async () => {
  try {
    meta.value = await api.meta()
    if (meta.value.fetched_at) {
      snapshot.value = meta.value.fetched_at.slice(0, 10).replaceAll('-', '.')
    }
  } catch {
    // Fall back to the committed snapshot label if the API is unavailable.
  }
})
</script>

<template>
  <div class="about-page">
    <header class="about-head container">
      <p class="kicker">ABOUT · SOURCES · METHOD</p>
      <h1 class="serif">这不是官方站。</h1>
      <p class="about-lede">
        夜莺档案是一个非官方、非商业的第五人格剧情资料站。
        它从 BWIKI 的公开整理出发，把角色、章节与证据重新编排成一条更适合阅读的路径。
      </p>
    </header>

    <div class="container about-grid">
      <main class="about-main">
        <div class="mobile-toc">
          <TableOfContents :items="tocItems" title="本页目录" />
        </div>
        <section id="why">
          <span class="section-index">01 / WHY</span>
          <h2 class="serif">为什么要另做一个页面</h2>
          <p>
            BWIKI 的资料密度很高，角色页、推演、信件、关系网都在同一个地方。
            但对剧情读者来说，问题不是「资料不够」，而是「不知道先读哪一段、哪一句有出处、哪一句是玩家的解释」。
          </p>
          <p>
            这个站点只做三件事：把章节按时间线排好；把证据与推论分开；让关系网可以走。
            攻略、数值、赛事仍然应该去 BWIKI 或官方渠道。
          </p>
        </section>

        <section id="sources">
          <span class="section-index">02 / SOURCES</span>
          <h2 class="serif">资料从哪里来</h2>
          <div class="source-list">
            <a href="https://wiki.biligame.com/dwrg/" target="_blank" rel="noreferrer">
              <div>
                <strong>BWIKI 第五人格 WIKI</strong>
                <p>角色页、关系网页、主线剧情、推演与角色日文本的主要来源。</p>
              </div>
              <ArrowUpRight :size="16" />
            </a>
            <a href="https://wiki.biligame.com/dwrg/分类:时装" target="_blank" rel="noreferrer">
              <div>
                <strong>BWIKI 时装与随身物品条目</strong>
                <p>
                  图鉴的官方图、具体描述、备注与获取方式逐条对应 BWIKI 的单件条目；
                  本站只保存展示用缩略图（WebP）。
                </p>
              </div>
              <ArrowUpRight :size="16" />
            </a>
            <a href="https://id5.163.com/" target="_blank" rel="noreferrer">
              <div>
                <strong>第五人格官方网站</strong>
                <p>角色名称、阵营与官方介绍的核对来源。</p>
              </div>
              <ArrowUpRight :size="16" />
            </a>
            <div class="source-static">
              <div>
                <strong>游戏内文本</strong>
                <p>主线剧情、角色推演、角色日信件，经 BWIKI 转录后做摘要与改写。</p>
              </div>
              <Database :size="16" />
            </div>
          </div>
          <p class="source-note">
            数据快照：{{ snapshot }}。运行时不抓取 BWIKI；若原页面更新，本站需要手动重新导入。
            <template v-if="meta && meta.cosmetics">
              当前收录 {{ meta.cosmetics }} 件藏品（{{ meta.skins }} 件时装 / {{ meta.accessories }} 件随身物品）。
            </template>
          </p>
        </section>

        <section id="evidence">
          <span class="section-index">03 / EVIDENCE</span>
          <h2 class="serif">我们如何标注证据</h2>
          <div class="evidence-legend">
            <div>
              <span class="type-source">原文</span>
              <p>游戏内文本或官方页面的直接节选。仍可能存在叙述者不可靠的问题。</p>
            </div>
            <div>
              <span class="type-arranged">整理</span>
              <p>对多个官方文本的归纳，不加入解释，但可能因版本变化而过时。</p>
            </div>
            <div>
              <span class="type-inference">推论</span>
              <p>玩家视角的解释，附置信度、反证与未解问题，允许被推翻。</p>
            </div>
          </div>
          <p>
            角色页的「关系」来自游戏内事件推理；章节页的「分析」是编辑视角。
            两者不会混用同一种标记。
          </p>
        </section>

        <section id="rights">
          <span class="section-index">04 / RIGHTS</span>
          <h2 class="serif">版权与使用边界</h2>
          <div class="rights-box">
            <ShieldCheck :size="22" :stroke-width="1.3" />
            <div>
              <p>
                第五人格（Identity V）的角色、立绘、游戏文本与商标版权归网易及项目组所有。
                BWIKI 的整理文本版权归其贡献者。本站仅做非商业的同人资料整理与评论。
                时装与随身物品图片为展示用缩略图，不提供原始资源包，也不做批量下载。
              </p>
              <p>
                立绘为页面展示用 760px 透明底 WebP，不是原始素材，也不提供批量下载。
                若权利人提出异议，相关素材会被移除。
              </p>
            </div>
          </div>
        </section>

        <section id="stack">
          <span class="section-index">05 / STACK</span>
          <h2 class="serif">技术与更新</h2>
          <p>
            前端 Vue 3 + TypeScript + Vite，后端 FastAPI + SQLite。
            数据导入脚本把 BWIKI 快照清洗为 JSON，再构建只读数据库。
            所有需求、工作流与数据来源都记录在仓库的 <code>docs/</code> 目录。
          </p>
          <div class="stack-row">
            <span class="tag">Vue 3</span>
            <span class="tag">TypeScript</span>
            <span class="tag">Vite</span>
            <span class="tag">FastAPI</span>
            <span class="tag">SQLite</span>
            <span class="tag">原生 CSS</span>
          </div>
        </section>
      </main>

      <aside class="about-aside">
        <section class="about-toc">
          <TableOfContents :items="tocItems" title="本页目录" />
        </section>
        <div class="about-card">
          <HeartHandshake :size="20" :stroke-width="1.3" />
          <h2 class="serif">给 BWIKI 与考据者</h2>
          <p>
            这个站点的每一条角色资料都建立在 BWIKI 编辑者的长期整理之上。
            如果你发现错误，请优先核对原始页面；也欢迎在仓库里提交修订。
          </p>
        </div>
        <div class="about-card about-card--plain">
          <span class="eyebrow">SNAPSHOT</span>
          <dl>
            <div><dt>抓取日期</dt><dd>{{ snapshot }}</dd></div>
            <div><dt>角色</dt><dd>{{ meta?.characters ?? 91 }}</dd></div>
            <div><dt>剧情章节</dt><dd>{{ meta?.chapters ?? 20 }}</dd></div>
            <div><dt>分析专题</dt><dd>{{ meta?.insights ?? 8 }}</dd></div>
            <div><dt>立绘</dt><dd>{{ meta?.portraits ?? 89 }} 张 · WebP</dd></div>
          </dl>
        </div>
        <RouterLink to="/stories" class="about-cta">
          <span class="eyebrow">START HERE</span>
          <span class="serif">从第一封委托信开始</span>
          <ArrowUpRight :size="15" />
        </RouterLink>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.about-page {
  padding-bottom: 60px;
}

.about-head {
  padding: 66px 0 46px;
  border-bottom: 1px solid var(--line);
}

.about-head h1 {
  max-width: 900px;
  margin-top: 18px;
  font-size: clamp(48px, 7vw, 88px);
  line-height: 1.1;
  letter-spacing: -0.05em;
}

.about-lede {
  max-width: 640px;
  margin-top: 22px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 2;
}

.about-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 80px;
  padding-top: 52px;
}

.about-main section {
  padding-bottom: 42px;
  margin-bottom: 42px;
  border-bottom: 1px solid var(--line);
  scroll-margin-top: 96px;
}

.mobile-toc {
  display: none;
  margin-bottom: 30px;
  padding: 0 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.about-toc {
  padding: 0 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.about-main section:last-child {
  border-bottom: 0;
}

.about-main h2 {
  margin-top: 12px;
  margin-bottom: 18px;
  font-size: clamp(26px, 2.8vw, 34px);
  line-height: 1.3;
}

.about-main p {
  max-width: 680px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 2;
}

.about-main p + p {
  margin-top: 14px;
}

.source-list {
  border-top: 1px solid var(--line);
}

.source-list a,
.source-static {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 16px 0;
  border-bottom: 1px solid var(--line);
}

.source-list a:hover strong {
  color: var(--pine);
}

.source-list strong {
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 600;
}

.source-list p {
  margin-top: 3px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.7;
}

.source-list svg {
  flex-shrink: 0;
  color: var(--line-strong);
}

.source-note {
  margin-top: 14px;
  color: var(--faint) !important;
  font-family: var(--font-mono);
  font-size: 16px !important;
  letter-spacing: 0.06em;
}

.evidence-legend {
  display: grid;
  gap: 12px;
  margin-bottom: 16px;
}

.evidence-legend > div {
  display: grid;
  grid-template-columns: 56px 1fr;
  gap: 14px;
  align-items: start;
}

.evidence-legend p {
  font-size: 16px;
}

.rights-box {
  display: flex;
  align-items: flex-start;
  gap: 18px;
  padding: 24px;
  background: var(--paper-deep);
  border: 1px solid var(--line);
}

.rights-box svg {
  flex-shrink: 0;
  color: var(--clay);
}

.rights-box p {
  font-size: 16px;
}

.rights-box p + p {
  margin-top: 10px;
}

code {
  padding: 2px 5px;
  background: var(--paper-deep);
  font-family: var(--font-mono);
  font-size: 16px;
}

.stack-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 18px;
}

.about-aside {
  display: grid;
  align-content: start;
  gap: 16px;
}

.about-card {
  padding: 22px;
  background: var(--pine);
  color: #f2efe5;
}

.about-card svg {
  color: rgba(255, 255, 255, 0.55);
}

.about-card h2 {
  margin-top: 16px;
  font-size: 23px;
  line-height: 1.4;
}

.about-card p {
  margin-top: 10px;
  color: rgba(255, 255, 255, 0.62);
  font-size: 16px;
  line-height: 1.9;
}

.about-card--plain {
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink);
}

.about-card--plain .eyebrow {
  color: var(--faint);
}

.about-card dl {
  margin: 14px 0 0;
}

.about-card dl > div {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 6px 0;
  border-bottom: 1px solid var(--line);
}

.about-card dt {
  color: var(--faint);
  font-size: 16px;
}

.about-card dd {
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
}

.about-cta {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 20px 22px;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.about-cta .serif {
  font-size: 19px;
  line-height: 1.5;
}

.about-cta svg {
  color: var(--pine);
  margin-top: 4px;
}

@media (max-width: 900px) {
  .about-grid {
    grid-template-columns: 1fr;
    gap: 36px;
  }

  .about-aside {
    grid-template-columns: repeat(2, 1fr);
  }

  .about-toc {
    display: none;
  }

  .mobile-toc {
    display: block;
  }

  .about-cta {
    grid-column: 1 / -1;
  }
}

@media (max-width: 560px) {
  .about-aside {
    grid-template-columns: 1fr;
  }

  .about-head h1 {
    font-size: 46px;
  }

  .source-list a,
  .source-static {
    align-items: flex-start;
  }
}
</style>
