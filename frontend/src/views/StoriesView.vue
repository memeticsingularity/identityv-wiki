<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowDown, ArrowRight, ArrowUpRight, BookOpen, Clock3 } from 'lucide-vue-next'
import { api } from '../api'
import type { Arc } from '../types'
import { pad } from '../lib/format'

const arcs = ref<Arc[]>([])
const loading = ref(true)
const error = ref('')

const chapterCount = computed(() => arcs.value.reduce((sum, arc) => sum + arc.chapters.length, 0))

onMounted(async () => {
  try {
    arcs.value = await api.stories()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="stories-page">
    <header class="stories-head container">
      <div class="stories-head__main">
        <p class="kicker">STORY DOSSIER · MAIN LINE</p>
        <h1 class="serif">剧情卷宗</h1>
        <p class="stories-lede">
          从一封委托信开始，到一间秘密书房，再到数年后另一个人的回返。
          主线不是一条直线，而是一层层被药物、日记和谎言覆盖的现场。
        </p>
        <div class="stories-meta">
          <span><BookOpen :size="14" /> {{ arcs.length }} 卷</span>
          <span><Clock3 :size="14" /> {{ chapterCount }} 章</span>
          <span class="mono">READING ORDER · TOP TO BOTTOM</span>
        </div>
      </div>
      <div class="stories-index">
        <span class="eyebrow">VOLUMES</span>
        <RouterLink
          v-for="arc in arcs"
          :key="arc.slug"
          :to="`/stories/${arc.chapters[0]?.slug ?? ''}`"
          class="volume-row"
        >
          <span class="mono">{{ pad(arc.order) }}</span>
          <span class="serif">{{ arc.title }}</span>
          <span class="mono">{{ arc.chapters.length }}</span>
        </RouterLink>
        <div class="scroll-hint">
          <ArrowDown :size="14" />
          向下阅读
        </div>
      </div>
    </header>

    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在展开卷宗
    </div>

    <details v-if="!loading && !error" class="container volume-toc">
      <summary>卷宗目录 · {{ arcs.length }} 卷 {{ chapterCount }} 章</summary>
      <a v-for="arc in arcs" :key="arc.slug" :href="`#${arc.slug}`">
        <span class="mono">{{ pad(arc.order) }}</span>
        <span>{{ arc.title }}</span>
        <span class="mono">{{ arc.chapters.length }} 章</span>
      </a>
    </details>

    <div v-if="error" class="container state">
      <strong>卷宗暂时无法展开</strong>
      <p>{{ error }}</p>
    </div>

    <div v-if="!loading && !error" class="timeline-wrap">
      <div class="container">
        <section v-for="arc in arcs" :id="arc.slug" :key="arc.slug" class="arc-block">
          <div class="arc-meta">
            <div class="arc-number serif">{{ pad(arc.order) }}</div>
            <p class="eyebrow">VOLUME {{ pad(arc.order) }}</p>
            <h2 class="serif">{{ arc.title }}</h2>
            <p class="arc-subtitle">{{ arc.subtitle }}</p>
            <p class="arc-era">{{ arc.era }}</p>
            <p class="arc-summary">{{ arc.summary }}</p>
            <div class="arc-themes">
              <span v-for="theme in arc.themes" :key="theme" class="tag">{{ theme }}</span>
            </div>
            <span class="arc-status">{{ arc.status }}</span>
          </div>

          <div class="arc-chapters">
            <RouterLink
              v-for="chapter in arc.chapters"
              :key="chapter.slug"
              :to="`/stories/${chapter.slug}`"
              class="chapter-row"
            >
              <div class="chapter-row__top">
                <span class="chapter-num serif">{{ pad(chapter.order) }}</span>
                <span class="chapter-era">{{ chapter.era }}</span>
                <span class="chapter-open">
                  阅读 <ArrowUpRight :size="14" />
                </span>
              </div>
              <div class="chapter-row__body">
                <h3 class="serif">{{ chapter.title }}</h3>
                <p>{{ chapter.summary }}</p>
              </div>
              <div class="chapter-row__foot">
                <div class="chapter-people">
                  <span
                    v-for="person in chapter.characters.slice(0, 5)"
                    :key="person.slug"
                    class="chapter-person"
                    :title="person.name"
                  >
                    <img
                      v-if="person.portrait"
                      :src="person.portrait"
                      :alt="person.name"
                      loading="lazy"
                    />
                    <span v-else>{{ person.name.slice(0, 1) }}</span>
                  </span>
                  <span v-if="chapter.characters.length > 5" class="chapter-more">
                    +{{ chapter.characters.length - 5 }}
                  </span>
                </div>
                <ArrowRight :size="15" class="chapter-arrow" />
              </div>
            </RouterLink>
          </div>
        </section>

        <div class="timeline-end">
          <span class="mono">END OF CURRENT ARCHIVE</span>
          <p class="serif">后续卷宗仍在整理。</p>
          <RouterLink to="/analysis" class="btn btn-text">
            先读分析专题 <ArrowRight :size="14" />
          </RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stories-page {
  padding-bottom: 40px;
}

.stories-head {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 330px;
  gap: 80px;
  align-items: end;
  padding: 66px 0 54px;
  border-bottom: 1px solid var(--line);
}

.stories-head h1 {
  margin-top: 18px;
  font-size: clamp(54px, 7vw, 94px);
  line-height: 1.05;
  letter-spacing: -0.055em;
}

.stories-lede {
  max-width: 600px;
  margin-top: 22px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 2;
}

.stories-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 22px;
  margin-top: 28px;
  color: var(--muted);
  font-size: 16px;
}

.stories-meta span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.stories-meta .mono {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.12em;
}

.stories-index {
  padding-bottom: 8px;
}

.volume-row {
  display: grid;
  grid-template-columns: 26px 1fr auto;
  align-items: baseline;
  gap: 12px;
  padding: 13px 0;
  border-bottom: 1px solid var(--line);
  transition: color 160ms ease;
}

.volume-row:first-of-type {
  margin-top: 14px;
  border-top: 1px solid var(--line);
}

.volume-row:hover {
  color: var(--pine);
}

.volume-row .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.volume-row .serif {
  font-size: 17px;
}

.volume-row .mono:last-child {
  color: var(--faint);
}

.scroll-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 24px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.timeline-wrap {
  padding-top: 20px;
}

.volume-toc {
  display: none;
}

@media (max-width: 820px) {
  .volume-toc {
    display: block;
    margin-top: 20px;
    padding: 0 16px;
    background: var(--surface);
    border: 1px solid var(--line);
  }

  .volume-toc summary {
    padding: 14px 0;
    cursor: pointer;
    color: var(--ink-soft);
    font-family: var(--font-display);
    font-size: 18px;
  }

  .volume-toc a {
    display: grid;
    grid-template-columns: 30px 1fr auto;
    gap: 8px;
    padding: 10px 0;
    border-top: 1px solid var(--line);
    color: var(--ink-soft);
    font-size: 16px;
  }

  .volume-toc a:hover {
    color: var(--pine);
  }

  .volume-toc .mono {
    color: var(--gold);
  }
}

.arc-block {
  display: grid;
  scroll-margin-top: 96px;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 70px;
  padding: 58px 0 70px;
  border-bottom: 1px solid var(--line);
}

.arc-meta {
  position: sticky;
  top: 108px;
  align-self: start;
}

.arc-number {
  color: var(--line-strong);
  font-size: 96px;
  line-height: 0.9;
  font-weight: 500;
  margin-bottom: 18px;
}

.arc-meta h2 {
  margin-top: 8px;
  font-size: 32px;
  line-height: 1.3;
}

.arc-subtitle {
  margin-top: 4px;
  color: var(--ink-soft);
  font-size: 16px;
}

.arc-era {
  margin-top: 16px;
  color: var(--clay);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.arc-summary {
  margin-top: 18px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

.arc-themes {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 18px;
}

.arc-status {
  display: block;
  margin-top: 22px;
  color: var(--faint);
  font-size: 16px;
}

.arc-chapters {
  border-top: 1px solid var(--line-strong);
}

.chapter-row {
  display: block;
  padding: 22px 0 24px;
  border-bottom: 1px solid var(--line);
  transition: padding 220ms var(--ease);
}

.chapter-row:hover {
  padding-left: 8px;
}

.chapter-row__top {
  display: flex;
  align-items: center;
  gap: 14px;
}

.chapter-num {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.02em;
}

.chapter-era {
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.chapter-open {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  color: var(--muted);
  font-size: 16px;
  opacity: 0;
  transform: translateX(-4px);
  transition: opacity 180ms ease, transform 180ms ease, color 180ms ease;
}

.chapter-row:hover .chapter-open {
  opacity: 1;
  transform: translateX(0);
  color: var(--pine);
}

.chapter-row__body {
  display: grid;
  grid-template-columns: minmax(160px, 0.35fr) minmax(0, 0.65fr);
  gap: 30px;
  margin-top: 10px;
}

.chapter-row__body h3 {
  font-size: 26px;
  line-height: 1.35;
  transition: color 160ms ease;
}

.chapter-row:hover .chapter-row__body h3 {
  color: var(--pine);
}

.chapter-row__body p {
  color: var(--muted);
  font-size: 16px;
  line-height: 1.85;
}

.chapter-row__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16px;
}

.chapter-people {
  display: flex;
  align-items: center;
}

.chapter-person {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  margin-right: -6px;
  border: 1px solid var(--surface);
  border-radius: 50%;
  background: var(--paper-deep);
  overflow: hidden;
  color: var(--faint);
  font-size: 16px;
}

.chapter-person img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 10%;
}

.chapter-more {
  margin-left: 12px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
}

.chapter-arrow {
  color: var(--line-strong);
  transition: color 160ms ease, transform 160ms ease;
}

.chapter-row:hover .chapter-arrow {
  color: var(--pine);
  transform: translateX(3px);
}

.timeline-end {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding: 64px 0 40px 370px;
}

.timeline-end .mono {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.14em;
}

.timeline-end .serif {
  margin-top: 10px;
  font-size: 26px;
  color: var(--ink-soft);
}

.timeline-end .btn {
  margin-top: 18px;
}

@media (max-width: 1050px) {
  .stories-head {
    grid-template-columns: 1fr 280px;
    gap: 40px;
  }

  .arc-block {
    grid-template-columns: 240px minmax(0, 1fr);
    gap: 40px;
  }

  .timeline-end {
    padding-left: 280px;
  }
}

@media (max-width: 820px) {
  .stories-head {
    grid-template-columns: 1fr;
    align-items: start;
  }

  .stories-index {
    display: none;
  }

  .arc-block {
    grid-template-columns: 1fr;
    gap: 28px;
    padding: 44px 0 54px;
  }

  .arc-meta {
    position: static;
    display: grid;
    grid-template-columns: 64px 1fr;
    column-gap: 18px;
  }

  .arc-number {
    grid-row: 1 / 4;
    font-size: 60px;
    margin: 0;
  }

  .arc-meta .eyebrow,
  .arc-meta h2,
  .arc-subtitle {
    grid-column: 2;
  }

  .arc-era,
  .arc-summary,
  .arc-themes,
  .arc-status {
    grid-column: 1 / -1;
  }

  .chapter-row__body {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .timeline-end {
    padding-left: 0;
  }
}

@media (max-width: 560px) {
  .chapter-row__body h3 {
    font-size: 22px;
  }

  .chapter-open {
    display: none;
  }

  .chapter-row {
    padding: 18px 0 20px;
  }
}
</style>
