<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Quote,
  ShieldCheck,
} from 'lucide-vue-next'
import { api } from '../api'
import type { Arc, ChapterDetail } from '../types'
import TableOfContents from '../components/TableOfContents.vue'
import {
  confidenceTone,
  evidenceClass,
  pad,
} from '../lib/format'

const route = useRoute()
const chapter = ref<ChapterDetail | null>(null)
const arcs = ref<Arc[]>([])
const loading = ref(true)
const error = ref('')
const progress = ref(0)

const currentArc = computed(() => arcs.value.find((arc) => arc.slug === chapter.value?.arc_slug))
const arcChapters = computed(() => currentArc.value?.chapters ?? [])
const allChapters = computed(() => arcs.value.flatMap((arc) => arc.chapters))
const totalChapters = computed(() => allChapters.value.length)
const globalIndex = computed(() =>
  allChapters.value.findIndex((item) => item.slug === chapter.value?.slug),
)

const confidence = computed(() => chapter.value?.analysis?.confidence ?? '中')

const pageToc = computed(() => {
  const items = [{ id: 'beats', label: '事件' }]
  if (chapter.value?.evidence.length) items.push({ id: 'evidence', label: '证据' })
  if (chapter.value?.analysis) items.push({ id: 'analysis', label: '分析' })
  if (chapter.value?.insights.length) items.push({ id: 'insights', label: '相关专题' })
  return items
})

function updateProgress() {
  const scrollable = document.documentElement.scrollHeight - window.innerHeight
  progress.value = scrollable > 0 ? Math.min(100, (window.scrollY / scrollable) * 100) : 0
}

async function load(slug: string) {
  loading.value = true
  error.value = ''
  try {
    const [chapterData, arcData] = await Promise.all([api.chapter(slug), api.stories()])
    chapter.value = chapterData
    arcs.value = arcData
  } catch (err) {
    error.value = err instanceof Error ? err.message : '章节不存在'
  } finally {
    loading.value = false
    window.scrollTo({ top: 0 })
  }
}

watch(
  () => String(route.params.slug),
  (slug) => load(slug),
  { immediate: true },
)

onMounted(() => window.addEventListener('scroll', updateProgress, { passive: true }))
onBeforeUnmount(() => window.removeEventListener('scroll', updateProgress))
</script>

