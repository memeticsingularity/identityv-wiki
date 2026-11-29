<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowUpRight, Compass, ScrollText, ShieldCheck } from 'lucide-vue-next'
import { api } from '../api'
import type { InsightSummary } from '../types'
import { confidenceTone, pad } from '../lib/format'

const insights = ref<InsightSummary[]>([])
const loading = ref(true)
const error = ref('')

const lead = computed(() => insights.value[0] ?? null)
const rest = computed(() => insights.value.slice(1))

onMounted(async () => {
  try {
    insights.value = await api.insights()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="analysis-page">
    <header class="analysis-head container">
      <div>
        <p class="kicker">ARGUMENTS · NOT ANSWERS</p>
        <h1 class="serif">叙事分析</h1>
        <p class="analysis-lede">
          这里收录的不是设定集，而是可以被检验的解释。
          每篇专题都从一个问题开始，列出证据、反证与仍未解决的部分。
        </p>
      </div>
      <div class="analysis-method">
        <span class="eyebrow">HOW TO READ</span>
        <div class="method-item">
          <span class="type-source">原文</span>
          <p>游戏内文本、官方页面。</p>
        </div>
        <div class="method-item">
          <span class="type-arranged">整理</span>
          <p>对多个来源的归纳，不加入解释。</p>
        </div>
        <div class="method-item">
          <span class="type-inference">推论</span>
          <p>可被反证的解释，附置信度。</p>
        </div>
      </div>
    </header>

    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在整理论点
    </div>

    <div v-else-if="error" class="container state">
      <strong>分析台暂时无法打开</strong>
      <p>{{ error }}</p>
    </div>

    <template v-else>
      <section v-if="lead" class="container lead-section">
        <RouterLink :to="`/analysis/${lead.slug}`" class="lead-card">
          <div class="lead-card__left">
            <div class="lead-card__meta">
              <span class="mono">FEATURED / {{ pad(lead.order) }}</span>
              <span class="confidence" :class="confidenceTone(lead.confidence)">
                置信度 {{ lead.confidence }}
              </span>
            </div>
            <h2 class="serif">{{ lead.title }}</h2>
            <p class="lead-question">{{ lead.question }}</p>
            <p class="lead-summary">{{ lead.summary }}</p>
            <span class="lead-cta">
              阅读全文 <ArrowUpRight :size="15" />
            </span>
          </div>
          <div class="lead-card__right">
            <ScrollText :size="28" :stroke-width="1.1" />
            <p class="serif">{{ lead.thesis }}</p>
            <div class="lead-tags">
              <span v-for="tag in lead.tags" :key="tag" class="tag">{{ tag }}</span>
            </div>
            <div class="lead-people">
              <span class="eyebrow">RELATED</span>
              <div>
                <RouterLink
                  v-for="person in lead.related_characters.slice(0, 6)"
                  :key="person.slug"
                  :to="`/characters/${person.slug}`"
                  class="lead-person"
                  :title="person.name"
                >
                  <img
                    v-if="person.portrait"
                    :src="person.portrait"
                    :alt="person.name"
                    loading="lazy"
                  />
                  <span v-else>{{ person.name.slice(0, 1) }}</span>
                </RouterLink>
              </div>
            </div>
          </div>
        </RouterLink>
      </section>

      <section class="container insight-grid-section">
        <div class="grid-head">
          <span class="section-index">ALL ARGUMENTS</span>
          <p class="mono">{{ pad(insights.length) }} ENTRIES</p>
        </div>
        <div class="insight-grid">
          <RouterLink
            v-for="(insight, index) in rest"
            :key="insight.slug"
            :to="`/analysis/${insight.slug}`"
            class="insight-card"
          >
            <div class="insight-card__top">
              <span class="insight-card__num serif">{{ pad(index + 2) }}</span>
              <span class="confidence" :class="confidenceTone(insight.confidence)">
                {{ insight.confidence }}
              </span>
            </div>
            <h2 class="serif">{{ insight.title }}</h2>
            <p class="insight-card__question">{{ insight.question }}</p>
            <p class="insight-card__summary">{{ insight.summary }}</p>
            <div class="insight-card__foot">
              <div class="insight-card__tags">
                <span v-for="tag in insight.tags.slice(0, 3)" :key="tag" class="tag">{{ tag }}</span>
              </div>
              <ArrowUpRight :size="16" class="insight-card__arrow" />
            </div>
          </RouterLink>
        </div>
      </section>

      <section class="container analysis-note">
        <div class="analysis-note__icon">
          <ShieldCheck :size="22" :stroke-width="1.3" />
        </div>
        <div>
          <h2 class="serif">关于「置信度」</h2>
          <p>
            置信度只描述推论与现有文本的贴合程度，不代表官方立场。
            如果新文本推翻了一条推论，它会被保留在修订记录里，而不是被悄悄删掉。
          </p>
        </div>
        <div class="analysis-note__legend">
          <span><i class="dot is-high" /> 高：多条独立证据支持</span>
          <span><i class="dot is-mid" /> 中：有证据，但存在替代解释</span>
          <span><i class="dot is-low" /> 低：主要依赖推测，等待新文本</span>
        </div>
      </section>

      <div class="container analysis-cta">
        <Compass :size="18" :stroke-width="1.4" />
        <p class="serif">想先从人物进入？</p>
        <RouterLink to="/characters" class="btn btn-text">
          打开人物索引 <ArrowUpRight :size="14" />
        </RouterLink>
      </div>
    </template>
  </div>
</template>

<style scoped>
.analysis-page {
  padding-bottom: 60px;
}

.analysis-head {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 80px;
  align-items: end;
  padding: 66px 0 46px;
  border-bottom: 1px solid var(--line);
}

.analysis-head h1 {
  margin-top: 18px;
  font-size: clamp(54px, 7vw, 94px);
  line-height: 1.05;
  letter-spacing: -0.055em;
}

.analysis-lede {
  max-width: 560px;
  margin-top: 22px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 2;
}

.analysis-method {
  padding: 20px 22px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.method-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid var(--line);
}

.method-item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.method-item p {
  color: var(--muted);
  font-size: 10px;
  line-height: 1.7;
}

.lead-section {
  padding: 40px 0 48px;
  border-bottom: 1px solid var(--line);
}

.lead-card {
  display: grid;
  grid-template-columns: 1.1fr 0.9fr;
  min-height: 400px;
  border: 1px solid var(--line);
  background: var(--surface);
  transition: border-color 200ms ease;
}

.lead-card:hover {
  border-color: var(--pine);
}

.lead-card__left {
  display: flex;
  flex-direction: column;
  padding: 40px 44px;
}

.lead-card__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  color: var(--faint);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.lead-card__left h2 {
  max-width: 560px;
  margin-top: 32px;
  font-size: clamp(34px, 4vw, 50px);
  line-height: 1.3;
}

.lead-question {
  max-width: 520px;
  margin-top: 18px;
  color: var(--clay);
  font-family: var(--font-display);
  font-size: 17px;
  line-height: 1.7;
}

.lead-summary {
  max-width: 560px;
  margin-top: 16px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.9;
}

.lead-cta {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  margin-top: auto;
  padding-top: 30px;
  color: var(--pine);
  font-size: 11px;
}

.lead-card__right {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 40px 44px;
  background: var(--pine);
  color: #f1eee4;
}

.lead-card__right > svg {
  color: rgba(255, 255, 255, 0.38);
}

.lead-card__right > p {
  margin-top: 22px;
  font-size: 20px;
  line-height: 1.75;
}

.lead-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 24px;
}

.lead-tags .tag {
  border-color: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.7);
}

.lead-people {
  margin-top: 30px;
  padding-top: 18px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}

.lead-people .eyebrow {
  color: rgba(255, 255, 255, 0.38);
}

.lead-people > div {
  display: flex;
  margin-top: 10px;
}

.lead-person {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  margin-right: -6px;
  border: 1px solid var(--pine);
  border-radius: 50%;
  overflow: hidden;
  background: var(--night-soft);
  color: rgba(255, 255, 255, 0.6);
  font-size: 9px;
}

.lead-person img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 10%;
}

