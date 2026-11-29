<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  ChevronDown,
  ScrollText,
  Sparkles,
} from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterDetail, RoleDayLetter, RoleDayReward } from '../types'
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
  if (
    character.value?.role_days.length ||
    character.value?.role_day_letters.length ||
    character.value?.role_day_rewards.length
  ) {
    items.push({ id: 'role-days', label: '角色日' })
  }
  return items
})

const QUALITY_ORDER = ['虚妄杰作', '稀世', '奇珍', '独特', '罕见']
const qualityClass: Record<string, string> = {
  虚妄杰作: 'is-mythic',
  稀世: 'is-legend',
  奇珍: 'is-epic',
  独特: 'is-unique',
  罕见: 'is-common',
}

function groupByQuality<T extends { name: string; quality: string }>(items: T[]) {
  return QUALITY_ORDER.map((quality) => ({
    quality,
    items: items.filter((item) => item.quality === quality),
  })).filter((group) => group.items.length)
}

const skinGroups = computed(() => groupByQuality(character.value?.skins ?? []))
const accessoryGroups = computed(() => groupByQuality(character.value?.accessories ?? []))

interface RoleDayYear {
  index: number
  year: number | null
  letter: RoleDayLetter | null
  reward: RoleDayReward | null
}

const roleDayYears = computed<RoleDayYear[]>(() => {
  if (!character.value) return []
  const map = new Map<number, RoleDayYear>()
  character.value.role_day_letters.forEach((letter, position) => {
    const index = letter.index || position + 1
    const entry = map.get(index) ?? { index, year: null, letter: null, reward: null }
    entry.letter = letter
    entry.year = letter.year
    map.set(index, entry)
  })
  character.value.role_day_rewards.forEach((reward) => {
    const entry = map.get(reward.index) ?? {
      index: reward.index,
      year: null,
      letter: null,
      reward: null,
    }
    entry.reward = reward
    map.set(reward.index, entry)
  })
  return [...map.values()].sort((a, b) => a.index - b.index)
})

const activeYear = ref(0)

const currentRoleDay = computed(
  () => roleDayYears.value.find((entry) => entry.index === activeYear.value) ?? null,
)

watch(roleDayYears, (years) => {
  if (!years.length) {
    activeYear.value = 0
    return
  }
  if (!years.some((entry) => entry.index === activeYear.value)) {
    activeYear.value = years[years.length - 1].index
  }
})

function scrollTo(id: string) {
  activeSection.value = id
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

let scrollFrame = 0

/** 以「章节标题越过吸顶栏」为准更新当前章节，比 IntersectionObserver 更贴近阅读位置 */
function updateActiveSection() {
  const marker = 190
  let current = tocItems.value[0]?.id ?? 'profile'
  for (const item of tocItems.value) {
    const element = document.getElementById(item.id)
    if (element && element.getBoundingClientRect().top <= marker) {
      current = item.id
    }
  }
  activeSection.value = current
}

function onScroll() {
  if (scrollFrame) return
  scrollFrame = requestAnimationFrame(() => {
    scrollFrame = 0
    updateActiveSection()
  })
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
    await nextTick()
    updateActiveSection()
    window.scrollTo({ top: 0 })
  }
}

watch(
  () => String(route.params.slug),
  (slug) => loadCharacter(slug),
  { immediate: true },
)

