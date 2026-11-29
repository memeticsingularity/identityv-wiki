<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ArrowRight, CalendarDays } from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterSummary, Faction } from '../types'
import ViewportPager from '../components/ViewportPager.vue'
import {
  factionClass,
  factionLabel,
  monthNames,
  monthNamesEn,
  pad,
  parseRoleDay,
  roleDayLabel,
} from '../lib/format'

interface DatedEntry {
  character: CharacterSummary
  month: number
  day: number
  lunar: boolean
}

interface MonthGroup {
  month: number
  label: string
  en: string
  entries: DatedEntry[]
}

const characters = ref<CharacterSummary[]>([])
const loading = ref(true)
const error = ref('')

const currentMonth = new Date().getMonth() + 1

/** 个人角色不参与角色日 / 纪念日，单独在 NPC 图鉴里 */
const dated = computed<DatedEntry[]>(() =>
  characters.value
    .filter((character) => character.faction !== 'personal')
    .flatMap((character) => {
      const parsed = parseRoleDay(character.birthday)
      return parsed
        ? [{ character, month: parsed.month, day: parsed.day, lunar: parsed.lunar }]
        : []
    }),
)

const months = computed<MonthGroup[]>(() =>
  Array.from({ length: 12 }, (_, index) => {
    const month = index + 1
    const entries = dated.value
      .filter((entry) => entry.month === month)
      .sort((a, b) => a.day - b.day || a.character.sort_order - b.character.sort_order)
    return {
      month,
      label: monthNames[index] ?? '',
      en: monthNamesEn[index] ?? '',
      entries,
    }
  }),
)

const undated = computed(() =>
  characters.value
    .filter((character) => character.faction !== 'personal' && !parseRoleDay(character.birthday))
    .sort((a, b) => a.sort_order - b.sort_order),
)

const coveredMonths = computed(() => months.value.filter((month) => month.entries.length).length)

const factionOf = (value: Faction) => factionLabel[value]

const gridRef = ref<HTMLElement | null>(null)
/** 测高时临时铺开 12 个月，量完再只渲染当前页 */
const renderAll = ref(true)
const pageGroups = ref<number[][]>([])
const page = ref(1)

const pageCount = computed(() => Math.max(1, pageGroups.value.length))
const visibleMonths = computed(() => {
  if (renderAll.value || !pageGroups.value.length) return months.value
  const numbers = pageGroups.value[page.value - 1] ?? []
  return months.value.filter((month) => numbers.includes(month.month))
})
const pageMonthStart = computed(() =>
  pageGroups.value.slice(0, page.value - 1).reduce((sum, group) => sum + group.length, 0),
)
const pageMonthCount = computed(
  () => pageGroups.value[page.value - 1]?.length ?? months.value.length,
)

const pagerVisible = ref(false)
let resizeTimer: number | undefined
let measureToken = 0

function headerHeight() {
  return document.querySelector<HTMLElement>('.site-header')?.offsetHeight ?? 72
}

function pagerReserve() {
  const raw = Number.parseFloat(
    getComputedStyle(document.documentElement).getPropertyValue('--pager-h'),
  )
  return (Number.isFinite(raw) && raw > 0 ? raw : 65) + 16
}

/** 按实际渲染的每一行高度分页：整行必须落在吸顶栏与分页条之间 */
async function measurePages() {
  if (loading.value) return
  const token = ++measureToken
  renderAll.value = true
  await nextTick()
  if (token !== measureToken) return

  const grid = gridRef.value
  if (!grid) {
    renderAll.value = false
    return
  }

  const cards = [...grid.children] as HTMLElement[]
  const style = getComputedStyle(grid)
  const columns = Math.max(1, style.gridTemplateColumns.split(' ').filter(Boolean).length)
  const gap = Number.parseFloat(style.rowGap) || 16

  const rowHeights: number[] = []
  for (let index = 0; index < cards.length; index += columns) {
    const row = cards.slice(index, index + columns)
    rowHeights.push(Math.max(...row.map((card) => card.getBoundingClientRect().height)))
  }

  const available = Math.max(240, window.innerHeight - headerHeight() - pagerReserve())
  const groups: number[][] = []
  let current: number[] = []
  let used = 0

  rowHeights.forEach((height, rowIndex) => {
    const add = height + (current.length ? gap : 0)
    if (current.length && used + add > available) {
      groups.push(current)
      current = []
      used = 0
    }
    used += height + (current.length ? gap : 0)
    for (let column = 0; column < columns; column += 1) {
      const month = rowIndex * columns + column + 1
      if (month <= 12) current.push(month)
    }
  })
  if (current.length) groups.push(current)

  pageGroups.value = groups
  page.value = Math.min(page.value, Math.max(1, groups.length))
  renderAll.value = false
  await nextTick()
}