.insight-grid-section {
  padding: 48px 0;
}

.grid-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line-strong);
}

.grid-head .section-index {
  margin: 0;
}

.grid-head .mono {
  color: var(--faint);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.insight-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.insight-card {
  display: flex;
  flex-direction: column;
  min-height: 330px;
  padding: 30px 34px;
  border-bottom: 1px solid var(--line);
  border-right: 1px solid var(--line);
  transition: background 180ms ease;
}

.insight-card:nth-child(even) {
  border-right: 0;
}

.insight-card:hover {
  background: var(--surface);
}

.insight-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.insight-card__num {
  color: var(--line-strong);
  font-size: 30px;
  font-weight: 500;
  line-height: 1;
}

.insight-card h2 {
  margin-top: 22px;
  font-size: 28px;
  line-height: 1.4;
}

.insight-card__question {
  margin-top: 8px;
  color: var(--clay);
  font-family: var(--font-display);
  font-size: 14px;
  line-height: 1.7;
}

.insight-card__summary {
  margin-top: 12px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.85;
}

.insight-card__foot {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-top: auto;
  padding-top: 24px;
}

.insight-card__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.insight-card__arrow {
  color: var(--line-strong);
  flex-shrink: 0;
}

.insight-card:hover .insight-card__arrow {
  color: var(--pine);
}

.analysis-note {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) 300px;
  gap: 24px;
  align-items: start;
  margin: 16px auto 60px;
  padding: 32px 36px;
  background: var(--paper-deep);
  border: 1px solid var(--line);
}