onMounted(() => window.addEventListener('scroll', onScroll, { passive: true }))
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  cancelAnimationFrame(scrollFrame)
})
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
          v-for="item in tocItems"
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
          <header class="section-bar">
            <span class="section-index">01 / PROFILE</span>
            <h2 class="serif">人物侧写</h2>
          </header>
          <div class="prose story-prose">
            <p v-for="(paragraph, index) in storyParagraphs" :key="index">{{ paragraph }}</p>
            <p v-if="!storyParagraphs.length" class="muted">该角色的官方介绍尚未收录。</p>
          </div>

          <div class="fact-block">
            <div class="subhead">
              <h3 class="serif">档案速览</h3>
              <span class="mono">FACT SHEET</span>
            </div>
            <dl class="fact-grid">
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
              <div v-if="character.voice?.cn">
                <dt>中配</dt>
                <dd>{{ character.voice.cn }}</dd>
              </div>
              <div v-if="character.voice?.jp">
                <dt>日配</dt>
                <dd>{{ character.voice.jp }}</dd>
              </div>
              <div v-if="character.voice?.en">
                <dt>英配</dt>
                <dd>{{ character.voice.en }}</dd>
              </div>
            </dl>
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
          <header class="section-bar">
            <span class="section-index">02 / DEDUCTION</span>
            <h2 class="serif">推演</h2>
          </header>
          <p class="section-lede">
            推演不是官方结论，而是角色在游戏规则下被要求完成的叙述。结论与目标同样值得阅读。
          </p>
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
          <header class="section-bar">
            <span class="section-index">03 / RELATIONS</span>
            <h2 class="serif">关系网</h2>
          </header>
          <p class="section-lede">
            关系方向来自游戏内「事件推理」。箭头表示文本中的行为方向，不代表价值判断。
            未收录进角色库的相关人物以纯文本显示，不做同名猜测。
          </p>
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
          <header class="section-bar">
            <span class="section-index">04 / APPEARANCES</span>
            <h2 class="serif">登场章节</h2>
          </header>
          <p class="section-lede">
            按时间线排列。点击进入章节，查看该角色所在的事件与证据。
          </p>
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
          <header class="section-bar">
            <span class="section-index">05 / GALLERY</span>
            <h2 class="serif">时装与随身物品</h2>
          </header>
          <p class="section-lede">
            图片、具体描述与备注来自 BWIKI 对应条目；本站只保留展示用缩略图。
            点击任意一件可打开完整图鉴，查看获取方式与同系列条目。
          </p>
          <RouterLink :to="`/gallery?character=${character.slug}`" class="gallery-more">
            在时装图鉴中查看 {{ character.name }} 的全部藏品
            <ArrowUpRight :size="14" />
          </RouterLink>

          <div class="gallery-columns">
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
                <div class="gallery-cards">
                  <component
                    :is="item.slug ? RouterLink : 'div'"
                    v-for="item in group.items"
                    :key="item.name"
                    :to="item.slug ? `/gallery?item=${item.slug}` : undefined"
                    class="skin-card"
                    :class="[qualityClass[item.quality], { 'is-linked': item.slug }]"
                  >
                    <span class="skin-card__figure">
                      <img
                        v-if="item.image"
                        :src="item.image"
                        :alt="`${character.name}${item.quality}时装${item.name}`"
                        loading="lazy"
                      />
                      <span v-else class="skin-card__empty">图待补</span>
                      <span v-if="item.limited" class="skin-card__flag">{{ item.limited }}</span>
                    </span>
                    <span class="skin-card__body">
                      <strong class="skin-card__name">{{ item.name }}</strong>
                      <span v-if="item.season" class="skin-card__season mono">第 {{ item.season }} 赛季</span>
                      <span v-if="item.description" class="skin-card__desc" :title="item.description">{{ item.description }}</span>
                      <span v-if="item.note" class="skin-card__note" :title="item.note">{{ item.note }}</span>
                    </span>
                  </component>
                </div>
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
                <div class="gallery-cards">
                  <component
                    :is="item.slug ? RouterLink : 'div'"
                    v-for="item in group.items"
                    :key="item.name"
                    :to="item.slug ? `/gallery?item=${item.slug}` : undefined"
                    class="skin-card"
                    :class="[qualityClass[item.quality], { 'is-linked': item.slug }]"
                  >
                    <span class="skin-card__figure">
                      <img
                        v-if="item.image"
                        :src="item.image"
                        :alt="`${character.name}${item.quality}随身物品${item.name}`"
                        loading="lazy"
                      />
                      <span v-else class="skin-card__empty">图待补</span>
                      <span v-if="item.limited" class="skin-card__flag">{{ item.limited }}</span>
                    </span>
                    <span class="skin-card__body">
                      <strong class="skin-card__name">{{ item.name }}</strong>
                      <span v-if="item.season" class="skin-card__season mono">第 {{ item.season }} 赛季</span>
                      <span v-if="item.description" class="skin-card__desc" :title="item.description">{{ item.description }}</span>
                      <span v-if="item.note" class="skin-card__note" :title="item.note">{{ item.note }}</span>
                    </span>
                  </component>
                </div>
              </div>
            </div>
          </div>

          <p class="gallery-source">
            来源：
            <a :href="sourceUrl" target="_blank" rel="noreferrer">BWIKI · {{ character.source_name }}</a>
          </p>
        </section>

        <section
          v-if="roleDayYears.length || character.role_days.length"
          id="role-days"
          class="role-days-section"
        >
          <header class="section-bar">
            <span class="section-index">06 / LETTERS</span>
            <h2 class="serif">角色日</h2>
          </header>
          <p class="section-lede">
            每年角色日会留下一封信和一件活动奖励。信件正文与当年奖励图标来自 BWIKI 对应年份条目；
            年份按活动顺序排列，括号内是信件落款年份。
          </p>

          <template v-if="roleDayYears.length">
            <div class="role-day-tabs" role="tablist" aria-label="角色日年份">
              <button
                v-for="entry in roleDayYears"
                :key="entry.index"
                type="button"
                role="tab"
                :aria-selected="activeYear === entry.index"
                :class="{ 'is-active': activeYear === entry.index }"
                @click="activeYear = entry.index"
              >
                <span class="role-day-tabs__index">第 {{ entry.index }} 年</span>
                <span class="role-day-tabs__meta mono">{{ entry.year || '奖励' }}</span>
              </button>
            </div>

            <div v-if="currentRoleDay" class="role-day-panel">
              <div class="role-day-letters">
                <article
                  v-for="(letter, letterIndex) in currentRoleDay.letter?.items ?? []"
                  :key="letterIndex"
                  class="letter-card"
                >
                  <div class="letter-card__head">
                    <span class="mono">
                      {{ currentRoleDay.year }} · 第 {{ currentRoleDay.index }} 年
                    </span>
                    <h3 class="serif">{{ letter.title }}</h3>
                  </div>
                  <p class="letter-card__body">{{ letter.body }}</p>
                </article>
                <p v-if="!currentRoleDay.letter" class="muted">
                  该年份的信件正文尚未收录。
                </p>
              </div>

              <aside class="reward-card">
                <span class="eyebrow">YEAR REWARD</span>
                <div class="reward-card__figure">
                  <img
                    v-if="currentRoleDay.reward?.icon"
                    :src="currentRoleDay.reward.icon"
                    :alt="`${currentRoleDay.reward.type} ${currentRoleDay.reward.name}`"
                    loading="lazy"
                  />
                  <span v-else class="reward-card__empty">图标待补</span>
                </div>
                <template v-if="currentRoleDay.reward">
                  <span class="tag">{{ currentRoleDay.reward.type }}</span>
                  <strong class="reward-card__name">{{ currentRoleDay.reward.name }}</strong>
                  <p v-if="currentRoleDay.reward.obtain" class="reward-card__obtain">
                    {{ currentRoleDay.reward.obtain }}
                  </p>
                </template>
                <p v-else class="muted reward-card__obtain">该年份奖励尚未收录。</p>
              </aside>
            </div>
          </template>

          <div v-else class="role-day-grid">
            <article v-for="day in character.role_days" :key="day.title" class="role-day-card">
              <span class="mono">LETTER</span>
              <h3 class="serif">{{ day.title }}</h3>
              <p>{{ day.content }}</p>
            </article>
          </div>
        </section>
      </main>

      <aside class="character-aside">
        <div class="toc-dock">
          <section class="aside-panel toc-panel">
            <TableOfContents :items="tocItems" title="本页目录" :active="activeSection" />
            <p class="toc-note mono">SOURCE / BWIKI · SNAPSHOT 2026.11.29</p>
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
  background: var(--paper);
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

