<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Search, SlidersHorizontal, X } from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterSummary, Faction } from '../types'
import CharacterCard from '../components/CharacterCard.vue'
import ViewportPager from '../components/ViewportPager.vue'
import { useViewportPagination } from '../composables/useViewportPagination'
import { factionLabel, pad, roleDaySortValue } from '../lib/format'

const route = useRoute()
const router = useRouter()

const characters = ref<CharacterSummary[]>([])
const loading = ref(true)
const error = ref('')

const query = ref(String(route.query.q ?? ''))
const faction = ref(String(route.query.faction ?? 'all'))
const role = ref(String(route.query.role ?? ''))
const difficulty = ref(String(route.query.difficulty ?? ''))
const sort = ref(String(route.query.sort ?? 'order'))
const filtersOpen = ref(false)

const factions: { value: string; label: string }[] = [
  { value: 'all', label: '全部' },
  { value: 'survivor', label: factionLabel.survivor },
  { value: 'hunter', label: factionLabel.hunter },
]

const roles = computed(() => {
  const counts = new Map<string, number>()
  for (const character of characters.value) {
    for (const item of character.roles) counts.set(item, (counts.get(item) ?? 0) + 1)
  }
  return [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([name]) => name)
})

const difficulties = ['1', '1.5', '2', '2.5', '3']

const filtered = computed(() => {
  const keyword = query.value.trim().toLowerCase()
  const rows = characters.value.filter((character) => {
    if (faction.value !== 'all' && character.faction !== (faction.value as Faction)) return false
    if (role.value && !character.roles.includes(role.value)) return false
    if (difficulty.value && character.difficulty !== Number(difficulty.value)) return false
    if (keyword) {
      const haystack = [character.name, character.full_name, character.roles.join(' ')]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      if (!haystack.includes(keyword)) return false
    }
    return true
  })
  return rows.sort((a, b) => {
    if (sort.value === 'name') return a.name.localeCompare(b.name, 'zh-Hans-CN')
    if (sort.value === 'difficulty')
      return (a.difficulty ?? 99) - (b.difficulty ?? 99) || a.sort_order - b.sort_order
    if (sort.value === 'role_day')
      return roleDaySortValue(a.birthday) - roleDaySortValue(b.birthday) || a.sort_order - b.sort_order
    if (sort.value === 'recent') return b.sort_order - a.sort_order
    return a.sort_order - b.sort_order
  })
})

const gridRef = ref<HTMLElement | null>(null)
const filterBarRef = ref<HTMLElement | null>(null)

const total = computed(() => filtered.value.length)
const { page, pageCount, pageStart, pageSize, measure, reset } = useViewportPagination(total, {
  grid: gridRef,
  boundary: filterBarRef,
  estimateItemHeight: 330,
})

const pageItems = computed(() =>
  filtered.value.slice(pageStart.value, pageStart.value + pageSize.value),
)

function changePage(next: number) {
  page.value = next
  const grid = gridRef.value
  if (!grid) return
  const headerHeight = document.querySelector<HTMLElement>('.site-header')?.offsetHeight ?? 72
  const filterHeight = filterBarRef.value?.offsetHeight ?? 68
  const top = grid.getBoundingClientRect().top + window.scrollY - headerHeight - filterHeight - 16
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  window.scrollTo({ top: Math.max(0, top), behavior: reduced ? 'auto' : 'smooth' })
}

const activeFilterCount = computed(() => {
  let count = 0
  if (faction.value !== 'all') count += 1
  if (role.value) count += 1
  if (difficulty.value) count += 1
  if (query.value.trim()) count += 1
  return count
})

function resetFilters() {
  query.value = ''
  faction.value = 'all'
  role.value = ''
  difficulty.value = ''
  sort.value = 'order'
}

function toggleRole(value: string) {
  role.value = role.value === value ? '' : value
}

watch([query, faction, role, difficulty, sort], () => {
  reset()
  const next: Record<string, string> = {}
  if (query.value.trim()) next.q = query.value.trim()
  if (faction.value !== 'all') next.faction = faction.value
  if (role.value) next.role = role.value
  if (difficulty.value) next.difficulty = difficulty.value
  if (sort.value !== 'order') next.sort = sort.value
  router.replace({ query: next })
  void measure()
})

