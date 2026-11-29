<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronDown,
  Mic2,
  Network,
  ScrollText,
  Sparkles,
} from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterDetail } from '../types'
import TableOfContents from '../components/TableOfContents.vue'
import { difficultyMarks, factionClass, factionLabel, pad, splitParagraphs } from '../lib/format'

const route = useRoute()
const character = ref<CharacterDetail | null>(null)
const loading = ref(true)
const error = ref('')
const portraitFailed = ref(false)
const activeSection = ref('profile')

const sourceUrl = computed(() => {
  if (!character.value?.source_name) return 'https://wiki.biligame.com/dwrg/'
  return `https://wiki.biligame.com/dwrg/${encodeURIComponent(character.value.source_name)}`
})

const storyParagraphs = computed(() => splitParagraphs(character.value?.story))
const diaryParagraphs = computed(() => splitParagraphs(character.value?.diary))

const quickFacts = computed(() => {
  if (!character.value) return []
  const facts = [
    { label: '阵营', value: character.value.faction_label || factionLabel[character.value.faction] },
    { label: '性别', value: character.value.gender },
    { label: '生日', value: character.value.birthday },
    { label: '难度', value: difficultyMarks(character.value.difficulty) },
    { label: '上线', value: character.value.release_date },
    { label: '配音', value: character.value.voice?.cn },
    { label: '时装', value: `${character.value.skins.length} 件` },
    { label: '随身物品', value: `${character.value.accessories.length} 件` },
  ]
  return facts.filter((fact) => fact.value)
})

const profileFields = computed(() => {
  if (!character.value) return []
  const profile = character.value.profile || {}
  const labels: Record<string, string> = {
    age: '年龄',
    skills: '擅长',
    interests: '兴趣',
    likes: '喜欢',
    dislikes: '厌恶',
    personality: '性格',
    group: '组别',
    occupation: '职业',
    related: '相关角色',
  }
  return Object.entries(profile)
    .filter(([, value]) => value)
    .map(([key, value]) => ({ label: labels[key] ?? key, value }))
})

const primaryRelation = computed(() => {
  if (!character.value) return []
  return character.value.relations.slice(0, 5)
})

const tocItems = computed(() => {
  const items = [
    { id: 'profile', label: '人物侧写' },
    { id: 'deductions', label: '推演' },
    { id: 'relations', label: '关系网' },
    { id: 'chapters', label: '登场章节' },
  ]
  if (character.value?.skins.length || character.value?.accessories.length) {
    items.push({ id: 'gallery', label: '时装与物品' })
  }
  if (character.value?.role_days.length) items.push({ id: 'role-days', label: '角色日' })
  return items
})

const QUALITY_ORDER = ['稀世', '奇珍', '独特', '罕见']
const qualityClass: Record<string, string> = {
  稀世: 'is-legend',
  奇珍: 'is-epic',
  独特: 'is-unique',
  罕见: 'is-common',
}

function groupByQuality(items: { name: string; quality: string }[]) {
  return QUALITY_ORDER.map((quality) => ({
    quality,
    items: items.filter((item) => item.quality === quality),
  })).filter((group) => group.items.length)
}

const skinGroups = computed(() => groupByQuality(character.value?.skins ?? []))
const accessoryGroups = computed(() => groupByQuality(character.value?.accessories ?? []))