<template>
  <div class="chapter-page">
    <div class="reading-progress" :style="{ width: `${progress}%` }" />

    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在翻开章节
    </div>

    <div v-else-if="error || !chapter" class="state container">
      <strong>这一页暂时缺失</strong>
      <p>{{ error }}</p>
      <RouterLink to="/stories" class="btn btn-ghost">返回剧情卷宗</RouterLink>
    </div>

    <template v-else>
      <div class="container">
        <nav class="breadcrumbs" aria-label="面包屑">
          <RouterLink to="/">首页</RouterLink>
          <span class="sep">/</span>
          <RouterLink to="/stories">剧情卷宗</RouterLink>
          <span class="sep">/</span>
          <span>{{ chapter.arc_title }}</span>
          <span class="sep">/</span>
          <span>{{ chapter.title }}</span>
        </nav>

        <header class="chapter-head">
          <div class="chapter-head__meta">
            <span class="chapter-head__arc">{{ chapter.arc_title }}</span>
            <span class="mono">{{ chapter.era }}</span>
          </div>
          <div class="chapter-head__grid">
            <div class="chapter-head__number serif">{{ pad(chapter.order) }}</div>
            <div class="chapter-head__copy">
              <h1 class="serif">{{ chapter.title }}</h1>
              <p class="chapter-head__summary">{{ chapter.summary }}</p>
              <div class="chapter-head__foot">
                <span class="mono">
                  第 {{ pad(globalIndex + 1) }} / {{ pad(totalChapters) }} 章
                </span>
                <span class="mono">{{ chapter.evidence.length }} 件证据</span>
                <span class="confidence" :class="confidenceTone(confidence)">
                  分析置信度 {{ confidence }}
                </span>
              </div>
            </div>
          </div>
        </header>

        <div class="chapter-layout">
          <aside class="chapter-toc">
            <div class="toc-sticky">
              <span class="eyebrow">IN THIS VOLUME</span>
              <nav class="toc-list">
                <RouterLink
                  v-for="item in arcChapters"
                  :key="item.slug"
                  :to="`/stories/${item.slug}`"
                  class="toc-row"
                  :class="{ 'is-active': item.slug === chapter.slug }"
                >
                  <span class="mono">{{ pad(item.order) }}</span>
                  <span>{{ item.title }}</span>
                </RouterLink>
              </nav>
              <RouterLink to="/stories" class="toc-back">
                <ChevronLeft :size="13" /> 全部卷宗
              </RouterLink>
              <TableOfContents :items="pageToc" title="本章目录" />
            </div>
          </aside>

          <article class="chapter-article">
            <div class="mobile-toc">
              <TableOfContents :items="pageToc" title="本章目录" />
            </div>
            <blockquote v-if="chapter.quote" class="chapter-quote">
              <Quote :size="22" :stroke-width="1.1" />
              <p class="serif">{{ chapter.quote }}</p>
              <cite class="mono">— 章节引文</cite>
            </blockquote>

            <section id="beats" class="article-section">
              <div class="article-heading">
                <span class="mono">01</span>
                <h2 class="serif">事件</h2>
                <span class="article-rule" />
              </div>
              <div class="beat-list">
                <article v-for="beat in chapter.beats" :key="beat.label" class="beat">
                  <div class="beat-marker">
                    <span class="mono">{{ beat.label }}</span>
                    <span class="beat-dot" />
                  </div>
                  <div class="beat-copy">
                    <h3 class="serif">{{ beat.title }}</h3>
                    <p>{{ beat.text }}</p>
                  </div>
                </article>
              </div>
            </section>

            <section v-if="chapter.evidence.length" id="evidence" class="article-section">
              <div class="article-heading">
                <span class="mono">02</span>
                <h2 class="serif">证据</h2>
                <span class="article-rule" />
              </div>
              <p class="article-note">
                标记为「原文」的条目来自游戏内文本或官方页面；「整理」为归纳；「推论」为玩家视角的解释。
              </p>
              <div class="evidence-list">
                <article
                  v-for="(evidence, index) in chapter.evidence"
                  :key="evidence.label"
                  class="evidence-card"
                >
                  <div class="evidence-card__top">
                    <div class="evidence-card__label">
                      <span class="mono">{{ pad(index + 1) }}</span>
                      {{ evidence.label }}
                    </div>
                    <span :class="`type-${evidenceClass(evidence.type).replace('is-', '')}`">
                      {{ evidence.type }}
                    </span>
                  </div>
                  <p class="evidence-card__excerpt">{{ evidence.excerpt }}</p>
                  <p class="evidence-card__note">{{ evidence.note }}</p>
                  <p class="evidence-card__source">{{ evidence.source }}</p>
                </article>
              </div>
            </section>

            <section v-if="chapter.analysis" id="analysis" class="article-section analysis-section">
              <div class="article-heading">
                <span class="mono">03</span>
                <h2 class="serif">分析</h2>
                <span class="article-rule" />
              </div>
              <div class="analysis-question">
                <span class="eyebrow">QUESTION</span>
                <p class="serif">{{ chapter.analysis.question }}</p>
              </div>
              <div class="analysis-thesis">
                <span class="eyebrow">THESIS</span>
                <p>{{ chapter.analysis.thesis }}</p>
                <span class="confidence" :class="confidenceTone(chapter.analysis.confidence)">
                  置信度 {{ chapter.analysis.confidence }}
                </span>
              </div>

              <div v-if="chapter.analysis.points?.length" class="analysis-points">
                <div
                  v-for="(point, index) in chapter.analysis.points"
                  :key="point.title"
                  class="analysis-point"
                >
                  <span class="mono">{{ pad(index + 1) }}</span>
                  <div>
                    <h3>{{ point.title }}</h3>
                    <p>{{ point.text }}</p>
                  </div>
                </div>
              </div>

              <div v-if="chapter.analysis.counterpoints?.length" class="counterpoints">
                <div class="counterpoints__head">
                  <ShieldCheck :size="15" />
                  <span>反证 / 不确定性</span>
                </div>
                <ul>
                  <li v-for="item in chapter.analysis.counterpoints" :key="item">{{ item }}</li>
                </ul>
              </div>
            </section>

            <section v-if="chapter.insights.length" id="insights" class="article-section related-insights">
              <div class="article-heading">
                <span class="mono">04</span>
                <h2 class="serif">相关专题</h2>
                <span class="article-rule" />
              </div>
              <RouterLink
                v-for="insight in chapter.insights"
                :key="insight.slug"
                :to="`/analysis/${insight.slug}`"
                class="related-insight-row"
              >
                <div>
                  <span class="eyebrow">ANALYSIS</span>
                  <h3 class="serif">{{ insight.title }}</h3>
                  <p>{{ insight.question }}</p>
                </div>
                <ArrowUpRight :size="16" />
              </RouterLink>
            </section>

            <nav class="chapter-pager">
              <RouterLink
                v-if="chapter.prev"
                :to="`/stories/${chapter.prev.slug}`"
                class="pager-card is-prev"
              >
                <span class="eyebrow"><ChevronLeft :size="12" /> 上一章</span>
                <strong class="serif">{{ chapter.prev.title }}</strong>
                <small>{{ chapter.prev.arc_title }}</small>
              </RouterLink>
              <span v-else />
              <RouterLink
                v-if="chapter.next"
                :to="`/stories/${chapter.next.slug}`"
                class="pager-card is-next"
              >
                <span class="eyebrow">下一章 <ChevronRight :size="12" /></span>
                <strong class="serif">{{ chapter.next.title }}</strong>
                <small>{{ chapter.next.arc_title }}</small>
              </RouterLink>
            </nav>
          </article>

          <aside class="chapter-aside">
            <div class="aside-sticky">
              <section class="aside-panel">
                <div class="aside-title">
                  <span class="eyebrow">FILE</span>
                  <BookOpen :size="14" />
                </div>
                <dl class="file-list">
                  <div>
                    <dt>卷宗</dt>
                    <dd>{{ chapter.arc_title }}</dd>
                  </div>
                  <div>
                    <dt>章节</dt>
                    <dd>{{ pad(chapter.order) }} / {{ pad(totalChapters) }}</dd>
                  </div>
                  <div>
                    <dt>时间</dt>
                    <dd>{{ chapter.era }}</dd>
                  </div>
                  <div>
                    <dt>证据</dt>
                    <dd>{{ chapter.evidence.length }} 件</dd>
                  </div>
                  <div>
                    <dt>分析</dt>
                    <dd>{{ confidence }}</dd>
                  </div>
                </dl>
              </section>

              <section v-if="chapter.characters.length" class="aside-panel">
                <div class="aside-title">
                  <span class="eyebrow">APPEARING</span>
                  <span class="mono">{{ pad(chapter.characters.length) }}</span>
                </div>
                <div class="aside-people">
                  <RouterLink
                    v-for="person in chapter.characters"
                    :key="person.slug"
                    :to="`/characters/${person.slug}`"
                    class="aside-person"
                  >
                    <img
                      v-if="person.portrait"
                      :src="person.portrait"
                      :alt="person.name"
                      loading="lazy"
                    />
                    <span class="aside-person__fallback" v-else>{{ person.name.slice(0, 1) }}</span>
                    <span>{{ person.name }}</span>
                  </RouterLink>
                </div>
              </section>

              <section class="aside-panel aside-note">
                <span class="eyebrow">阅读提示</span>
                <p>
                  章节只负责还原事件。对动机与叙事功能的判断，请进入专题页查看完整证据链与反证。
                </p>
                <RouterLink to="/analysis" class="aside-link">
                  打开分析台 <ArrowRight :size="12" />
                </RouterLink>
              </section>
            </div>
          </aside>
        </div>
      </div>

      <div class="container chapter-foot">
        <RouterLink to="/stories" class="btn btn-text">
          <ArrowLeft :size="14" /> 返回全部卷宗
        </RouterLink>
        <span class="mono">NIGHTINGALE ARCHIVE · CHAPTER {{ pad(chapter.order) }}</span>
      </div>
    </template>
  </div>
