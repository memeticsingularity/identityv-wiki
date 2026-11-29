<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowRight, CalendarDays } from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterSummary, Faction } from '../types'
import { factionClass, factionLabel, monthNames, monthNamesEn, pad, parseRoleDay, roleDayLabel } from '../lib/format'

interface DatedEntry {
  character: CharacterSummary
  month: number
  day: number
  lunar: boolean
}

const characters = ref<CharacterSummary[]>([])
const loading = ref(true)
const error = ref('')

const currentMonth = new Date().getMonth() + 1

const dated = computed<DatedEntry[]>(() =>
  characters.value.flatMap((character) => {
    const parsed = parseRoleDay(character.birthday)
    return parsed
      ? [{ character, month: parsed.month, day: parsed.day, lunar: parsed.lunar }]
      : []
  }),
)

const months = computed(() =>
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
    .filter((character) => !parseRoleDay(character.birthday))
    .sort((a, b) => a.sort_order - b.sort_order),
)

const factionOf = (value: Faction) => factionLabel[value]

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
          这里把两类日期按月份合并排开，方便提前查「这个月是谁」。
        </p>
        <p class="role-days-note">
          日期以档案记录为准。宿伞之魂为<span class="accent">农历七月十五</span>，
          公历日期每年浮动，因此归入七月并在条目上标注「农历」。
        </p>
        <p class="role-days-links">
          <RouterLink to="/characters">人物索引 <span aria-hidden="true">→</span></RouterLink>
          <RouterLink to="/npcs">NPC 图鉴 <span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
      <div class="role-days-count">
        <strong class="serif">{{ dated.length }}</strong>
        <span>位有记录 · 覆盖 {{ months.filter((month) => month.entries.length).length }} 个月</span>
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
        <a
          v-for="month in months"
          :key="month.month"
          :href="`#month-${pad(month.month)}`"
          :class="{ 'is-current': month.month === currentMonth, 'is-empty': !month.entries.length }"
        >
          <span class="mono">{{ pad(month.month) }}</span>
          <span class="month-nav__label">{{ month.label }}</span>
          <span class="month-nav__count">{{ month.entries.length }}</span>
        </a>
      </nav>

      <div class="container month-grid">
        <section
          v-for="month in months"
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
                :title="`${roleDayLabel(entry.character.faction)} ${entry.character.birthday ?? ''}`"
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

      <section class="container undated">
        <div class="section-head">
          <div>
            <span class="section-index">DATE UNKNOWN · 待考</span>
            <h2 class="serif">日期待考</h2>
          </div>
          <p>{{ undated.length }} 位角色的生日未收录。不做推测，等下一次数据快照补齐。</p>
        </div>
        <ul class="undated-list">
          <li v-for="character in undated" :key="character.slug">
            <RouterLink :to="`/characters/${character.slug}`">
              {{ character.name }}
              <span class="mono">{{ factionOf(character.faction) }}</span>
            </RouterLink>
          </li>
        </ul>
      </section>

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

.month-nav a {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 10px 8px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink-soft);
  transition: border-color 160ms ease, color 160ms ease;
}

.month-nav a:hover {
  border-color: var(--pine);
  color: var(--pine);
}

.month-nav a.is-current {
  border-color: var(--pine);
  background: var(--pine-soft);
  color: var(--pine);
}

.month-nav a.is-empty {
  background: transparent;
  color: var(--faint);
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

.month-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 24px;
}

.month-card {
  scroll-margin-top: 96px;
  padding: 18px 20px 20px;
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
  padding: 9px 0;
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

.undated {
  margin-top: 48px;
  padding-top: 32px;
  border-top: 1px solid var(--line-strong);
}

.undated .section-head {
  align-items: flex-end;
}

.undated-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.undated-list a {
  display: inline-flex;
  align-items: baseline;
  gap: 8px;
  padding: 5px 12px;
  border: 1px solid var(--line);
  background: var(--surface);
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