.section-bar {
  position: sticky;
  top: 126px;
  z-index: 14;
  display: flex;
  align-items: baseline;
  gap: 14px;
  margin-inline: -2px;
  padding: 12px 2px 10px;
  background: var(--paper);
  border-bottom: 1px solid var(--line);
}

.section-bar .section-index {
  margin-bottom: 0;
  flex-shrink: 0;
}

.section-bar h2 {
  font-size: clamp(26px, 2.8vw, 34px);
  line-height: 1.2;
}

.section-lede {
  max-width: 620px;
  margin: 14px 0 28px;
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

.role-day-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--line);
}

.role-day-tabs button {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 7px 14px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--muted);
  font-size: 16px;
  line-height: 1.5;
  text-align: left;
  transition: border-color 150ms ease, background 150ms ease, color 150ms ease;
}

.role-day-tabs button:hover {
  border-color: var(--line-strong);
  color: var(--ink);
}

.role-day-tabs button.is-active {
  border-color: var(--pine);
  background: var(--pine-soft);
  color: var(--pine);
}

.role-day-tabs__meta {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.04em;
}

.role-day-tabs button.is-active .role-day-tabs__meta {
  color: var(--pine);
}

.role-day-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 248px;
  gap: 32px;
  align-items: start;
  margin-top: 26px;
}

.role-day-letters {
  min-width: 0;
  border-top: 1px solid var(--line);
}

.letter-card {
  padding: 24px 0 26px;
  border-bottom: 1px solid var(--line);
}