function onResize() {
  window.clearTimeout(resizeTimer)
  resizeTimer = window.setTimeout(() => void measurePages(), 180)
}

function prefersReduced() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function scrollToGrid() {
  const grid = gridRef.value
  if (!grid) return
  const top = grid.getBoundingClientRect().top + window.scrollY - headerHeight() - 12
  window.scrollTo({ top: Math.max(0, top), behavior: prefersReduced() ? 'auto' : 'smooth' })
}

function changePage(next: number) {
  page.value = next
  scrollToGrid()
}

async function goToMonth(month: number) {
  const index = pageGroups.value.findIndex((group) => group.includes(month))
  if (index < 0) return
  page.value = index + 1
  await nextTick()
  document
    .getElementById(`month-${pad(month)}`)
    ?.scrollIntoView({ behavior: prefersReduced() ? 'auto' : 'smooth', block: 'start' })
}

watch(months, () => {
  if (!loading.value) void measurePages()
})

/** 翻页条只在月份卡片占据主视口时出现，避免首屏压住导语与月份索引 */
let scrollFrame = 0
function updatePagerVisibility() {
  const grid = gridRef.value
  if (!grid) {
    pagerVisible.value = false
    return
  }
  const rect = grid.getBoundingClientRect()
  pagerVisible.value = rect.top < window.innerHeight * 0.35 && rect.bottom > headerHeight() + 40
}

function schedulePagerVisibility() {
  if (scrollFrame) return
  scrollFrame = requestAnimationFrame(() => {
    scrollFrame = 0
    updatePagerVisibility()
  })
}

