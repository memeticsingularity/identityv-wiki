<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ArrowRight, CalendarDays } from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterSummary, Faction } from '../types'
import ViewportPager from '../components/ViewportPager.vue'
import { useViewportPagination } from '../composables/useViewportPagination'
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
  start: boolean
}

const characters = ref<CharacterSummary[]>([])
const loading = ref(true)
const error = ref('')

const currentMonth = new Date().getMonth() + 1

/** 个人角色不参与角色日 / 纪念日，单独在 NPC 图鉴里 */
const dated = computed<DatedEntry[]>(() => {
  const rows = characters.value
    .filter((character) => character.faction !== 'personal')
    .flatMap((character) => {
      const parsed = parseRoleDay(character.birthday)
      return parsed
        ? [{ character, month: parsed.month, day: parsed.day, lunar: parsed.lunar }]
        : []
    })
    .sort(
      (a, b) =>
        a.month - b.month || a.day - b.day || a.character.sort_order - b.character.sort_order,
    )
  return rows.map((row, index) => ({
    ...row,
    start: index === 0 || rows[index - 1].month !== row.month,
  }))
})

const undated = computed(() =>
  characters.value
    .filter((character) => character.faction !== 'personal' && !parseRoleDay(character.birthday))
    .sort((a, b) => a.sort_order - b.sort_order),
)

const monthStats = computed(() =>
  Array.from({ length: 12 }, (_, index) => ({
    month: index + 1,
    label: monthNames[index] ?? '',
    en: monthNamesEn[index] ?? '',
    count: dated.value.filter((entry) => entry.month === index + 1).length,
  })),
)

const coveredMonths = computed(() => monthStats.value.filter((month) => month.count).length)

const rowsRef = ref<HTMLElement | null>(null)
const total = computed(() => dated.value.length)
const { page, pageCount, pageStart, pageSize } = useViewportPagination(total, {
  grid: rowsRef,
  estimateItemHeight: 58,
  minRows: 3,
  maxRows: 20,
})

const pageEntries = computed(() =>
  dated.value.slice(pageStart.value, pageStart.value + pageSize.value),
)

const factionOf = (value: Faction) => factionLabel[value]

/** 分页条只在清单进入视口时固定出现，避免在页首挡住月份索引 */
const pagerVisible = ref(false)
let ledgerObserver: IntersectionObserver | null = null

watch(rowsRef, (ledger) => {
  ledgerObserver?.disconnect()
  ledgerObserver = null
  if (!ledger) {
    pagerVisible.value = false
    return
  }
  if (!('IntersectionObserver' in window)) {
    pagerVisible.value = true
    return
  }
  ledgerObserver = new IntersectionObserver(
    ([entry]) => {
      pagerVisible.value = entry.isIntersecting
    },
    { rootMargin: '-72px 0px 0px 0px' },
  )
  ledgerObserver.observe(ledger)
})

onBeforeUnmount(() => {
  ledgerObserver?.disconnect()
  ledgerObserver = null
})

function prefersReduced() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function scrollToLedger() {
  const ledger = rowsRef.value
  if (!ledger) return
  const headerHeight = document.querySelector<HTMLElement>('.site-header')?.offsetHeight ?? 72
  const top = ledger.getBoundingClientRect().top + window.scrollY - headerHeight - 12
  window.scrollTo({ top: Math.max(0, top), behavior: prefersReduced() ? 'auto' : 'smooth' })
}

function changePage(next: number) {
  page.value = next
  scrollToLedger()
}

async function goToMonth(month: number) {
  const index = dated.value.findIndex((entry) => entry.month === month)
  if (index < 0) return
  page.value = Math.min(pageCount.value, Math.floor(index / pageSize.value) + 1)
  await nextTick()
  const row = document.getElementById(`month-row-${pad(month)}`)
  row?.scrollIntoView({ behavior: prefersReduced() ? 'auto' : 'smooth', block: 'start' })
}