.letter-card__head .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.letter-card__head h3 {
  margin-top: 7px;
  font-size: 24px;
  line-height: 1.4;
}

.letter-card__body {
  max-width: 60ch;
  margin-top: 14px;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 2;
  white-space: pre-line;
}

.reward-card {
  position: sticky;
  top: 140px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.reward-card .eyebrow {
  color: var(--faint);
}

.reward-card__figure {
  display: grid;
  place-items: center;
  aspect-ratio: 1;
  margin: 4px 0 6px;
  background: linear-gradient(180deg, #f0ece1 0%, #e7e0d2 100%);
  border: 1px solid var(--line);
}

.reward-card__figure img {
  width: min(120px, 70%);
  height: auto;
  object-fit: contain;
}

.reward-card__empty {
  color: var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.reward-card__name {
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 600;
  line-height: 1.5;
}

.reward-card__obtain {
  color: var(--muted);
  font-size: 16px;
  line-height: 1.75;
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

.gallery-more {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 14px;
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line-strong);
  color: var(--pine);
  font-size: 16px;
}

.gallery-more:hover {
  color: var(--clay);
  border-color: var(--clay);
}

.gallery-columns {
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

.quality-badge.is-mythic {
  color: #6b4a7a;
  border-color: #6b4a7a;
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

.gallery-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.skin-card {
  display: grid;
  grid-template-columns: 74px minmax(0, 1fr);
  gap: 10px;
  padding: 8px;
  border: 1px solid var(--line);
  background: var(--surface);
  transition: border-color 160ms ease, transform 180ms var(--ease);
}

.skin-card.is-linked:hover {
  border-color: var(--line-strong);
  transform: translateY(-2px);
}

.skin-card__figure {
  position: relative;
  display: block;
  aspect-ratio: 3 / 4;
  background: linear-gradient(180deg, #f0ece1 0%, #e7e0d2 100%);
  overflow: hidden;
}

.skin-card__figure img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  object-position: center bottom;
}

.skin-card__empty {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.skin-card__flag {
  position: absolute;
  top: 4px;
  left: 4px;
  padding: 0 4px;
  background: rgba(246, 243, 236, 0.92);
  border: 1px solid var(--gold);
  color: #8a6428;
  font-size: 16px;
  line-height: 1.6;
}

.skin-card__body {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  padding: 2px 0;
}

.skin-card__name {
  color: var(--ink);
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
  line-height: 1.5;
}

.skin-card__season {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.04em;
}

.skin-card__desc {
  display: -webkit-box;
  overflow: hidden;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.6;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.skin-card__note {
  display: -webkit-box;
  overflow: hidden;
  margin-top: 2px;
  padding-top: 4px;
  border-top: 1px solid var(--line);
  color: var(--faint);
  font-size: 16px;
  line-height: 1.55;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.skin-card.is-mythic {
  border-left: 2px solid #6b4a7a;
}

.skin-card.is-legend {
  border-left: 2px solid var(--gold);
}

.skin-card.is-epic {
  border-left: 2px solid var(--clay);
}

.skin-card.is-unique {
  border-left: 2px solid var(--pine);
}

.skin-card.is-common {
  border-left: 2px solid var(--line-strong);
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
  padding: 18px 20px 12px;
}

.toc-dock {
  position: sticky;
  top: 142px;
  z-index: 15;
}

.toc-note {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--line);
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.06em;
  line-height: 1.6;
}

.aside-panel {
  padding: 20px 20px 22px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.fact-block {
  max-width: var(--reading);
  margin-top: 34px;
}

.fact-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0;
  margin: 0;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}

.fact-grid > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 11px 14px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.fact-grid dt {
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.fact-grid dd {
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.6;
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

  .gallery-columns {
    gap: 28px;
  }

  .fact-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .role-day-panel {
    grid-template-columns: 1fr;
    gap: 24px;
  }

  .reward-card {
    position: static;
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px 18px;
  }

  .reward-card__figure {
    width: 96px;
    aspect-ratio: 1;
    margin: 0;
    flex-shrink: 0;
  }

  .reward-card__figure img {
    width: 72px;
  }
}

@media (max-width: 640px) {
  .section-nav {
    top: 62px;
  }

  .section-bar {
    top: 116px;
    gap: 10px;
  }

  .section-bar h2 {
    font-size: 24px;
  }

  .section-bar .section-index {
    font-size: 16px;
    letter-spacing: 0.1em;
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
  .gallery-columns,
  .gallery-cards,
  .fact-grid {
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