onMounted(async () => {
  try {
    const rows = await api.characters()
    // 个人角色（奥尔菲斯 / 爱丽丝）单列到 NPC 图鉴
    characters.value = rows.filter((item) => item.faction !== 'personal')
    if (route.query.faction === 'personal') await router.replace({ path: '/npcs' })
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="characters-page">
    <header class="page-head container">
      <div class="page-head__copy">
        <p class="kicker">CHARACTER INDEX · 001—{{ pad(characters.length || 89, 3) }}</p>
        <h1 class="serif">人物索引</h1>
        <p>
          {{ characters.length || 89 }} 位求生者与监管者，按出场顺序排列。头像、身份、角色日与纪念日都只是入口，
          真正值得读的是他们在章节里做过的选择。
        </p>
        <p class="page-head__links">
          <RouterLink to="/npcs">个人角色已移至 NPC 图鉴 <span aria-hidden="true">→</span></RouterLink>
          <RouterLink to="/role-days">全年角色日 / 纪念日 <span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
      <div class="page-head__count">
        <strong class="serif">{{ filtered.length }}</strong>
        <span>/ {{ characters.length || 89 }} 份档案</span>
      </div>
    </header>

    <div ref="filterBarRef" class="filter-bar">
      <div class="container">
        <div class="filter-main">
          <div class="search-box">
            <Search :size="15" :stroke-width="1.6" />
            <input v-model="query" type="search" placeholder="按姓名、全名、定位搜索……" />
            <button v-if="query" type="button" aria-label="清空搜索" @click="query = ''">
              <X :size="13" />
            </button>
          </div>

          <div class="faction-tabs">
            <button
              v-for="item in factions"
              :key="item.value"
              type="button"
              :class="{ 'is-active': faction === item.value }"
              @click="faction = item.value"
            >
              {{ item.label }}
            </button>
          </div>

          <div class="filter-right">
            <select v-model="sort" aria-label="排序方式">
              <option value="order">按出场顺序</option>
              <option value="role_day">按角色日 / 纪念日</option>
              <option value="name">按名称</option>
              <option value="difficulty">按难度</option>
              <option value="recent">最新角色</option>
            </select>
            <button class="filter-toggle" type="button" @click="filtersOpen = !filtersOpen">
              <SlidersHorizontal :size="14" />
              筛选
              <span v-if="activeFilterCount" class="filter-count">{{ activeFilterCount }}</span>
            </button>
          </div>
        </div>

        <div v-show="filtersOpen" class="filter-drawer">
          <div class="filter-group">
            <span class="filter-label">角色定位</span>
            <div class="filter-chips">
              <button
                v-for="item in roles"
                :key="item"
                type="button"
                :class="{ 'is-active': role === item }"
                @click="toggleRole(item)"
              >
                {{ item }}
              </button>
            </div>
          </div>
          <div class="filter-group">
            <span class="filter-label">操作难度</span>
            <div class="filter-chips">
              <button
                v-for="item in difficulties"
                :key="item"
                type="button"
                :class="{ 'is-active': difficulty === item }"
                @click="difficulty = difficulty === item ? '' : item"
              >
                {{ item }}
              </button>
            </div>
          </div>
          <button v-if="activeFilterCount" class="clear-filters" type="button" @click="resetFilters">
            清除全部筛选
          </button>
        </div>
      </div>
    </div>

    <div class="container content">
      <div v-if="loading" class="character-grid">
        <div v-for="index in 8" :key="index" class="character-card character-card--skeleton">
          <div class="character-card__visual" />
          <div class="character-card__body">
            <div class="skeleton-line" />
            <div class="skeleton-line short" />
          </div>
        </div>
      </div>

      <div v-else-if="error" class="state">
        <strong>档案读取失败</strong>
        <p>{{ error }}</p>
      </div>

      <template v-else>
        <div class="result-meta">
          <p>
            <span class="mono">{{ String(filtered.length).padStart(2, '0') }}</span>
            份档案
            <span v-if="activeFilterCount" class="muted">· 已应用 {{ activeFilterCount }} 项筛选</span>
          </p>
          <p v-if="query" class="muted">关键词「{{ query }}」</p>
          <p v-else-if="pageCount > 1" class="muted">
            本页 {{ pageSize }} 份 · 第 {{ page }} / {{ pageCount }} 页
          </p>
        </div>

        <div v-if="filtered.length" ref="gridRef" class="character-grid">
          <CharacterCard
            v-for="(character, index) in pageItems"
            :key="character.slug"
            :character="character"
            :index="pageStart + index + 1"
          />
        </div>

        <div v-else class="state empty-state">
          <strong>没有符合条件的档案</strong>
          <p>换一个关键词，或清除筛选后再试。</p>
          <button class="btn btn-ghost" type="button" @click="resetFilters">重置筛选</button>
        </div>
      </template>
    </div>

    <ViewportPager
      v-if="!loading && !error && pageCount > 1"
      :page="page"
      :page-count="pageCount"
      :page-size="pageSize"
      :total="filtered.length"
      unit="份档案"
      @update:page="changePage"
    />
  </div>
</template>

<style scoped>
.characters-page {
  padding-bottom: 80px;
}

.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 48px;
  padding: 64px 0 44px;
}

.page-head h1 {
  margin-top: 16px;
  font-size: clamp(48px, 6vw, 80px);
  line-height: 1.1;
  letter-spacing: -0.05em;
}

.page-head__copy > p:last-child {
  max-width: 560px;
  margin-top: 18px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

.page-head__links {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 24px;
  margin-top: 16px !important;
  color: var(--ink-soft) !important;
  line-height: 1.6;
}

.page-head__links a {
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line-strong);
  color: var(--pine);
  font-size: 16px;
  transition: color 160ms ease, border-color 160ms ease;
}

.page-head__links a:hover {
  border-color: var(--clay);
  color: var(--clay);
}

.page-head__count {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding-bottom: 8px;
  flex-shrink: 0;
}.page-head__count strong {
  color: var(--pine);
  font-size: 50px;
  font-weight: 500;
  line-height: 1;
}

.page-head__count span {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.filter-bar {
  position: sticky;
  top: 72px;
  z-index: 20;
  background: rgba(246, 243, 236, 0.97);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.filter-main {
  display: flex;
  align-items: center;
  gap: 24px;
  min-height: 68px;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 240px;
  height: 36px;
  padding: 0 11px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--muted);
  flex-shrink: 0;
}

.search-box input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 16px;
}

.search-box button {
  display: grid;
  place-items: center;
  border: 0;
  background: transparent;
  color: var(--muted);
  padding: 2px;
}

.faction-tabs {
  display: flex;
  align-items: center;
  gap: 4px;
}

.faction-tabs button {
  padding: 6px 12px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--muted);
  font-size: 16px;
  transition: all 150ms ease;
}

.faction-tabs button:hover {
  color: var(--ink);
}

.faction-tabs button.is-active {
  border-color: var(--line-strong);
  background: var(--surface);
  color: var(--pine);
}

.filter-right {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.filter-right select {
  height: 36px;
  padding: 0 26px 0 10px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink-soft);
  font-size: 16px;
  appearance: none;
  background-image: linear-gradient(45deg, transparent 50%, var(--muted) 50%),
    linear-gradient(135deg, var(--muted) 50%, transparent 50%);
  background-position: calc(100% - 13px) 15px, calc(100% - 8px) 15px;
  background-size: 5px 5px, 5px 5px;
  background-repeat: no-repeat;
}

.filter-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 36px;
  padding: 0 12px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink-soft);
  font-size: 16px;
}