onMounted(async () => {
  try {
    characters.value = await api.characters()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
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
          这里按日期把两类记录排成一份全年清单，个人角色不在其列。
        </p>
        <p class="role-days-note">
          日期以档案记录为准。宿伞之魂为<span class="accent">农历七月十五</span>，
          公历日期每年浮动，因此按七月归档并在条目上标注「农历」。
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
          v-for="month in monthStats"
          :key="month.month"
          type="button"
          :disabled="!month.count"
          :class="{ 'is-current': month.month === currentMonth, 'is-empty': !month.count }"
          @click="goToMonth(month.month)"
        >
          <span class="mono">{{ pad(month.month) }}</span>
          <span class="month-nav__label">{{ month.label }}</span>
          <span class="month-nav__count">{{ month.count }}</span>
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

      <section class="container ledger-section">
        <ol ref="rowsRef" class="day-ledger">
          <li
            v-for="entry in pageEntries"
            :key="entry.character.slug"
            class="day-row"
            :class="{
              'is-start': entry.start,
              'is-current': entry.month === currentMonth,
            }"
            :id="entry.start ? `month-row-${pad(entry.month)}` : undefined"
          >
            <RouterLink
              :to="`/characters/${entry.character.slug}`"
              class="day-row__link"
              :title="`${factionOf(entry.character.faction)} · ${roleDayLabel(entry.character.faction)} ${entry.character.birthday ?? ''}`"
            >
              <span class="day-row__month">
                <span v-if="entry.start" class="day-row__month-name serif">
                  {{ monthNames[entry.month - 1] }}
                </span>
                <span class="day-row__month-no mono" :class="{ 'is-muted': !entry.start }">
                  {{ pad(entry.month) }}
                </span>
              </span>
              <span class="day-row__day mono">{{ pad(entry.day) }}</span>
              <span class="day-row__avatar">
                <img
                  v-if="entry.character.avatar || entry.character.portrait"
                  :src="entry.character.avatar ?? entry.character.portrait ?? ''"
                  :alt="entry.character.name"
                  loading="lazy"
                />
                <span v-else>{{ entry.character.name.slice(0, 1) }}</span>
              </span>
              <span class="day-row__name">
                <span class="day-row__name-text">{{ entry.character.name }}</span>
                <span v-if="entry.lunar" class="day-row__lunar">农历</span>
                <span class="day-row__leader" aria-hidden="true" />
              </span>
              <span class="day-row__kind" :class="factionClass[entry.character.faction]">
                {{ roleDayLabel(entry.character.faction) }}
              </span>
            </RouterLink>
          </li>
        </ol>
      </section>

      <ViewportPager
        v-if="pageCount > 1 && pagerVisible"
        :page="page"
        :page-count="pageCount"
        :page-size="pageSize"
        :total="dated.length"
        unit="条"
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

.ledger-section {
  margin-top: 26px;
}

.day-ledger {
  display: grid;
  row-gap: 0;
  margin: 0;
  padding: 0;
  list-style: none;
  background: var(--surface);
  border: 1px solid var(--line);
}

.day-row {
  height: 58px;
  border-bottom: 1px solid var(--line);
  scroll-margin-top: 96px;
}

.day-row:last-child {
  border-bottom: 0;
}

.day-row.is-start {
  border-top: 1px solid var(--line-strong);
}

.day-row:first-child {
  border-top: 0;
}

.day-row.is-current {
  background: rgba(47, 74, 61, 0.035);
}

.day-row__link {
  display: grid;
  grid-template-columns: 96px 40px 32px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  height: 100%;
  padding: 0 16px;
  transition: background 160ms ease;
}

.day-row__link:hover {
  background: var(--surface-raised);
}

.day-row__month {
  display: flex;
  align-items: baseline;
  gap: 8px;
  color: var(--ink);
}

.day-row__month-name {
  font-size: 17px;
  font-weight: 600;
}

.day-row__month-no {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.day-row__month-no.is-muted {
  color: var(--faint);
}

.day-row__day {
  color: var(--ink-soft);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.day-row__avatar {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--paper-deep);
  overflow: hidden;
  color: var(--faint);
  font-size: 16px;
}

.day-row__avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 12%;
}

.day-row__name {
  display: flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 600;
}

.day-row__name-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.day-row__leader {
  flex: 1;
  min-width: 24px;
  margin: 0 10px;
  border-bottom: 1px dotted var(--line-strong);
  opacity: 0.6;
  transform: translateY(-5px);
}

.day-row__lunar {
  padding: 0 6px;
  border: 1px solid var(--gold);
  border-radius: 999px;
  color: #6e552b;
  font-family: var(--font-mono);
  font-size: 16px;
  font-weight: 400;
  line-height: 1.5;
  white-space: nowrap;
}

.day-row__kind {
  color: var(--faint);
  font-size: 16px;
  white-space: nowrap;
}

.day-row__kind.is-hunter {
  color: var(--clay);
}

.role-days-cta {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 34px;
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

  .day-row__link {
    grid-template-columns: 74px 34px 30px minmax(0, 1fr) auto;
    gap: 8px;
    padding: 0 12px;
  }

  .day-row__month {
    gap: 6px;
  }

  .day-row__month-name {
    font-size: 16px;
  }
}

@media (max-width: 560px) {
  .month-nav {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .day-row__link {
    grid-template-columns: 58px 30px 28px minmax(0, 1fr) auto;
    gap: 7px;
    padding: 0 10px;
  }

  .day-row__month-name {
    display: none;
  }

  .day-row__leader {
    display: none;
  }

  .role-days-cta {
    flex-wrap: wrap;
  }

  .role-days-cta .btn {
    margin-left: 0;
  }
}
</style>
