<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowRight, ArrowUpRight, BookOpen, Compass, Quote } from 'lucide-vue-next'
import { api } from '../api'
import type { Arc, CharacterSummary, InsightSummary, Meta } from '../types'
import CharacterCard from '../components/CharacterCard.vue'
import { confidenceTone } from '../lib/format'

const meta = ref<Meta | null>(null)
const arcs = ref<Arc[]>([])
const insights = ref<InsightSummary[]>([])
const characters = ref<CharacterSummary[]>([])
const loading = ref(true)
const error = ref('')
const heroPortrait = '/portraits/xiao-shuo-jia.webp'

const featuredChapter = computed(() => {
  const all = arcs.value.flatMap((arc) => arc.chapters)
  return all.find((chapter) => chapter.slug === 'yesterday-cage-01') ?? all[0] ?? null
})

const featuredCharacters = computed(() => {
  const picks = characters.value.filter((item) => item.featured)
  return (picks.length ? picks : characters.value).slice(0, 4)
})

const leadInsight = computed(() => insights.value[0] ?? null)

onMounted(async () => {
  try {
    const [metaData, arcData, insightData, characterData] = await Promise.all([
      api.meta(),
      api.stories(),
      api.insights(),
      api.characters(),
    ])
    meta.value = metaData
    arcs.value = arcData
    insights.value = insightData
    characters.value = characterData
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-if="loading" class="home-loading container">
    <span class="spinner" />
    正在打开档案室
  </div>

  <div v-else-if="error" class="state container">
    <strong>档案室暂时无法进入</strong>
    <p>{{ error }}</p>
    <p class="muted">请确认后端运行在 8000 端口。</p>
  </div>

  <template v-else>
    <section class="hero">
      <div class="container hero-grid">
        <div class="hero-copy">
          <p class="kicker">IDENTITY V · STORY ARCHIVE</p>
          <h1 class="serif">
            庄园的每一页，<br />
            <span class="hero-emphasis">都有人撒了谎。</span>
          </h1>
          <p class="hero-lede">
            一座庄园，一场被反复记录的狂欢游戏，和一群记不住自己来过的人。
            这里不急着给出答案，只把证词、物证与推论摊开，供你重读。
          </p>
          <div class="hero-actions">
            <RouterLink to="/characters" class="btn btn-primary">
              进入人物索引
              <ArrowRight :size="15" />
            </RouterLink>
            <RouterLink to="/stories/manor-commission" class="btn btn-ghost">
              从序章开始读
            </RouterLink>
          </div>
          <p class="hero-note">
            非官方资料站 · 数据快照 {{ meta?.fetched_at.slice(0, 10).replaceAll('-', '.') }}
          </p>
        </div>

        <div class="hero-art">
          <div class="hero-plate">
            <div class="hero-plate__top">
              <span class="mono">PLATE 01</span>
              <span class="mono">ORPHEUS</span>
            </div>
            <img
              :src="heroPortrait"
              alt="小说家立绘"
              class="hero-portrait"
              @error="($event.target as HTMLImageElement).style.display = 'none'"
            />
            <div class="hero-plate__caption">
              <span class="serif">小说家</span>
              <span>奥尔菲斯 · 侦探 / 记录者</span>
            </div>
          </div>
          <div class="hero-quote">
            <Quote :size="18" :stroke-width="1.2" />
            <p class="serif">「从记忆中醒来。」</p>
            <span class="mono">— 重逢之时 · 第八幕</span>
          </div>
          <div class="hero-side-index mono">ARCHIVE / 001—091</div>
        </div>
      </div>

      <div class="container">
        <div class="hero-stats">
          <div>
            <strong class="serif">{{ meta?.characters ?? 91 }}</strong>
            <span>位角色档案</span>
          </div>
          <div>
            <strong class="serif">{{ meta?.chapters ?? 11 }}</strong>
            <span>个剧情章节</span>
          </div>
          <div>
            <strong class="serif">{{ meta?.insights ?? 5 }}</strong>
            <span>篇叙事专题</span>
          </div>
          <div class="hero-stats__note">
            <Compass :size="15" />
            <span>从人物进入，沿证据阅读，<br />在反证处停下。</span>
          </div>
        </div>
      </div>
    </section>

    <section class="section archive-section">
      <div class="container">
        <div class="section-head">
          <div>
            <span class="section-index">01 / THIS ISSUE</span>
            <h2>本期档案</h2>
          </div>
          <p>
            暴雨困住主宅。爱丽丝循着「羔羊」的卡片走进东翼，旧日门扉后，是她一直不敢回去的生日会。
          </p>
        </div>

        <div v-if="featuredChapter" class="featured-chapter">
          <RouterLink :to="`/stories/${featuredChapter.slug}`" class="chapter-visual">
            <span class="chapter-visual__eyebrow">{{ featuredChapter.arc_title }}</span>
            <span class="chapter-visual__number serif">
              {{ String(featuredChapter.order).padStart(2, '0') }}
            </span>
            <div class="chapter-visual__quote">
              <Quote :size="17" :stroke-width="1.2" />
              <p class="serif">{{ featuredChapter.quote || '档案尚未完全解密。' }}</p>
            </div>
            <span class="chapter-visual__cta">
              阅读本章 <ArrowUpRight :size="14" />
            </span>
          </RouterLink>

          <div class="featured-copy">
            <p class="eyebrow">FEATURED CHAPTER</p>
            <h3 class="serif">{{ featuredChapter.title }}</h3>
            <p class="featured-summary">{{ featuredChapter.summary }}</p>
            <div class="featured-people">
              <span class="eyebrow">IN THIS CHAPTER</span>
              <div class="people-row">
                <RouterLink
                  v-for="person in featuredChapter.characters.slice(0, 5)"
                  :key="person.slug"
                  :to="`/characters/${person.slug}`"
                  class="person-chip"
                >
                  <img v-if="person.portrait" :src="person.portrait" :alt="person.name" loading="lazy" />
                  <span>{{ person.name }}</span>
                </RouterLink>
              </div>
            </div>
            <RouterLink :to="`/stories/${featuredChapter.slug}`" class="btn btn-text">
              进入章节 <ArrowRight :size="14" />
            </RouterLink>
          </div>
        </div>
      </div>
    </section>

    <section class="section characters-section">
      <div class="container">
        <div class="section-head">
          <div>
            <span class="section-index">02 / PORTRAITS</span>
            <h2>人物侧写</h2>
          </div>
          <RouterLink to="/characters" class="btn btn-text">
            查看全部 {{ meta?.characters ?? 91 }} 位 <ArrowRight :size="14" />
          </RouterLink>
        </div>
        <div class="character-grid">
          <CharacterCard
            v-for="(character, index) in featuredCharacters"
            :key="character.slug"
            :character="character"
            :index="index + 1"
            variant="portrait"
          />
        </div>
      </div>
    </section>

    <section class="section analysis-section">
      <div class="container analysis-grid">
        <div class="analysis-intro">
          <span class="section-index">03 / ARGUMENTS</span>
          <h2 class="serif">把「剧情」当作<br />可以争论的东西。</h2>
          <p>
            每一篇专题都从一个问题开始，附上证据链、反证与未解问题。
            结论可以被推翻，但推演过程应当留下。
          </p>
          <RouterLink to="/analysis" class="btn btn-ghost">
            进入分析台 <ArrowRight :size="14" />
          </RouterLink>
          <div v-if="leadInsight" class="lead-insight">
            <span class="eyebrow">EDITOR'S PICK</span>
            <RouterLink :to="`/analysis/${leadInsight.slug}`" class="lead-insight__link serif">
              {{ leadInsight.title }}
            </RouterLink>
            <div class="lead-insight__meta">
              <span class="confidence" :class="confidenceTone(leadInsight.confidence)">
                置信度 {{ leadInsight.confidence }}
              </span>
              <span class="muted">{{ leadInsight.related_characters.length }} 位关联人物</span>
            </div>
          </div>
        </div>

        <div class="insight-list">
          <RouterLink
            v-for="(insight, index) in insights.slice(1, 5)"
            :key="insight.slug"
            :to="`/analysis/${insight.slug}`"
            class="insight-row"
          >
            <span class="insight-row__index mono">{{ String(index + 2).padStart(2, '0') }}</span>
            <div class="insight-row__body">
              <h3 class="serif">{{ insight.title }}</h3>
              <p>{{ insight.question }}</p>
              <div class="insight-row__tags">
                <span v-for="tag in insight.tags.slice(0, 2)" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </div>
            <span class="insight-row__confidence">
              <span class="confidence" :class="confidenceTone(insight.confidence)">
                {{ insight.confidence }}
              </span>
            </span>
            <ArrowUpRight :size="16" class="insight-row__arrow" />
          </RouterLink>
        </div>
      </div>
    </section>

    <section class="method-section">
      <div class="container">
        <div class="method-grid">
          <div class="method-head">
            <span class="section-index">04 / HOW TO READ</span>
            <h2 class="serif">如何读这座庄园</h2>
          </div>
          <div class="method-step">
            <span class="mono">01</span>
            <BookOpen :size="18" :stroke-width="1.4" />
            <h3>先读章节</h3>
            <p>跟着事件顺序走一遍，不急着判断谁在说谎。先知道发生了什么。</p>
          </div>
          <div class="method-step">
            <span class="mono">02</span>
            <Quote :size="18" :stroke-width="1.4" />
            <h3>再看证据</h3>
            <p>区分原文、整理与推论。每一句结论都应该能回到一张证据卡。</p>
          </div>
          <div class="method-step">
            <span class="mono">03</span>
            <Compass :size="18" :stroke-width="1.4" />
            <h3>最后看反证</h3>
            <p>如果一种解释无法容纳反证，它就不是分析，只是立场。</p>
          </div>
        </div>
      </div>
    </section>
  </template>
</template>

<style scoped>
.home-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 62vh;
  color: var(--muted);
  font-size: 16px;
}

.home-loading .spinner {
  margin: 0;
}

.hero {
  padding: 74px 0 0;
  border-bottom: 1px solid var(--line);
}

.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(360px, 0.85fr);
  align-items: center;
  gap: 72px;
  padding-bottom: 56px;
}

.hero-copy h1 {
  margin-top: 22px;
  font-size: clamp(44px, 5.6vw, 76px);
  line-height: 1.18;
  font-weight: 600;
  letter-spacing: -0.045em;
}

.hero-emphasis {
  color: var(--clay);
  position: relative;
}

.hero-emphasis::after {
  content: "";
  position: absolute;
  left: 2px;
  right: 2px;
  bottom: 4px;
  height: 6px;
  background: var(--clay-soft);
  z-index: -1;
}

.hero-lede {
  max-width: 520px;
  margin-top: 24px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 2;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 30px;
}

.hero-note {
  margin-top: 24px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.hero-art {
  position: relative;
  display: flex;
  justify-content: flex-end;
  padding: 8px 0 20px;
}

.hero-plate {
  position: relative;
  width: min(390px, 100%);
  margin-right: 52px;
  padding: 14px 14px 0;
  background: var(--surface);
  border: 1px solid var(--line-strong);
  box-shadow: var(--shadow-soft);
}

.hero-plate__top {
  display: flex;
  justify-content: space-between;
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.14em;
}

.hero-portrait {
  width: 100%;
  height: 440px;
  object-fit: contain;
  object-position: center bottom;
  margin-top: 8px;
  filter: saturate(0.9);
}

.hero-plate__caption {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 12px 2px 15px;
  border-top: 1px solid var(--line);
}

.hero-plate__caption .serif {
  font-size: 24px;
  line-height: 1.3;
}

.hero-plate__caption span:last-child {
  color: var(--muted);
  font-size: 16px;
}

.hero-quote {
  position: absolute;
  right: 0;
  bottom: 4px;
  width: 216px;
  padding: 20px 22px;
  background: var(--pine);
  color: #f3f0e7;
  box-shadow: 0 22px 40px -28px rgba(20, 35, 28, 0.7);
}

.hero-quote svg {
  color: rgba(255, 255, 255, 0.5);
}

.hero-quote p {
  margin-top: 14px;
  font-size: 19px;
  line-height: 1.5;
}

.hero-quote span {
  display: block;
  margin-top: 14px;
  color: rgba(255, 255, 255, 0.5);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.hero-side-index {
  position: absolute;
  right: 0;
  top: -22px;
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.18em;
  writing-mode: vertical-rl;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr) 1.2fr;
  border-top: 1px solid var(--line);
}

.hero-stats > div {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding: 22px 24px 22px 0;
  border-right: 1px solid var(--line);
}

.hero-stats > div:nth-child(n + 2) {
  padding-left: 24px;
}

.hero-stats strong {
  font-size: 30px;
  font-weight: 500;
  color: var(--pine);
}

.hero-stats span {
  color: var(--muted);
  font-size: 16px;
}

.hero-stats__note {
  display: flex !important;
  align-items: center !important;
  gap: 12px !important;
  border-right: 0 !important;
  color: var(--muted);
}

.hero-stats__note span {
  line-height: 1.7;
}

.archive-section {
  border-bottom: 1px solid var(--line);
}

.featured-chapter {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr);
  min-height: 420px;
  border: 1px solid var(--line);
  background: var(--surface);
}

.chapter-visual {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 38px 40px;
  overflow: hidden;
  background: var(--pine);
  color: #f2efe5;
}

.chapter-visual::after {
  content: "";
  position: absolute;
  right: -60px;
  bottom: -80px;
  width: 320px;
  height: 320px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 50%;
}

.chapter-visual__eyebrow {
  position: relative;
  z-index: 1;
  color: rgba(255, 255, 255, 0.55);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.chapter-visual__number {
  position: absolute;
  right: 34px;
  top: 20px;
  color: rgba(255, 255, 255, 0.12);
  font-size: 150px;
  line-height: 1;
  font-weight: 500;
}

.chapter-visual__quote {
  position: relative;
  z-index: 1;
  max-width: 340px;
  margin: auto 0;
}

.chapter-visual__quote p {
  margin-top: 14px;
  font-size: clamp(26px, 3vw, 38px);
  line-height: 1.45;
}

.chapter-visual__cta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: rgba(255, 255, 255, 0.75);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.featured-copy {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 44px 46px;
}

.featured-copy h3 {
  margin-top: 14px;
  font-size: clamp(30px, 3.2vw, 44px);
  line-height: 1.25;
}

.featured-summary {
  margin-top: 18px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.95;
}

.featured-people {
  margin-top: 26px;
  padding-top: 20px;
  border-top: 1px solid var(--line);
}

.people-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.person-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 9px 4px 4px;
  border: 1px solid var(--line);
  border-radius: 999px;
  font-size: 16px;
  color: var(--ink-soft);
  transition: border-color 150ms ease;
}

.person-chip:hover {
  border-color: var(--pine);
}

.person-chip img {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  object-fit: cover;
  object-position: center 8%;
  background: var(--paper-deep);
}

.featured-copy .btn-text {
  align-self: flex-start;
  margin-top: 26px;
}

.characters-section {
  border-bottom: 1px solid var(--line);
}

.character-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.analysis-section {
  border-bottom: 1px solid var(--line);
}

.analysis-grid {
  display: grid;
  grid-template-columns: 0.8fr 1.2fr;
  gap: 80px;
}

.analysis-intro h2 {
  margin-top: 18px;
  font-size: clamp(32px, 3.4vw, 48px);
  line-height: 1.3;
}

.analysis-intro > p {
  max-width: 360px;
  margin-top: 20px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

.analysis-intro .btn {
  margin-top: 26px;
}

.lead-insight {
  margin-top: 44px;
  padding-top: 22px;
  border-top: 1px solid var(--line);
}

.lead-insight__link {
  display: block;
  margin-top: 10px;
  font-size: 23px;
  line-height: 1.45;
  transition: color 150ms ease;
}

.lead-insight__link:hover {
  color: var(--clay);
}

.lead-insight__meta {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-top: 12px;
  font-size: 16px;
}

.insight-list {
  border-top: 1px solid var(--line);
}

.insight-row {
  display: grid;
  grid-template-columns: 34px 1fr auto 20px;
  align-items: start;
  gap: 18px;
  padding: 24px 0;
  border-bottom: 1px solid var(--line);
  transition: padding 200ms var(--ease);
}

.insight-row:hover {
  padding-left: 8px;
}

.insight-row__index {
  padding-top: 4px;
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.insight-row__body h3 {
  font-size: 22px;
  line-height: 1.4;
}

.insight-row__body p {
  margin-top: 5px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.7;
}

.insight-row__tags {
  display: flex;
  gap: 5px;
  margin-top: 10px;
}

.insight-row__confidence {
  padding-top: 3px;
}

.insight-row__arrow {
  margin-top: 3px;
  color: var(--line-strong);
  transition: color 150ms ease, transform 150ms ease;
}

.insight-row:hover .insight-row__arrow {
  color: var(--pine);
  transform: translate(2px, -2px);
}

.method-section {
  padding: 56px 0 80px;
  background: var(--paper-deep);
}

.method-grid {
  display: grid;
  grid-template-columns: 1.1fr repeat(3, 1fr);
  gap: 40px;
}

.method-head h2 {
  margin-top: 16px;
  font-size: 32px;
  line-height: 1.3;
}

.method-step {
  position: relative;
  padding-top: 4px;
  border-top: 1px solid var(--line-strong);
}

.method-step > .mono {
  display: block;
  margin-bottom: 22px;
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.12em;
}

.method-step > svg {
  color: var(--pine);
}

.method-step h3 {
  margin-top: 12px;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 600;
}

.method-step p {
  margin-top: 8px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.85;
}

@media (max-width: 1100px) {
  .hero-grid {
    gap: 40px;
  }

  .hero-plate {
    margin-right: 32px;
  }

  .hero-quote {
    width: 190px;
    padding: 16px 18px;
  }

  .hero-portrait {
    height: 380px;
  }

  .analysis-grid {
    gap: 48px;
  }

  .character-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .method-grid {
    grid-template-columns: repeat(3, 1fr);
  }

  .method-head {
    grid-column: 1 / -1;
  }
}

@media (max-width: 900px) {
  .hero {
    padding-top: 48px;
  }

  .hero-grid {
    grid-template-columns: 1fr;
    gap: 36px;
  }

  .hero-art {
    justify-content: flex-start;
    padding-bottom: 28px;
  }

  .hero-plate {
    margin: 0 0 0 24px;
  }

  .hero-side-index {
    display: none;
  }

  .hero-stats {
    grid-template-columns: repeat(3, 1fr);
  }

  .hero-stats__note {
    display: none !important;
  }

  .featured-chapter {
    grid-template-columns: 1fr;
  }

  .chapter-visual {
    min-height: 320px;
    padding: 28px;
  }

  .chapter-visual__quote p {
    font-size: 30px;
  }

  .featured-copy {
    padding: 32px 28px 38px;
  }

  .analysis-grid {
    grid-template-columns: 1fr;
    gap: 38px;
  }

  .method-grid {
    grid-template-columns: 1fr;
    gap: 24px;
  }

  .method-step {
    padding-top: 18px;
  }
}

@media (max-width: 560px) {
  .hero-copy h1 {
    font-size: 42px;
  }

  .hero-art {
    display: none;
  }

  .hero-stats > div {
    flex-direction: column;
    gap: 2px;
    padding: 16px 10px 16px 0;
  }

  .hero-stats > div:nth-child(n + 2) {
    padding-left: 12px;
  }

  .hero-stats strong {
    font-size: 24px;
  }

  .hero-stats span {
    font-size: 16px;
    line-height: 1.5;
  }

  .insight-row {
    grid-template-columns: 24px 1fr 16px;
  }

  .insight-row__confidence {
    display: none;
  }
}
</style>