onMounted(async () => {
  window.addEventListener('resize', onResize)
  window.addEventListener('orientationchange', onResize)
  window.addEventListener('scroll', schedulePagerVisibility, { passive: true })
  try {
    characters.value = await api.characters()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
  await measurePages()
  updatePagerVisibility()
  void document.fonts?.ready.then(() => measurePages())
})

onBeforeUnmount(() => {
  window.clearTimeout(resizeTimer)
  cancelAnimationFrame(scrollFrame)
  window.removeEventListener('resize', onResize)
  window.removeEventListener('orientationchange', onResize)
  window.removeEventListener('scroll', schedulePagerVisibility)
})
</script>

<template>
  <div class="role-days-page">
    <header class="role-days-head container">
      <div>
        <p class="kicker">ROLE DAYS &amp; MEMORIAL DAYS · 全年</p>
        <h1 class="serif">角色日与纪念日</h1>
        <p class="role-days-lede">
          生日活动每年一次，当天会开放专属信件与纪念内容：<strong>求生者称「角色日」，监管者称「纪念日」</strong>。
          这里把两类日期按月份合并排开，方便提前查「这个月是谁」。
        </p>
        <p class="role-days-note">
          日期以档案记录为准。宿伞之魂为<span class="accent">农历七月十五</span>，
          公历日期每年浮动，因此归入七月并在条目上标注「农历」。个人角色不在本页。
        </p>
        <p class="role-days-links">
          <RouterLink to="/characters">人物索引 <span aria-hidden="true">→</span></RouterLink>
          <RouterLink to="/npcs">NPC 图鉴 <span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
      <div class="role-days-count">
        <strong class="serif">{{ dated.length }}</strong>
        <span>条记录 · 覆盖 {{ coveredMonths }} 个月</span>
      </div>
    </header>

    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在排布全年日期
    </div>

    <div v-else-if="error" class="container state">
      <strong>日历暂时无法展开</strong>
      <p>{{ error }}</p>
    </div>

    <template v-else>
      <nav class="month-nav container" aria-label="月份索引">
        <button
          v-for="month in months"
          :key="month.month"
          type="button"
          :disabled="!month.entries.length"
          :class="{ 'is-current': month.month === currentMonth, 'is-empty': !month.entries.length }"
          @click="goToMonth(month.month)"
        >
          <span class="mono">{{ pad(month.month) }}</span>
          <span class="month-nav__label">{{ month.label }}</span>
          <span class="month-nav__count">{{ month.entries.length }}</span>
        </button>
      </nav>

      <details v-if="undated.length" class="undated container">
        <summary>日期待考 · {{ undated.length }} 位</summary>
        <p class="undated__note">
          BWIKI 页面标注「暂无」或未收录日期，不做推测，等下一次数据快照补齐。
        </p>
        <ul class="undated-list">
          <li v-for="character in undated" :key="character.slug">
            <RouterLink :to="`/characters/${character.slug}`">
              {{ character.name }}
              <span class="mono">{{ factionOf(character.faction) }}</span>
            </RouterLink>
          </li>
        </ul>
      </details>

      <div ref="gridRef" class="container month-grid">
        <section
          v-for="month in visibleMonths"
          :id="`month-${pad(month.month)}`"
          :key="month.month"
          class="month-card"
          :class="{ 'is-current': month.month === currentMonth, 'is-empty': !month.entries.length }"
        >
          <header class="month-card__head">
            <div class="month-card__title">
              <span class="mono">{{ pad(month.month) }}</span>
              <h2 class="serif">{{ month.label }}</h2>
            </div>
            <span class="month-card__en mono">{{ month.en }}</span>
          </header>

          <ul v-if="month.entries.length" class="role-day-list">
            <li v-for="entry in month.entries" :key="entry.character.slug">
              <RouterLink
                :to="`/characters/${entry.character.slug}`"
                class="role-day"
                :title="`${factionOf(entry.character.faction)} · ${roleDayLabel(entry.character.faction)} ${entry.character.birthday ?? ''}`"
              >
                <span class="role-day__day mono">{{ pad(entry.day) }}</span>
                <span class="role-day__avatar">
                  <img
                    v-if="entry.character.avatar || entry.character.portrait"
                    :src="entry.character.avatar ?? entry.character.portrait ?? ''"
                    :alt="entry.character.name"
                    loading="lazy"
                  />
                  <span v-else>{{ entry.character.name.slice(0, 1) }}</span>
                </span>
                <span class="role-day__name">{{ entry.character.name }}</span>
                <span v-if="entry.lunar" class="role-day__lunar">农历</span>
                <span class="role-day__faction" :class="factionClass[entry.character.faction]">
                  {{ factionOf(entry.character.faction) }}
                </span>
              </RouterLink>
            </li>
          </ul>

          <p v-else class="month-card__empty">本月无记录</p>
        </section>
      </div>

      <ViewportPager
        v-if="pageCount > 1 && pagerVisible"
        :page="page"
        :page-count="pageCount"
        :page-size="pageMonthCount"
        :start="pageMonthStart"
        :visible="pageMonthCount"
        :total="months.length"
        unit="个月"
        @update:page="changePage"
      />

      <div class="container role-days-cta">
        <CalendarDays :size="18" :stroke-width="1.3" />
        <p class="serif">想看某位角色的完整档案？</p>
        <RouterLink to="/characters" class="btn btn-text">
          打开人物索引 <ArrowRight :size="14" />
        </RouterLink>
      </div>
    </template>
  </div>
</template>

<style scoped>
.role-days-page {
  padding-bottom: 60px;
}

.role-days-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 48px;
  padding: 64px 0 40px;
  border-bottom: 1px solid var(--line);
}

.role-days-head h1 {
  margin-top: 16px;
  font-size: clamp(48px, 6vw, 80px);
  line-height: 1.1;
  letter-spacing: -0.05em;
}

.role-days-lede {
  max-width: 640px;
  margin-top: 18px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.95;
}

.role-days-note {
  max-width: 640px;
  margin-top: 10px;
  color: var(--faint);
  font-size: 16px;
  line-height: 1.9;
}

.role-days-note .accent {
  color: var(--gold);
}

.role-days-links {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 24px;
  margin-top: 18px;
}

.role-days-links a {
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line-strong);
  color: var(--pine);
  font-size: 16px;
}

.role-days-links a:hover {
  border-color: var(--clay);
  color: var(--clay);
}

.role-days-count {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-bottom: 6px;
  flex-shrink: 0;
  text-align: right;
}

