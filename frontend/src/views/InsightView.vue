<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  HelpCircle,
  Layers,
  ShieldCheck,
} from 'lucide-vue-next'
import { api } from '../api'
import type { InsightDetail } from '../types'
import TableOfContents from '../components/TableOfContents.vue'
import { confidenceTone, evidenceClass, pad } from '../lib/format'

const route = useRoute()
const insight = ref<InsightDetail | null>(null)
const loading = ref(true)
const error = ref('')

const confidenceCopy = computed(() => {
  const value = insight.value?.confidence ?? ''
  if (value.includes('高')) return '多条独立证据相互支持，且目前没有同样有力的替代解释。'
  if (value.includes('低')) return '主要依赖推断，文本支撑有限，随时可能被新章节修正。'
  return '有明确证据，但存在至少一种同样成立的替代解释。'
})

const tocItems = computed(() => {
  const items = [
    { id: 'argument', label: '论证' },
    { id: 'evidence', label: '证据链' },
    { id: 'counterpoints', label: '反证与未解问题' },
  ]
  if (insight.value?.related_chapters.length) items.push({ id: 'chapters', label: '相关章节' })
  return items
})

async function load(slug: string) {
  loading.value = true
  error.value = ''
  try {
    insight.value = await api.insight(slug)
  } catch (err) {
    error.value = err instanceof Error ? err.message : '专题不存在'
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
</script>

<template>
  <div class="insight-page">
    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在展开论证
    </div>

    <div v-else-if="error || !insight" class="state container">
      <strong>没有找到这篇专题</strong>
      <p>{{ error }}</p>
      <RouterLink to="/analysis" class="btn btn-ghost">返回分析台</RouterLink>
    </div>

    <template v-else>
      <div class="container">
        <nav class="breadcrumbs" aria-label="面包屑">
          <RouterLink to="/">首页</RouterLink>
          <span class="sep">/</span>
          <RouterLink to="/analysis">叙事分析</RouterLink>
          <span class="sep">/</span>
          <span>{{ insight.title }}</span>
        </nav>
      </div>

      <header class="insight-head container">
        <div class="insight-head__meta">
          <span class="mono">ARGUMENT / {{ pad(insight.order) }}</span>
          <span class="confidence" :class="confidenceTone(insight.confidence)">
            置信度 {{ insight.confidence }}
          </span>
        </div>
        <h1 class="serif">{{ insight.title }}</h1>
        <p class="insight-question serif">{{ insight.question }}</p>
        <div class="insight-tags">
          <span v-for="tag in insight.tags" :key="tag" class="tag">{{ tag }}</span>
        </div>
      </header>

      <div class="insight-layout container">
        <main class="insight-main">
          <div class="mobile-toc">
            <TableOfContents :items="tocItems" title="本页目录" />
          </div>
          <section class="thesis-block">
            <span class="eyebrow">THESIS</span>
            <p class="serif">{{ insight.thesis }}</p>
          </section>

          <section id="argument" class="argument-section">
            <div class="article-heading">
              <span class="mono">01</span>
              <h2 class="serif">论证</h2>
              <span class="article-rule" />
            </div>
            <div v-for="(section, index) in insight.sections" :key="section.heading" class="argument-block">
              <span class="argument-number mono">{{ pad(index + 1) }}</span>
              <div>
                <h3 class="serif">{{ section.heading }}</h3>
                <p>{{ section.body }}</p>
              </div>
            </div>
          </section>

          <section id="evidence" class="argument-section">
            <div class="article-heading">
              <span class="mono">02</span>
              <h2 class="serif">证据链</h2>
              <span class="article-rule" />
            </div>
            <div class="evidence-chain">
              <article
                v-for="(evidence, index) in insight.evidence"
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

          <section id="counterpoints" class="argument-section split-arguments">
            <div class="counter-box">
              <div class="counter-box__head">
                <ShieldCheck :size="16" />
                <span>反证 / 替代解释</span>
              </div>
              <ul>
                <li v-for="item in insight.counterpoints" :key="item">{{ item }}</li>
              </ul>
            </div>
            <div class="open-box">
              <div class="counter-box__head">
                <HelpCircle :size="16" />
                <span>未解问题</span>
              </div>
              <ol>
                <li v-for="item in insight.open_questions" :key="item">{{ item }}</li>
              </ol>
            </div>
          </section>

          <section v-if="insight.related_chapters.length" id="chapters" class="argument-section">
            <div class="article-heading">
              <span class="mono">03</span>
              <h2 class="serif">相关章节</h2>
              <span class="article-rule" />
            </div>
            <div class="related-chapters">
              <RouterLink
                v-for="chapter in insight.related_chapters"
                :key="chapter.slug"
                :to="`/stories/${chapter.slug}`"
                class="related-chapter"
              >
                <span class="related-chapter__num serif">{{ pad(chapter.order) }}</span>
                <div>
                  <span class="eyebrow">{{ chapter.arc_title }}</span>
                  <h3 class="serif">{{ chapter.title }}</h3>
                </div>
                <ArrowUpRight :size="15" />
              </RouterLink>
            </div>
          </section>

          <div class="insight-back">
            <RouterLink to="/analysis" class="btn btn-text">
              <ArrowLeft :size="14" /> 返回分析台
            </RouterLink>
          </div>
        </main>

        <aside class="insight-aside">
          <div class="aside-sticky">
            <section class="aside-panel toc-panel">
              <TableOfContents :items="tocItems" title="本页目录" />
            </section>
            <section class="aside-panel">
              <div class="aside-title">
                <span class="eyebrow">CONFIDENCE</span>
                <Layers :size="14" />
              </div>
              <div class="confidence-big">
                <span class="confidence-dot" :class="confidenceTone(insight.confidence)" />
                <strong class="serif">{{ insight.confidence }}</strong>
              </div>
              <p>{{ confidenceCopy }}</p>
            </section>

            <section class="aside-panel">
              <div class="aside-title">
                <span class="eyebrow">CHARACTERS</span>
                <span class="mono">{{ pad(insight.related_characters.length) }}</span>
              </div>
              <div class="aside-people">
                <RouterLink
                  v-for="person in insight.related_characters"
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

            <section class="aside-panel">
              <div class="aside-title">
                <span class="eyebrow">TAGS</span>
              </div>
              <div class="aside-tags">
                <span v-for="tag in insight.tags" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </section>

            <section class="aside-panel aside-note">
              <span class="eyebrow">EDITOR'S NOTE</span>
              <p>
                这篇专题属于玩家推演，不是官方设定。若后续文本推翻结论，页面会保留修订说明。
              </p>
              <RouterLink to="/about" class="aside-link">
                查看来源说明 <ArrowRight :size="12" />
              </RouterLink>
            </section>
          </div>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
.insight-page {
  padding-bottom: 50px;
}

.insight-head {
  padding: 12px 0 42px;
  border-bottom: 1px solid var(--line);
}

.insight-head__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.insight-head h1 {
  max-width: 900px;
  margin-top: 24px;
  font-size: clamp(46px, 6vw, 82px);
  line-height: 1.12;
  letter-spacing: -0.05em;
}

.insight-question {
  max-width: 760px;
  margin-top: 20px;
  color: var(--clay);
  font-size: clamp(20px, 2.4vw, 28px);
  line-height: 1.6;
}

.insight-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 22px;
}

.insight-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 72px;
  padding-top: 44px;
}