function scrollTo(id: string) {
  activeSection.value = id
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function loadCharacter(slug: string) {
  loading.value = true
  error.value = ''
  portraitFailed.value = false
  activeSection.value = 'profile'
  try {
    character.value = await api.character(slug)
  } catch (err) {
    character.value = null
    error.value = err instanceof Error ? err.message : '角色不存在'
  } finally {
    loading.value = false
    window.scrollTo({ top: 0 })
  }
}

watch(
  () => String(route.params.slug),
  (slug) => loadCharacter(slug),
  { immediate: true },
)
</script>

<template>
  <div v-if="loading" class="container loading-page">
    <span class="spinner" />
    正在调取人物档案
  </div>

  <div v-else-if="error || !character" class="state container">
    <strong>没有找到这份档案</strong>
    <p>{{ error }}</p>
    <RouterLink to="/characters" class="btn btn-ghost">返回人物索引</RouterLink>
  </div>

  <template v-else>
    <div class="container">
      <nav class="breadcrumbs" aria-label="面包屑">
        <RouterLink to="/">首页</RouterLink>
        <span class="sep">/</span>
        <RouterLink to="/characters">人物索引</RouterLink>
        <span class="sep">/</span>
        <span>{{ character.name }}</span>
      </nav>
    </div>

    <section class="character-hero container">
      <div class="portrait-panel">
        <div class="portrait-panel__top">
          <span class="mono">{{ factionLabel[character.faction] }}</span>
          <span class="mono">NO. {{ pad(character.sort_order, 3) }}</span>
        </div>
        <img
          v-if="character.portrait && !portraitFailed"
          :src="character.portrait"
          :alt="`${character.name}立绘`"
          class="portrait-panel__image"
          @error="portraitFailed = true"
        />
        <div v-else class="portrait-panel__empty">PORTRAIT PENDING</div>
        <div class="portrait-panel__bottom">
          <span class="mono">IDENTITY V / CHARACTER FILE</span>
          <span class="mono">NIGHTINGALE</span>
        </div>
      </div>

      <div class="hero-copy">
        <div class="hero-tags">
          <span class="tag" :class="factionClass[character.faction]">
            {{ character.faction_label || factionLabel[character.faction] }}
          </span>
          <span v-for="role in character.roles" :key="role" class="tag">{{ role }}</span>
          <span v-if="character.featured" class="tag tag-gold">本期人物</span>
        </div>
        <h1 class="serif">{{ character.name }}</h1>
        <p class="hero-fullname">{{ character.full_name || '身份待考' }}</p>
        <p v-if="storyParagraphs[0]" class="hero-excerpt">{{ storyParagraphs[0] }}</p>
        <div class="hero-facts">
          <div v-for="fact in quickFacts.slice(0, 4)" :key="fact.label">
            <span>{{ fact.label }}</span>
            <strong>{{ fact.value }}</strong>
          </div>
        </div>
        <div class="hero-actions">
          <a :href="sourceUrl" target="_blank" rel="noreferrer" class="btn btn-ghost">
            BWIKI 原始页面 <ArrowUpRight :size="14" />
          </a>
          <button class="btn btn-text" type="button" @click="scrollTo('chapters')">
            查看登场章节 <ArrowRight :size="14" />
          </button>
        </div>
      </div>
    </section>

    <nav class="section-nav">
      <div class="container section-nav__inner">
        <button
          v-for="item in [
            { id: 'profile', label: '人物侧写' },
            { id: 'deductions', label: '推演' },
            { id: 'relations', label: '关系网' },
            { id: 'chapters', label: '登场章节' },
            { id: 'gallery', label: '时装与物品' },
            { id: 'role-days', label: '角色日' },
          ]"
          :key="item.id"
          type="button"
          :class="{ 'is-active': activeSection === item.id }"
          @click="scrollTo(item.id)"
        >
          {{ item.label }}
        </button>
        <span class="section-nav__source mono">SOURCE / BWIKI · SNAPSHOT 2026.11.29</span>
      </div>
    </nav>

    <div class="container character-body">
      <main class="character-main">
        <section id="profile" class="profile-section">
          <div class="block-head">
            <span class="section-index">01 / PROFILE</span>
            <h2 class="serif">人物侧写</h2>
          </div>
          <div class="prose story-prose">
            <p v-for="(paragraph, index) in storyParagraphs" :key="index">{{ paragraph }}</p>
            <p v-if="!storyParagraphs.length" class="muted">该角色的官方介绍尚未收录。</p>
          </div>

          <div v-if="profileFields.length" class="profile-grid">
            <div v-for="field in profileFields" :key="field.label" class="profile-field">
              <span>{{ field.label }}</span>
              <p>{{ field.value }}</p>
            </div>
          </div>

          <div v-if="character.traits.length" class="traits-block">
            <div class="subhead">
              <h3 class="serif">外在特质与手持物</h3>
              <span class="mono">{{ character.traits.length }} ENTRIES</span>
            </div>
            <div class="traits-list">
              <div v-for="(trait, index) in character.traits" :key="`${trait.name}-${index}`" class="trait-row">
                <span class="mono">{{ pad(index + 1) }}</span>
                <div class="trait-body">
                  <div class="trait-head">
                    <strong>{{ trait.name }}</strong>
                    <small>{{ trait.kind }}</small>
                  </div>
                  <p v-if="trait.description" class="trait-desc">{{ trait.description }}</p>
                </div>
                <Sparkles :size="14" :stroke-width="1.3" />
              </div>
            </div>
          </div>

          <div v-if="diaryParagraphs.length" class="diary-block">
            <div class="diary-block__head">
              <ScrollText :size="16" :stroke-width="1.4" />
              <span>角色日记 · 节选</span>
            </div>
            <p v-for="(paragraph, index) in diaryParagraphs" :key="index" class="serif">{{ paragraph }}</p>
          </div>
        </section>

        <section v-if="character.deductions.length" id="deductions" class="deductions-section">
          <div class="block-head">
            <span class="section-index">02 / DEDUCTION</span>
            <h2 class="serif">推演</h2>
            <p>推演不是官方结论，而是角色在游戏规则下被要求完成的叙述。结论与目标同样值得阅读。</p>
          </div>
          <div class="deduction-list">
            <details
              v-for="deduction in character.deductions"
              :key="deduction.index"
              class="deduction-item"
              :open="deduction.index <= 2"
            >
              <summary>
                <span class="deduction-index mono">{{ pad(deduction.index) }}</span>
                <span class="deduction-title">{{ deduction.title || `推演 ${deduction.index}` }}</span>
                <span class="deduction-content">{{ deduction.content }}</span>
                <ChevronDown :size="15" class="deduction-chevron" />
              </summary>
              <div class="deduction-body">
                <p>{{ deduction.conclusion || '推演结论尚未收录。' }}</p>
              </div>
            </details>
          </div>
        </section>

        <section id="relations" class="relations-section">
          <div class="block-head">
            <span class="section-index">03 / RELATIONS</span>
            <h2 class="serif">关系网</h2>
            <p>关系方向来自游戏内「事件推理」。箭头表示文本中的行为方向，不代表价值判断。</p>
          </div>
          <div v-if="character.relations.length" class="relation-list">
            <article v-for="(relation, index) in character.relations" :key="index" class="relation-row">
              <div class="relation-people">
                <RouterLink
                  v-if="relation.source_character"
                  :to="`/characters/${relation.source_character.slug}`"
                  class="relation-person"
                >
                  <img
                    v-if="relation.source_character.portrait"
                    :src="relation.source_character.portrait"
                    :alt="relation.source_character.name"
                    loading="lazy"
                  />
                  <span>{{ relation.source_character.name }}</span>
                </RouterLink>
                <span v-else class="relation-person is-static">{{ relation.source }}</span>

                <span class="relation-verb">
                  <span class="relation-line" />
                  {{ relation.relation }}
                  <ArrowRight :size="11" />
                </span>

                <RouterLink
                  v-if="relation.target_character"
                  :to="`/characters/${relation.target_character.slug}`"
                  class="relation-person"
                >
                  <img
                    v-if="relation.target_character.portrait"
                    :src="relation.target_character.portrait"
                    :alt="relation.target_character.name"
                    loading="lazy"
                  />
                  <span>{{ relation.target_character.name }}</span>
                </RouterLink>
                <span v-else class="relation-person is-static">{{ relation.target }}</span>
              </div>
              <p class="relation-note">{{ relation.note }}</p>
            </article>
          </div>
          <div v-else class="state inline-state">
            <strong>关系网尚未解锁</strong>
            <p>该角色的关系条目可能随版本或推演进度开放。</p>
          </div>
        </section>

        <section id="chapters" class="chapters-section">
          <div class="block-head">
            <span class="section-index">04 / APPEARANCES</span>
            <h2 class="serif">登场章节</h2>
            <p>按时间线排列。点击进入章节，查看该角色所在的事件与证据。</p>
          </div>
          <div v-if="character.chapters.length" class="appearance-list">
            <RouterLink
              v-for="chapter in character.chapters"
              :key="chapter.slug"
              :to="`/stories/${chapter.slug}`"
              class="appearance-row"
            >
              <span class="appearance-number serif">{{ pad(chapter.order) }}</span>
              <div class="appearance-copy">
                <span class="eyebrow">{{ chapter.arc_title }} · {{ chapter.era }}</span>
                <h3 class="serif">{{ chapter.title }}</h3>
                <p>{{ chapter.summary }}</p>
              </div>
              <ArrowUpRight :size="16" class="appearance-arrow" />
            </RouterLink>
          </div>
          <p v-else class="muted empty-note">该角色暂未进入已整理的主线章节。</p>
        </section>

        <section
          v-if="character.skins.length || character.accessories.length"
          id="gallery"
          class="gallery-section"
        >
          <div class="block-head">
            <span class="section-index">05 / GALLERY</span>
            <h2 class="serif">时装与随身物品</h2>
            <p>
              名称与品质来自 BWIKI 角色图鉴。本站只保留文本索引，不重复托管全部时装图；
              需要看实物图可前往原始页面。
            </p>
          </div>

          <div class="gallery-grid">
            <div v-if="skinGroups.length" class="gallery-column">
              <div class="subhead">
                <h3 class="serif">时装</h3>
                <span class="mono">{{ character.skins.length }} ENTRIES</span>
              </div>
              <div v-for="group in skinGroups" :key="`skin-${group.quality}`" class="gallery-group">
                <div class="gallery-quality">
                  <span class="quality-badge" :class="qualityClass[group.quality]">
                    {{ group.quality }}
                  </span>
                  <span class="mono">{{ group.items.length }}</span>
                </div>
                <ul class="gallery-items">
                  <li v-for="item in group.items" :key="item.name">{{ item.name }}</li>
                </ul>
              </div>
            </div>

            <div v-if="accessoryGroups.length" class="gallery-column">
              <div class="subhead">
                <h3 class="serif">随身物品</h3>
                <span class="mono">{{ character.accessories.length }} ENTRIES</span>
              </div>
              <div
                v-for="group in accessoryGroups"
                :key="`accessory-${group.quality}`"
                class="gallery-group"
              >
                <div class="gallery-quality">
                  <span class="quality-badge" :class="qualityClass[group.quality]">
                    {{ group.quality }}
                  </span>
                  <span class="mono">{{ group.items.length }}</span>
                </div>
                <ul class="gallery-items">
                  <li v-for="item in group.items" :key="item.name">{{ item.name }}</li>
                </ul>
              </div>
            </div>
          </div>

          <p class="gallery-source">
            来源：
            <a :href="sourceUrl" target="_blank" rel="noreferrer">BWIKI · {{ character.source_name }}</a>
          </p>
        </section>

        <section v-if="character.role_days.length" id="role-days" class="role-days-section">
          <div class="block-head">
            <span class="section-index">06 / LETTERS</span>
            <h2 class="serif">角色日</h2>
          </div>
          <div class="role-day-grid">
            <article v-for="day in character.role_days" :key="day.title" class="role-day-card">
              <span class="mono">LETTER</span>
              <h3 class="serif">{{ day.title }}</h3>
              <p>{{ day.content }}</p>
            </article>
          </div>
        </section>
      </main>

      <aside class="character-aside">
        <div class="aside-sticky">
          <section class="aside-panel toc-panel">
            <TableOfContents :items="tocItems" title="本页目录" />
          </section>
          <section class="aside-panel">
            <div class="aside-title">
              <span class="eyebrow">FACT SHEET</span>
              <BookOpen :size="14" />
            </div>
            <dl class="fact-list">
              <div v-for="fact in quickFacts" :key="fact.label">
                <dt>{{ fact.label }}</dt>
                <dd>{{ fact.value }}</dd>
              </div>
              <div v-if="character.aliases">
                <dt>别名</dt>
                <dd>{{ character.aliases }}</dd>
              </div>
              <div v-if="character.price">
                <dt>价格</dt>
                <dd>{{ character.price }}</dd>
              </div>
            </dl>
            <div v-if="character.voice" class="voice-list">
              <div v-if="character.voice.cn">
                <Mic2 :size="13" />
                <span>中配 · {{ character.voice.cn }}</span>
              </div>
              <div v-if="character.voice.jp">
                <Mic2 :size="13" />
                <span>日配 · {{ character.voice.jp }}</span>
              </div>
              <div v-if="character.voice.en">
                <Mic2 :size="13" />
                <span>英配 · {{ character.voice.en }}</span>
              </div>
            </div>
          </section>

          <section class="aside-panel">
            <div class="aside-title">
              <span class="eyebrow">RELATIONS</span>
              <Network :size="14" />
            </div>
            <div v-if="primaryRelation.length" class="aside-relations">
              <div v-for="(relation, index) in primaryRelation" :key="index" class="aside-relation">
                <span>
                  {{ relation.source }}
                  <em>{{ relation.relation }}</em>
                  {{ relation.target }}
                </span>
                <span class="aside-relation__line" />
              </div>
            </div>
            <p v-else class="muted small">暂无公开关系条目。</p>
            <button class="aside-link" type="button" @click="scrollTo('relations')">
              查看全部关系 <ArrowRight :size="12" />
            </button>
          </section>

          <section class="aside-panel aside-note">
            <span class="eyebrow">EDITOR'S NOTE</span>
            <p>
              角色页只呈现可核对的档案与关系。关于动机、象征与叙事功能的判断，
              请进入「叙事分析」，并在证据链中自行检验。
            </p>
            <RouterLink to="/analysis" class="aside-link">
              前往分析台 <ArrowRight :size="12" />
            </RouterLink>
          </section>
        </div>
      </aside>
    </div>

    <div class="container back-row">
      <RouterLink to="/characters" class="btn btn-text">
        <ArrowLeft :size="14" /> 返回人物索引
      </RouterLink>
    </div>
  </template>