.filter-toggle:hover {
  border-color: var(--line-strong);
}

.filter-count {
  display: grid;
  place-items: center;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--pine);
  color: #fff;
  font-size: 16px;
}

.filter-drawer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 28px;
  padding: 16px 0 20px;
  border-top: 1px solid var(--line);
}

.filter-group {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.filter-label {
  padding-top: 5px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
  white-space: nowrap;
}

.filter-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.filter-chips button {
  padding: 3px 9px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--muted);
  font-size: 16px;
  transition: all 140ms ease;
}

.filter-chips button:hover {
  border-color: var(--line-strong);
  color: var(--ink);
}

.filter-chips button.is-active {
  border-color: var(--pine);
  background: var(--pine-soft);
  color: var(--pine);
}

.clear-filters {
  margin-left: auto;
  border: 0;
  background: transparent;
  color: var(--clay);
  font-size: 16px;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.content {
  padding-top: 30px;
}

.result-meta {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 16px;
  color: var(--muted);
  font-size: 16px;
}

.result-meta .mono {
  color: var(--pine);
}

.character-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 16px;
}

.skeleton-line {
  height: 12px;
  margin-bottom: 10px;
  background: var(--paper-deep);
}

.skeleton-line.short {
  width: 60%;
  height: 8px;
}

.empty-state {
  border: 1px solid var(--line);
  background: var(--surface);
}

.empty-state .btn {
  margin-top: 18px;
}

@media (max-width: 1050px) {
  .filter-main {
    flex-wrap: wrap;
    gap: 12px;
    padding: 12px 0;
  }

  .search-box {
    width: 100%;
  }

  .filter-right {
    margin-left: 0;
  }
}

@media (max-width: 1200px) {
  .character-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .page-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 24px;
    padding-top: 44px;
  }

  .page-head__count {
    padding-bottom: 0;
  }

  .character-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .filter-bar {
    top: 62px;
  }
}

@media (max-width: 680px) {
  .character-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .faction-tabs {
    width: 100%;
    overflow-x: auto;
  }

  .filter-right {
    width: 100%;
  }

  .filter-right select {
    flex: 1;
  }

  .filter-drawer {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .filter-group {
    flex-direction: column;
    gap: 6px;
  }

  .clear-filters {
    margin-left: 0;
  }
}
</style>