.analysis-note__icon {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border: 1px solid var(--line-strong);
  color: var(--pine);
}

.analysis-note h2 {
  font-size: 22px;
}

.analysis-note p {
  max-width: 560px;
  margin-top: 8px;
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.9;
}

.analysis-note__legend {
  display: grid;
  gap: 8px;
  padding-top: 4px;
}

.analysis-note__legend span {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-size: 10px;
}

.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.dot.is-high {
  background: var(--pine);
}

.dot.is-mid {
  background: var(--gold);
}

.dot.is-low {
  background: var(--clay);
}

.analysis-cta {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-top: 24px;
  border-top: 1px solid var(--line);
  color: var(--muted);
}

.analysis-cta .serif {
  font-size: 18px;
  color: var(--ink-soft);
}

.analysis-cta .btn {
  margin-left: auto;
}

@media (max-width: 1000px) {
  .analysis-head {
    grid-template-columns: 1fr;
    gap: 28px;
    align-items: start;
  }

  .analysis-method {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0 16px;
  }

  .analysis-method > .eyebrow {
    grid-column: 1 / -1;
    margin-bottom: 4px;
  }

  .lead-card {
    grid-template-columns: 1fr;
  }

  .lead-card__right {
    padding: 32px 36px;
  }

  .analysis-note {
    grid-template-columns: 40px 1fr;
  }

  .analysis-note__legend {
    grid-column: 2;
  }
}

@media (max-width: 760px) {
  .insight-grid {
    grid-template-columns: 1fr;
  }

  .insight-card {
    border-right: 0;
    padding: 26px 0;
    min-height: auto;
  }

  .lead-card__left,
  .lead-card__right {
    padding: 28px 24px;
  }

  .analysis-note {
    grid-template-columns: 1fr;
    padding: 24px;
  }

  .analysis-note__legend {
    grid-column: auto;
  }
}

@media (max-width: 560px) {
  .analysis-method {
    grid-template-columns: 1fr;
  }

  .analysis-method > .eyebrow {
    grid-column: auto;
  }

  .analysis-cta {
    flex-wrap: wrap;
  }

  .analysis-cta .btn {
    margin-left: 0;
  }
}
</style>