</template>

<style scoped>
.loading-page {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 60vh;
  color: var(--muted);
  font-size: 16px;
}

.loading-page .spinner {
  margin: 0;
}

.character-hero {
  display: grid;
  grid-template-columns: 380px minmax(0, 1fr);
  gap: 64px;
  align-items: stretch;
  padding-bottom: 58px;
}

.portrait-panel {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 540px;
  padding: 14px;
  background: linear-gradient(180deg, #f0ece1 0%, #e8e1d3 100%);
  border: 1px solid var(--line-strong);
}

.portrait-panel::after {
  content: "";
  position: absolute;
  inset: 8px;
  border: 1px solid rgba(47, 74, 61, 0.12);
  pointer-events: none;
}

.portrait-panel__top,
.portrait-panel__bottom {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: rgba(32, 36, 31, 0.52);
  font-size: 16px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.portrait-panel__image {
  width: 100%;
  height: 470px;
  flex: 1;
  object-fit: contain;
  object-position: center bottom;
  margin: 8px 0;
}

.portrait-panel__empty {
  display: grid;
  place-items: center;
  flex: 1;
  min-height: 430px;
  color: var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.14em;
}

.portrait-panel__bottom {
  padding-top: 8px;
  border-top: 1px solid rgba(32, 36, 31, 0.12);
}

.hero-copy {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 28px 0;
}

.hero-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.hero-copy h1 {
  margin-top: 20px;
  font-size: clamp(56px, 7vw, 96px);
  line-height: 1.05;
  letter-spacing: -0.06em;
}

.hero-fullname {
  margin-top: 10px;
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.14em;
}

.hero-excerpt {
  max-width: 590px;
  margin-top: 24px;
  padding-left: 18px;
  border-left: 2px solid var(--gold);
  color: var(--ink-soft);
  font-family: var(--font-display);
  font-size: 17px;
  line-height: 1.9;
}

.hero-facts {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  max-width: 620px;
  margin-top: 32px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.hero-facts > div {
  padding: 14px 14px 14px 0;
  border-right: 1px solid var(--line);
}

.hero-facts > div:nth-child(n + 2) {
  padding-left: 14px;
}

.hero-facts > div:last-child {
  border-right: 0;
}

.hero-facts span {
  display: block;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.hero-facts strong {
  display: block;
  margin-top: 5px;
  font-size: 16px;
  font-weight: 500;
  line-height: 1.5;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 20px;
  margin-top: 28px;
}

.section-nav {
  position: sticky;
  top: 72px;
  z-index: 20;
  background: rgba(246, 243, 236, 0.97);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.section-nav__inner {
  display: flex;
  align-items: center;
  gap: 28px;
  min-height: 54px;
}

.section-nav button {
  position: relative;
  padding: 17px 0;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 16px;
  letter-spacing: 0.04em;
}

.section-nav button::after {
  content: "";
  position: absolute;
  left: 0;
  right: 100%;
  bottom: 0;
  height: 1px;
  background: var(--pine);
  transition: right 200ms var(--ease);
}

.section-nav button.is-active,
.section-nav button:hover {
  color: var(--pine);
}

.section-nav button.is-active::after,
.section-nav button:hover::after {
  right: 0;
}

.section-nav__source {
  margin-left: auto;
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.character-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 72px;
  padding-top: 52px;
}

.character-main section {
  padding-bottom: 64px;
  margin-bottom: 56px;
  border-bottom: 1px solid var(--line);
  scroll-margin-top: 138px;
}

.character-main section:last-child {
  border-bottom: 0;
}

.block-head {
  margin-bottom: 28px;
}

.block-head h2 {
  margin-top: 12px;
  font-size: clamp(28px, 3vw, 38px);
  line-height: 1.25;
}

.block-head > p {
  max-width: 620px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.85;
}

.story-prose {
  max-width: var(--reading);
  font-size: 16px;
}

.profile-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0;
  max-width: var(--reading);
  margin-top: 34px;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}

.profile-field {
  display: flex;
  gap: 14px;
  padding: 13px 16px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.profile-field span {
  flex-shrink: 0;
  width: 48px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.profile-field p {
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.7;
}

.traits-block {
  max-width: var(--reading);
  margin-top: 38px;
}

.subhead {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
}

.subhead h3 {
  font-size: 18px;
  font-weight: 600;
}

.subhead .mono {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.traits-list {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0;
}

.trait-row {
  display: grid;
  grid-template-columns: 30px 1fr 18px;
  align-items: start;
  gap: 12px;
  padding: 15px 0;
  border-bottom: 1px solid var(--line);
}

.trait-row > .mono {
  padding-top: 2px;
  color: var(--gold);
  font-size: 16px;
}

.trait-head {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 9px;
}

.trait-head strong {
  font-size: 17px;
  font-weight: 600;
}

.trait-head small {
  color: var(--faint);
  font-size: 16px;
}

.trait-desc {
  margin-top: 6px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.85;
}

.trait-row svg {
  margin-top: 4px;
  color: var(--line-strong);
}

.diary-block {
  max-width: var(--reading);
  margin-top: 36px;
  padding: 26px 28px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.diary-block__head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  color: var(--clay);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.diary-block p {
  font-size: 16px;
  line-height: 2;
  color: var(--ink-soft);
}

.diary-block p + p {
  margin-top: 12px;
}

.deduction-list {
  border-top: 1px solid var(--line);
}

.deduction-item {
  border-bottom: 1px solid var(--line);
}

.deduction-item summary {
  display: grid;
  grid-template-columns: 36px 150px 1fr 18px;
  align-items: baseline;
  gap: 14px;
  padding: 17px 0;
  cursor: pointer;
  list-style: none;
}

.deduction-item summary::-webkit-details-marker {
  display: none;
}

.deduction-index {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.deduction-title {
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
}

.deduction-content {
  color: var(--muted);
  font-size: 16px;
  line-height: 1.7;
}

.deduction-chevron {
  color: var(--line-strong);
  transition: transform 200ms ease;
  align-self: center;
}

.deduction-item[open] .deduction-chevron {
  transform: rotate(180deg);
}

.deduction-body {
  padding: 0 32px 20px 50px;
}

.deduction-body p {
  padding-left: 16px;
  border-left: 1px solid var(--clay);
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.9;
}

.relation-list {
  border-top: 1px solid var(--line);
}

.relation-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 16px 0;
  border-bottom: 1px solid var(--line);
}

.relation-people {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.relation-person {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 16px;
  color: var(--ink);
}

.relation-person:hover {
  color: var(--pine);
}

.relation-person.is-static {
  color: var(--muted);
}

.relation-person img {
  width: 26px;
  height: 26px;
  object-fit: cover;
  object-position: center 10%;
  border-radius: 50%;
  background: var(--paper-deep);
}

.relation-verb {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--clay);
  font-size: 16px;
  letter-spacing: 0.04em;
}

.relation-line {
  width: 18px;
  height: 1px;
  background: var(--line-strong);
}

.relation-note {
  max-width: 260px;
  color: var(--faint);
  font-size: 16px;
  line-height: 1.6;
  text-align: right;
}

.inline-state {
  padding: 44px 24px;
  border: 1px solid var(--line);
  background: var(--surface);
}

.appearance-list {
  border-top: 1px solid var(--line);
}

.appearance-row {
  display: grid;
  grid-template-columns: 58px 1fr 20px;
  gap: 18px;
  padding: 22px 0;
  border-bottom: 1px solid var(--line);
  transition: padding 200ms var(--ease);
}

.appearance-row:hover {
  padding-left: 8px;
}

.appearance-number {
  color: var(--line-strong);
  font-size: 36px;
  line-height: 1;
  font-weight: 500;
}

.appearance-copy h3 {
  margin-top: 5px;
  font-size: 21px;
  line-height: 1.4;
}

.appearance-copy p {
  margin-top: 6px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.75;
}

.appearance-arrow {
  margin-top: 6px;
  color: var(--line-strong);
}

.appearance-row:hover .appearance-arrow {
  color: var(--pine);
}

.empty-note {
  padding: 28px 0;
}

.role-day-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.role-day-card {
  padding: 20px 22px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.role-day-card .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.12em;
}

.role-day-card h3 {
  margin-top: 8px;
  font-size: 18px;
}

.role-day-card p {
  margin-top: 8px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.8;
}

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 44px;
}

.gallery-column {
  min-width: 0;
  padding-top: 14px;
  border-top: 1px solid var(--line-strong);
}

.gallery-group {
  margin-top: 20px;
}

.gallery-quality {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.gallery-quality .mono {
  color: var(--faint);
}

.quality-badge {
  display: inline-flex;
  padding: 2px 0;
  border-bottom: 2px solid var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.quality-badge.is-legend {
  color: #8a6428;
  border-color: var(--gold);
}

.quality-badge.is-epic {
  color: var(--clay);
  border-color: var(--clay);
}

.quality-badge.is-unique {
  color: var(--pine);
  border-color: var(--pine);
}

.quality-badge.is-common {
  color: var(--muted);
  border-color: var(--line-strong);
}

.gallery-items {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.gallery-items li {
  padding: 3px 9px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.6;
}

.gallery-source {
  margin-top: 26px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
  color: var(--faint);
  font-size: 16px;
}

.gallery-source a {
  color: var(--pine);
  border-bottom: 1px solid var(--line-strong);
}

.character-aside {
  position: relative;
}

.toc-panel {
  padding: 18px 20px 10px;
}

.aside-sticky {
  position: sticky;
  top: 148px;
  display: grid;
  gap: 16px;
}

.aside-panel {
  padding: 20px 20px 22px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.aside-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 12px;
  margin-bottom: 14px;
  border-bottom: 1px solid var(--line);
  color: var(--muted);
}

.fact-list {
  margin: 0;
}

.fact-list > div {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  padding: 7px 0;
}

.fact-list dt {
  color: var(--faint);
  font-size: 16px;
}

.fact-list dd {
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
  text-align: right;
  line-height: 1.6;
}

.voice-list {
  display: grid;
  gap: 6px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.voice-list div {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--muted);
  font-size: 16px;
}

.aside-relations {
  display: grid;
  gap: 9px;
}

.aside-relation {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.6;
}

.aside-relation em {
  color: var(--clay);
  font-style: normal;
}

.aside-relation__line {
  flex: 1;
  height: 1px;
  background: var(--line);
}

.aside-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 16px;
  border: 0;
  background: transparent;
  color: var(--pine);
  font-size: 16px;
  padding: 0;
}

.aside-link:hover {
  color: var(--clay);
}

.aside-note p {
  color: var(--muted);
  font-size: 16px;
  line-height: 1.8;
}

.small {
  font-size: 16px;
}

.back-row {
  padding: 12px 0 84px;
}

@media (max-width: 1100px) {
  .character-hero {
    grid-template-columns: 320px minmax(0, 1fr);
    gap: 40px;
  }

  .portrait-panel {
    min-height: 480px;
  }

  .portrait-panel__image {
    height: 410px;
  }

  .character-body {
    gap: 40px;
  }
}

@media (max-width: 900px) {
  .character-hero {
    grid-template-columns: 1fr;
  }

  .portrait-panel {
    max-width: 380px;
    min-height: 440px;
  }

  .portrait-panel__image {
    height: 370px;
  }

  .character-body {
    grid-template-columns: 1fr;
  }

  .character-aside {
    display: none;
  }

  .section-nav__source {
    display: none;
  }

  .deduction-item summary {
    grid-template-columns: 28px 1fr 18px;
  }

  .deduction-content {
    display: none;
  }

  .deduction-body {
    padding-left: 42px;
  }
}

@media (max-width: 640px) {
  .section-nav {
    top: 62px;
  }

  .section-nav__inner {
    gap: 18px;
    overflow-x: auto;
  }

  .section-nav button {
    white-space: nowrap;
  }

  .hero-copy h1 {
    font-size: 60px;
  }

  .hero-facts {
    grid-template-columns: repeat(2, 1fr);
  }

  .hero-facts > div:nth-child(2) {
    border-right: 0;
  }

  .hero-facts > div:nth-child(-n + 2) {
    border-bottom: 1px solid var(--line);
  }

  .profile-grid,
  .role-day-grid,
  .gallery-grid {
    grid-template-columns: 1fr;
  }

  .relation-row {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }

  .relation-note {
    max-width: none;
    text-align: left;
  }

  .appearance-row {
    grid-template-columns: 42px 1fr 16px;
    gap: 12px;
  }

  .appearance-number {
    font-size: 28px;
  }

  .character-body {
    padding-top: 36px;
  }
}
</style>