</template>

<style scoped>
.chapter-page {
  position: relative;
  padding-bottom: 20px;
}

.reading-progress {
  position: fixed;
  left: 0;
  top: 72px;
  z-index: 30;
  height: 2px;
  background: var(--clay);
  transition: width 80ms linear;
}

.chapter-head {
  padding: 10px 0 42px;
  border-bottom: 1px solid var(--line);
}

.chapter-head__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 22px;
}

.chapter-head__arc {
  color: var(--clay);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.chapter-head__meta .mono {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.chapter-head__grid {
  display: grid;
  grid-template-columns: 160px minmax(0, 1fr);
  gap: 48px;
  align-items: start;
}

.chapter-head__number {
  color: var(--line-strong);
  font-size: 150px;
  line-height: 0.75;
  font-weight: 500;
  letter-spacing: -0.06em;
}

.chapter-head__copy h1 {
  max-width: 760px;
  font-size: clamp(42px, 5.5vw, 72px);
  line-height: 1.12;
  letter-spacing: -0.045em;
}

.chapter-head__summary {
  max-width: 760px;
  margin-top: 18px;
  color: var(--ink-soft);
  font-family: var(--font-display);
  font-size: 17px;
  line-height: 1.9;
}

.chapter-head__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 22px;
  margin-top: 26px;
}

.chapter-head__foot .mono {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.chapter-layout {
  display: grid;
  grid-template-columns: 190px minmax(0, 1fr) 250px;
  gap: 54px;
  padding-top: 46px;
}

.chapter-toc,
.chapter-aside {
  position: relative;
}

.toc-sticky,
.aside-sticky {
  position: sticky;
  top: 104px;
}

.toc-list {
  display: grid;
  margin-top: 14px;
  border-top: 1px solid var(--line);
}

.toc-row {
  display: grid;
  grid-template-columns: 24px 1fr;
  gap: 6px;
  padding: 10px 0;
  border-bottom: 1px solid var(--line);
  color: var(--muted);
  font-size: 16px;
  line-height: 1.5;
  transition: color 150ms ease;
}

.toc-row .mono {
  color: var(--faint);
  font-size: 16px;
}

.toc-row:hover,
.toc-row.is-active {
  color: var(--pine);
}

.toc-row.is-active .mono {
  color: var(--gold);
}

.toc-back {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 18px;
  color: var(--muted);
  font-size: 16px;
}

.toc-back:hover {
  color: var(--pine);
}

.chapter-article {
  min-width: 0;
  max-width: var(--reading);
}

.mobile-toc {
  display: none;
  margin-bottom: 28px;
  padding: 0 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.chapter-quote {
  margin-bottom: 44px;
  padding: 10px 0 10px 26px;
  border-left: 2px solid var(--gold);
}

.chapter-quote svg {
  color: var(--gold);
}

.chapter-quote p {
  margin-top: 12px;
  font-size: clamp(24px, 3vw, 34px);
  line-height: 1.55;
  color: var(--ink);
}

.chapter-quote cite {
  display: block;
  margin-top: 12px;
  color: var(--faint);
  font-size: 16px;
  font-style: normal;
  letter-spacing: 0.1em;
}

.article-section {
  margin-bottom: 56px;
  scroll-margin-top: 100px;
}

.article-heading {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 22px;
}

.article-heading .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.article-heading h2 {
  font-size: 24px;
  font-weight: 600;
  white-space: nowrap;
}

.article-rule {
  flex: 1;
  height: 1px;
  background: var(--line);
}

.article-note {
  margin: -8px 0 20px;
  color: var(--faint);
  font-size: 16px;
  line-height: 1.7;
}

.beat-list {
  border-top: 1px solid var(--line);
}

.beat {
  display: grid;
  grid-template-columns: 46px 1fr;
  gap: 12px;
  padding: 22px 0;
  border-bottom: 1px solid var(--line);
}

.beat-marker {
  position: relative;
  display: flex;
  justify-content: center;
}

.beat-marker .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.beat-dot {
  position: absolute;
  left: 0;
  top: 6px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--line-strong);
}

.beat-copy h3 {
  font-size: 20px;
  line-height: 1.4;
}

.beat-copy p {
  margin-top: 7px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.95;
}

.analysis-question {
  padding: 24px 26px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.analysis-question p {
  margin-top: 8px;
  font-size: 21px;
  line-height: 1.6;
}

.analysis-thesis {
  padding: 26px;
  background: var(--clay-soft);
  border-left: 3px solid var(--clay);
}

.analysis-thesis p {
  margin-top: 10px;
  color: var(--ink);
  font-size: 16px;
  line-height: 1.95;
}

.analysis-thesis .confidence {
  margin-top: 14px;
}

.analysis-points {
  margin-top: 10px;
  border-top: 1px solid var(--line);
}

.analysis-point {
  display: grid;
  grid-template-columns: 34px 1fr;
  gap: 12px;
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
}

.analysis-point > .mono {
  padding-top: 3px;
  color: var(--gold);
  font-size: 16px;
}

.analysis-point h3 {
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 600;
}

.analysis-point p {
  margin-top: 5px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

.counterpoints {
  margin-top: 22px;
  padding: 20px 24px;
  border: 1px dashed var(--line-strong);
}

.counterpoints__head {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--clay);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.counterpoints ul {
  margin: 12px 0 0;
  padding-left: 16px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

.counterpoints li + li {
  margin-top: 6px;
}

.related-insights {
  padding-top: 8px;
}

.related-insight-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 18px 0;
  border-bottom: 1px solid var(--line);
}

.related-insight-row:first-of-type {
  border-top: 1px solid var(--line);
}

.related-insight-row h3 {
  margin-top: 4px;
  font-size: 20px;
}

.related-insight-row p {
  margin-top: 4px;
  color: var(--muted);
  font-size: 16px;
}

.related-insight-row > svg {
  color: var(--line-strong);
  flex-shrink: 0;
}

.related-insight-row:hover > svg {
  color: var(--pine);
}

.chapter-pager {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-top: 18px;
}

.pager-card {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 18px 20px;
  border: 1px solid var(--line);
  background: var(--surface);
  transition: border-color 160ms ease;
}

.pager-card:hover {
  border-color: var(--pine);
}

.pager-card .eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.pager-card strong {
  font-size: 19px;
  line-height: 1.4;
}

.pager-card small {
  color: var(--faint);
  font-size: 16px;
}

.pager-card.is-next {
  text-align: right;
  align-items: flex-end;
}

.chapter-aside .aside-panel {
  margin-bottom: 14px;
  padding: 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.aside-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  margin-bottom: 10px;
  border-bottom: 1px solid var(--line);
  color: var(--muted);
}

.file-list {
  margin: 0;
}

.file-list > div {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 5px 0;
}

.file-list dt {
  color: var(--faint);
  font-size: 16px;
}

.file-list dd {
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
  text-align: right;
}

.aside-people {
  display: grid;
  gap: 7px;
}

.aside-person {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--ink-soft);
  font-size: 16px;
}

.aside-person:hover {
  color: var(--pine);
}

.aside-person img,
.aside-person__fallback {
  width: 25px;
  height: 25px;
  border-radius: 50%;
  object-fit: cover;
  object-position: center 10%;
  background: var(--paper-deep);
}

.aside-person__fallback {
  display: grid;
  place-items: center;
  color: var(--faint);
  font-size: 16px;
}

.aside-note p {
  color: var(--muted);
  font-size: 16px;
  line-height: 1.8;
}

.aside-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 12px;
  color: var(--pine);
  font-size: 16px;
}

.chapter-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 56px 0 24px;
  border-top: 1px solid var(--line);
  margin-top: 20px;
}

.chapter-foot .mono {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.1em;
}

@media (max-width: 1200px) {
  .chapter-layout {
    grid-template-columns: 170px minmax(0, 1fr);
    gap: 40px;
  }

  .chapter-aside {
    display: none;
  }
}

@media (max-width: 900px) {
  .chapter-head__grid {
    grid-template-columns: 90px 1fr;
    gap: 24px;
  }

  .chapter-head__number {
    font-size: 94px;
  }

  .chapter-layout {
    grid-template-columns: 1fr;
  }

  .chapter-toc {
    display: none;
  }

  .chapter-article {
    max-width: none;
  }

  .mobile-toc {
    display: block;
  }
}

@media (max-width: 640px) {
  .reading-progress {
    top: 62px;
  }

  .chapter-head {
    padding-top: 0;
  }

  .chapter-head__grid {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .chapter-head__number {
    font-size: 56px;
    line-height: 1;
  }

  .chapter-head__copy h1 {
    font-size: 42px;
  }

  .chapter-head__summary {
    font-size: 16px;
  }

  .chapter-head__meta {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }

  .chapter-layout {
    padding-top: 32px;
  }

  .chapter-pager {
    grid-template-columns: 1fr;
  }

  .pager-card.is-next {
    align-items: flex-start;
    text-align: left;
  }

  .chapter-foot {
    align-items: flex-start;
    flex-direction: column;
    gap: 14px;
  }
}
</style>