.role-days-count strong {
  color: var(--pine);
  font-size: 50px;
  font-weight: 500;
  line-height: 1;
}

.role-days-count span {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.month-nav {
  display: grid;
  grid-template-columns: repeat(12, minmax(0, 1fr));
  gap: 6px;
  margin-top: 26px;
}

.month-nav button {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: 10px 10px 8px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink-soft);
  font-family: inherit;
  text-align: left;
  transition: border-color 160ms ease, color 160ms ease;
}

.month-nav button:hover:not(:disabled) {
  border-color: var(--pine);
  color: var(--pine);
}

.month-nav button.is-current {
  border-color: var(--pine);
  background: var(--pine-soft);
  color: var(--pine);
}

.month-nav button.is-empty {
  background: transparent;
  color: var(--faint);
  cursor: default;
}

.month-nav .mono {
  font-size: 16px;
  letter-spacing: 0.08em;
}

.month-nav__label {
  font-size: 16px;
  white-space: nowrap;
}

.month-nav__count {
  color: var(--gold);
  font-family: var(--font-mono);
  font-size: 16px;
}

.undated {
  margin-top: 20px;
  padding: 0 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.undated summary {
  padding: 14px 0;
  cursor: pointer;
  color: var(--ink-soft);
  font-family: var(--font-display);
  font-size: 18px;
}

.undated__note {
  max-width: 720px;
  margin-bottom: 14px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.85;
}

.undated-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0 0 18px;
  list-style: none;
}

.undated-list a {
  display: inline-flex;
  align-items: baseline;
  gap: 8px;
  padding: 5px 12px;
  border: 1px solid var(--line);
  background: var(--paper);
  color: var(--ink-soft);
  font-size: 16px;
}

.undated-list a:hover {
  border-color: var(--pine);
  color: var(--pine);
}

.undated-list .mono {
  color: var(--faint);
  font-size: 16px;
}

.month-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 24px;
}

.month-card {
  scroll-margin-top: 96px;
  padding: 16px 18px 18px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.month-card.is-current {
  border-color: var(--pine);
  box-shadow: inset 0 0 0 1px var(--pine);
}

.month-card.is-empty {
  background: transparent;
}

.month-card__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line-strong);
}

.month-card__title {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.month-card__title .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.month-card__title h2 {
  font-size: 24px;
  line-height: 1.2;
}

.month-card__en {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.12em;
}

.role-day-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.role-day-list li + li {
  border-top: 1px solid var(--line);
}

.role-day {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 0;
  transition: color 160ms ease;
}

.role-day:hover {
  color: var(--pine);
}

.role-day__day {
  width: 26px;
  color: var(--ink);
  font-size: 16px;
  letter-spacing: 0.04em;
}

.role-day__avatar {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--paper-deep);
  overflow: hidden;
  color: var(--faint);
  font-size: 16px;
}

.role-day__avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 12%;
}

.role-day__name {
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.role-day__lunar {
  padding: 0 6px;
  border: 1px solid var(--gold);
  border-radius: 999px;
  color: #6e552b;
  font-family: var(--font-mono);
  font-size: 16px;
  line-height: 1.6;
  white-space: nowrap;
}

.role-day__faction {
  margin-left: auto;
  color: var(--faint);
  font-size: 16px;
  white-space: nowrap;
}

.role-day__faction.is-hunter {
  color: var(--clay);
}

.month-card__empty {
  padding: 16px 0 4px;
  color: var(--faint);
  font-size: 16px;
}

.role-days-cta {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 40px;
  padding-top: 24px;
  border-top: 1px solid var(--line);
  color: var(--muted);
}

.role-days-cta .serif {
  font-size: 18px;
  color: var(--ink-soft);
}

.role-days-cta .btn {
  margin-left: auto;
}

@media (max-width: 1100px) {
  .month-nav {
    grid-template-columns: repeat(6, minmax(0, 1fr));
  }

  .month-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 820px) {
  .role-days-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 24px;
    padding-top: 44px;
  }

  .role-days-count {
    text-align: left;
    padding-bottom: 0;
  }

  .month-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .month-nav {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .role-days-cta {
    flex-wrap: wrap;
  }

  .role-days-cta .btn {
    margin-left: 0;
  }
}
</style>