.insight-main {
  max-width: var(--reading);
  min-width: 0;
}

.mobile-toc {
  display: none;
  margin-bottom: 28px;
  padding: 0 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.toc-panel {
  padding: 18px 20px 10px;
}

.argument-section {
  scroll-margin-top: 110px;
}

.thesis-block {
  padding: 28px 32px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-left: 3px solid var(--pine);
}

.thesis-block p {
  margin-top: 12px;
  font-size: 21px;
  line-height: 1.8;
}

.argument-section {
  margin-top: 48px;
}

.article-heading {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.article-heading .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.article-heading h2 {
  font-size: 23px;
  font-weight: 600;
  white-space: nowrap;
}

.article-rule {
  flex: 1;
  height: 1px;
  background: var(--line);
}

.argument-block {
  display: grid;
  grid-template-columns: 34px 1fr;
  gap: 16px;
  padding: 20px 0;
  border-bottom: 1px solid var(--line);
}

.argument-block:first-of-type {
  border-top: 1px solid var(--line);
}

.argument-number {
  padding-top: 4px;
  color: var(--gold);
  font-size: 16px;
}

.argument-block h3 {
  font-size: 20px;
}

.argument-block p {
  margin-top: 7px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.95;
}

.evidence-chain {
  counter-reset: evidence;
}

.split-arguments {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.counter-box,
.open-box {
  padding: 22px 24px;
  border: 1px solid var(--line);
}

.counter-box {
  background: var(--clay-soft);
  border-color: transparent;
}

.open-box {
  background: var(--surface);
}

.counter-box__head {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--clay);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.09em;
}

.open-box .counter-box__head {
  color: var(--pine);
}

.counter-box ul,
.open-box ol {
  margin: 14px 0 0;
  padding-left: 16px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.9;
}

.counter-box li + li,
.open-box li + li {
  margin-top: 7px;
}

.related-chapters {
  border-top: 1px solid var(--line);
}

.related-chapter {
  display: grid;
  grid-template-columns: 44px 1fr 20px;
  gap: 14px;
  align-items: center;
  padding: 15px 0;
  border-bottom: 1px solid var(--line);
}

.related-chapter__num {
  color: var(--line-strong);
  font-size: 26px;
  line-height: 1;
}

.related-chapter h3 {
  margin-top: 3px;
  font-size: 18px;
}

.related-chapter > svg {
  color: var(--line-strong);
}

.related-chapter:hover > svg {
  color: var(--pine);
}

.insight-back {
  padding-top: 34px;
}

.aside-sticky {
  position: sticky;
  top: 104px;
  display: grid;
  gap: 14px;
}

.aside-panel {
  padding: 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.aside-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--line);
  color: var(--muted);
}

.confidence-big {
  display: flex;
  align-items: center;
  gap: 10px;
}

.confidence-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--line-strong);
}

.confidence-dot.high {
  background: var(--pine);
}

.confidence-dot.mid {
  background: var(--gold);
}

.confidence-dot.low {
  background: var(--clay);
}

.confidence-big strong {
  font-size: 30px;
  font-weight: 500;
}

.aside-panel > p {
  margin-top: 10px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.8;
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
  width: 26px;
  height: 26px;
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

.aside-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.aside-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 12px;
  color: var(--pine);
  font-size: 16px;
}

@media (max-width: 1000px) {
  .insight-layout {
    grid-template-columns: 1fr;
    gap: 40px;
  }

  .insight-aside {
    display: none;
  }

  .insight-main {
    max-width: none;
  }

  .mobile-toc {
    display: block;
  }
}

@media (max-width: 680px) {
  .split-arguments {
    grid-template-columns: 1fr;
  }

  .thesis-block {
    padding: 22px 20px;
  }

  .thesis-block p {
    font-size: 17px;
  }

  .insight-head h1 {
    font-size: 44px;
  }

  .insight-head__meta {
    align-items: flex-start;
    flex-direction: column;
    gap: 6px;
  }
}
</style>
