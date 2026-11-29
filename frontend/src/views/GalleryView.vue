<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowUpRight, Search, SlidersHorizontal, X } from 'lucide-vue-next'
import { api } from '../api'
import type { Cosmetic, CosmeticKind } from '../types'

const route = useRoute()
const router = useRouter()

const items = ref<Cosmetic[]>([])
const loading = ref(true)
const error = ref('')

const kind = ref<'all' | CosmeticKind>(readKind(route.query.kind))
const quality = ref(String(route.query.quality ?? ''))
const character = ref(String(route.query.character ?? ''))
const limited = ref(String(route.query.limited ?? ''))
const series = ref(String(route.query.series ?? ''))
const query = ref(String(route.query.q ?? ''))
const sort = ref(String(route.query.sort ?? 'quality'))
const filtersOpen = ref(false)

const QUALITY_ORDER = ['虚妄杰作', '稀世', '奇珍', '独特', '罕见']
const qualityClass: Record<string, string> = {
  虚妄杰作: 'is-mythic',
  稀世: 'is-legend',
  奇珍: 'is-epic',
  独特: 'is-unique',
  罕见: 'is-common',
}

function readKind(value: unknown): 'all' | CosmeticKind {
  return value === 'skin' || value === 'accessory' ? value : 'all'
}

const skinCount = computed(() => items.value.filter((item) => item.kind === 'skin').length)
const accessoryCount = computed(() => items.value.filter((item) => item.kind === 'accessory').length)
const withImage = computed(() => items.value.filter((item) => item.image).length)

const kindTabs = computed(() => [
  { value: 'all' as const, label: '全部', count: items.value.length },
  { value: 'skin' as const, label: '时装', count: skinCount.value },
  { value: 'accessory' as const, label: '随身物品', count: accessoryCount.value },
])

const qualityOptions = computed(() => {
  const pool = kind.value === 'all' ? items.value : items.value.filter((item) => item.kind === kind.value)
  const counts = new Map<string, number>()
  for (const item of pool) counts.set(item.quality, (counts.get(item.quality) ?? 0) + 1)
  return QUALITY_ORDER.filter((name) => counts.has(name)).map((name) => ({
    name,
    count: counts.get(name) ?? 0,
  }))
})

const characterOptions = computed(() => {
  const pool = kind.value === 'all' ? items.value : items.value.filter((item) => item.kind === kind.value)
  const counts = new Map<string, { label: string; slug: string | null; count: number }>()
  for (const item of pool) {
    const key = item.character_slug || 'general'
    const entry = counts.get(key)
    const label = item.character_slug ? item.character || '' : '通用'
    if (entry) entry.count += 1
    else counts.set(key, { label, slug: item.character_slug ?? null, count: 1 })
  }
  return [...counts.entries()]
    .map(([key, entry]) => ({ key, ...entry }))
    .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label, 'zh-Hans-CN'))
})

const limitedOptions = computed(() => {
  const set = new Set<string>()
  for (const item of items.value) if (item.limited) set.add(item.limited)
  return [...set].sort()
})

const seriesOptions = computed(() => {
  const counts = new Map<string, number>()
  for (const item of items.value) if (item.series) counts.set(item.series, (counts.get(item.series) ?? 0) + 1)
  return [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([name, count]) => ({ name, count }))
})

const filtered = computed(() => {
  const keyword = query.value.trim().toLowerCase()
  const rows = items.value.filter((item) => {
    if (kind.value !== 'all' && item.kind !== kind.value) return false
    if (quality.value && item.quality !== quality.value) return false
    if (character.value) {
      const key = item.character_slug || 'general'
      if (key !== character.value) return false
    }
    if (limited.value && item.limited !== limited.value) return false
    if (series.value && item.series !== series.value) return false
    if (keyword) {
      const haystack = [
        item.name,
        item.character,
        item.description,
        item.note,
        item.series,
        item.english_name,
        item.collab,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      if (!haystack.includes(keyword)) return false
    }
    return true
  })
  return rows.sort((a, b) => {
    if (sort.value === 'name') return a.name.localeCompare(b.name, 'zh-Hans-CN')
    if (sort.value === 'recent') return (b.season ?? 0) - (a.season ?? 0)
    if (sort.value === 'character')
      return (
        (a.character || '').localeCompare(b.character || '', 'zh-Hans-CN') ||
        QUALITY_ORDER.indexOf(a.quality) - QUALITY_ORDER.indexOf(b.quality)
      )
    return (
      QUALITY_ORDER.indexOf(a.quality) - QUALITY_ORDER.indexOf(b.quality) ||
      (a.character || '').localeCompare(b.character || '', 'zh-Hans-CN') ||
      a.name.localeCompare(b.name, 'zh-Hans-CN')
    )
  })
})

const PAGE_STEP = 48
const visibleCount = ref(PAGE_STEP)
const visibleItems = computed(() => filtered.value.slice(0, visibleCount.value))
const hasMore = computed(() => visibleCount.value < filtered.value.length)

function loadMore() {
  visibleCount.value += PAGE_STEP
}

const activeFilterCount = computed(() => {
  let count = 0
  if (kind.value !== 'all') count += 1
  if (quality.value) count += 1
  if (character.value) count += 1
  if (limited.value) count += 1
  if (series.value) count += 1
  if (query.value.trim()) count += 1
  return count
})

const selected = ref<Cosmetic | null>(null)

function selectItem(item: Cosmetic) {
  selected.value = item
  document.body.classList.add('is-locked')
  void router.replace({ query: { ...route.query, item: item.slug } })
}

function closeItem() {
  selected.value = null
  document.body.classList.remove('is-locked')
  if (route.query.item) {
    const next = { ...route.query }
    delete next.item
    void router.replace({ query: next })
  }
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && selected.value) closeItem()
}

function resetFilters() {
  kind.value = 'all'
  quality.value = ''
  character.value = ''
  limited.value = ''
  series.value = ''
  query.value = ''
  sort.value = 'quality'
}

function wikiUrl(item: Cosmetic) {
  if (!item.page) return 'https://wiki.biligame.com/dwrg/'
  return `https://wiki.biligame.com/dwrg/${encodeURIComponent(item.page)}`
}

function lines(value?: string | null) {
  return (value || '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
}

watch([kind, quality, character, limited, series, query, sort], () => {
  visibleCount.value = PAGE_STEP
  const next: Record<string, string> = {}
  if (kind.value !== 'all') next.kind = kind.value
  if (quality.value) next.quality = quality.value
  if (character.value) next.character = character.value
  if (limited.value) next.limited = limited.value
  if (series.value) next.series = series.value
  if (query.value.trim()) next.q = query.value.trim()
  if (sort.value !== 'quality') next.sort = sort.value
  if (selected.value) next.item = selected.value.slug
  void router.replace({ query: next })
})

onMounted(async () => {
  window.addEventListener('keydown', onKeydown)
  try {
    items.value = await api.cosmetics()
    const deepLink = String(route.query.item ?? '')
    if (deepLink) {
      const match = items.value.find((item) => item.slug === deepLink)
      if (match) selectItem(match)
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : '图鉴数据加载失败'
  } finally {
    loading.value = false
  }
})

watch(
  () => route.query.item,
  (slug) => {
    const value = typeof slug === 'string' ? slug : ''
    if (!value) {
      selected.value = null
      document.body.classList.remove('is-locked')
      return
    }
    if (selected.value?.slug === value) return
    const match = items.value.find((item) => item.slug === value)
    if (match) {
      selected.value = match
      document.body.classList.add('is-locked')
    }
  },
)

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.classList.remove('is-locked')
})
</script>

<template>
  <div class="gallery-page">
    <header class="page-head container">
      <div class="page-head__copy">
        <p class="kicker">COSTUME &amp; ACCESSORY ARCHIVE</p>
        <h1 class="serif">时装与物品图鉴</h1>
        <p>
          这里收录角色的时装与随身物品：名称、品质、获取方式、官方图、具体描述与备注。
          每一件都回到角色档案，说明它属于谁；不重复 BWIKI 的攻略与抽取建议，只做可核对的索引。
        </p>
        <p class="page-head__links">
          <RouterLink to="/characters">从人物索引进入 <span aria-hidden="true">→</span></RouterLink>
          <RouterLink to="/about">数据来源与版权说明 <span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
      <div class="page-head__count">
        <strong class="serif">{{ filtered.length }}</strong>
        <span v-if="filtered.length !== items.length">/ {{ items.length }} 件藏品</span>
        <span v-else>件藏品</span>
      </div>
    </header>

    <div ref="filterBarRef" class="filter-bar">
      <div class="container">
        <div class="filter-main">
          <div class="search-box">
            <Search :size="15" :stroke-width="1.6" />
            <input v-model="query" type="search" placeholder="按名称、描述、系列、英文名搜索……" />
            <button v-if="query" type="button" aria-label="清空搜索" @click="query = ''">
              <X :size="13" />
            </button>
          </div>

          <div class="kind-tabs" role="tablist" aria-label="藏品类型">
            <button
              v-for="tab in kindTabs"
              :key="tab.value"
              type="button"
              role="tab"
              :aria-selected="kind === tab.value"
              :class="{ 'is-active': kind === tab.value }"
              @click="kind = tab.value"
            >
              {{ tab.label }}
              <span class="mono">{{ tab.count }}</span>
            </button>
          </div>

          <div class="filter-right">
            <select v-model="sort" aria-label="排序方式">
              <option value="quality">按品质</option>
              <option value="character">按角色</option>
              <option value="name">按名称</option>
              <option value="recent">按赛季（新→旧）</option>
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
            <span class="filter-label">品质</span>
            <div class="filter-chips">
              <button
                v-for="item in qualityOptions"
                :key="item.name"
                type="button"
                :class="{ 'is-active': quality === item.name }"
                @click="quality = quality === item.name ? '' : item.name"
              >
                {{ item.name }}
                <span class="mono">{{ item.count }}</span>
              </button>
            </div>
          </div>

          <div class="filter-group">
            <span class="filter-label">角色</span>
            <div class="filter-chips filter-chips--scroll">
              <button
                v-for="item in characterOptions"
                :key="item.key"
                type="button"
                :class="{ 'is-active': character === item.key }"
                @click="character = character === item.key ? '' : item.key"
              >
                {{ item.label }}
                <span class="mono">{{ item.count }}</span>
              </button>
            </div>
          </div>

          <div class="filter-group">
            <span class="filter-label">限定</span>
            <div class="filter-chips">
              <button
                v-for="item in limitedOptions"
                :key="item"
                type="button"
                :class="{ 'is-active': limited === item }"
                @click="limited = limited === item ? '' : item"
              >
                {{ item }}
              </button>
            </div>
          </div>

          <div v-if="seriesOptions.length" class="filter-group">
            <span class="filter-label">系列</span>
            <div class="filter-chips filter-chips--scroll">
              <button
                v-for="item in seriesOptions"
                :key="item.name"
                type="button"
                :class="{ 'is-active': series === item.name }"
                @click="series = series === item.name ? '' : item.name"
              >
                {{ item.name }}
                <span class="mono">{{ item.count }}</span>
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
      <div v-if="loading" class="cosmetic-grid">
        <div v-for="index in 8" :key="index" class="cosmetic-card cosmetic-card--skeleton">
          <div class="cosmetic-card__visual" />
          <div class="cosmetic-card__body">
            <div class="skeleton-line" />
            <div class="skeleton-line short" />
          </div>
        </div>
      </div>

      <div v-else-if="error" class="state">
        <strong>图鉴读取失败</strong>
        <p>{{ error }}</p>
      </div>

      <template v-else>
        <div class="result-meta">
          <p>
            <span class="mono">{{ String(filtered.length).padStart(2, '0') }}</span>
            件藏品
            <span v-if="activeFilterCount" class="muted">· 已应用 {{ activeFilterCount }} 项筛选</span>
            <span class="muted">· {{ withImage }} 件有官方图</span>
          </p>
          <p v-if="hasMore" class="muted">
            已显示 {{ visibleItems.length }} / {{ filtered.length }} 件
          </p>
        </div>

        <div v-if="filtered.length" class="cosmetic-grid">
          <button
            v-for="item in visibleItems"
            :key="item.slug"
            type="button"
            class="cosmetic-card"
            :class="qualityClass[item.quality]"
            @click="selectItem(item)"
          >
            <span class="cosmetic-card__visual">
              <img
                v-if="item.image"
                :src="item.image"
                :alt="`${item.character || '通用'}${item.quality}${item.kind === 'skin' ? '时装' : '随身物品'}${item.name}`"
                loading="lazy"
              />
              <span v-else class="cosmetic-card__empty">图鉴待补</span>
              <span v-if="item.limited" class="cosmetic-card__limited">{{ item.limited }}</span>
            </span>
            <span class="cosmetic-card__body">
              <span class="cosmetic-card__quality">
                <span class="quality-badge">{{ item.quality }}</span>
                <span class="mono">{{ item.season ? `S${item.season}` : item.kind === 'skin' ? '时装' : '物品' }}</span>
              </span>
              <strong class="cosmetic-card__name">{{ item.name }}</strong>
              <span class="cosmetic-card__character">{{ item.character || '通用' }}</span>
            </span>
          </button>
        </div>

        <div v-if="filtered.length && hasMore" class="load-more">
          <button class="btn btn-ghost" type="button" @click="loadMore">
            继续加载 {{ Math.min(PAGE_STEP, filtered.length - visibleItems.length) }} 件
          </button>
          <p class="muted">还有 {{ filtered.length - visibleItems.length }} 件未显示</p>
        </div>

        <div v-else-if="!filtered.length" class="state empty-state">
          <strong>没有符合条件的藏品</strong>
          <p>换一个关键词，或清除筛选后再试。</p>
          <button class="btn btn-ghost" type="button" @click="resetFilters">重置筛选</button>
        </div>
      </template>
    </div>

    <Teleport to="body">
      <div
        v-if="selected"
        class="cosmetic-dialog"
        role="dialog"
        aria-modal="true"
        :aria-label="`${selected.name} 详情`"
        @click.self="closeItem"
      >
        <article class="cosmetic-sheet" :class="qualityClass[selected.quality]">
          <button class="cosmetic-sheet__close" type="button" aria-label="关闭" @click="closeItem">
            <X :size="18" />
          </button>

          <div class="cosmetic-sheet__figure">
            <img
              v-if="selected.image"
              :src="selected.image"
              :alt="`${selected.character || '通用'}${selected.quality}${selected.kind === 'skin' ? '时装' : '随身物品'}${selected.name}`"
            />
            <span v-else class="cosmetic-sheet__empty">官方图待补</span>
          </div>

          <div class="cosmetic-sheet__copy">
            <p class="kicker">
              {{ selected.kind === 'skin' ? 'COSTUME' : 'ACCESSORY' }} ·
              {{ selected.quality }}
              <template v-if="selected.season"> · 第 {{ selected.season }} 赛季</template>
            </p>
            <h2 class="serif">{{ selected.name }}</h2>
            <p v-if="selected.english_name" class="cosmetic-sheet__en mono">
              {{ selected.english_name }}
            </p>

            <div class="cosmetic-sheet__tags">
              <RouterLink
                v-if="selected.character_slug"
                :to="`/characters/${selected.character_slug}`"
                class="tag"
              >
                {{ selected.character }}
              </RouterLink>
              <span v-else class="tag">{{ selected.character || '通用' }}</span>
              <span v-if="selected.limited" class="tag tag-gold">{{ selected.limited }}</span>
              <button
                v-if="selected.series"
                class="tag tag-link"
                type="button"
                @click="series = selected.series || ''; closeItem()"
              >
                {{ selected.series }}
              </button>
              <span v-if="selected.collab" class="tag">{{ selected.collab }}联动</span>
            </div>

            <section class="cosmetic-sheet__section">
              <span class="cosmetic-sheet__label">具体描述</span>
              <p v-for="line in lines(selected.description)" :key="line" class="cosmetic-sheet__text">
                {{ line }}
              </p>
              <p v-if="!lines(selected.description).length" class="muted">官方描述尚未收录。</p>
            </section>

            <section v-if="lines(selected.note).length" class="cosmetic-sheet__section">
              <span class="cosmetic-sheet__label">备注</span>
              <p v-for="line in lines(selected.note)" :key="line" class="cosmetic-sheet__text">
                {{ line }}
              </p>
            </section>

            <dl class="cosmetic-sheet__facts">
              <div v-if="selected.obtain">
                <dt>获取方式</dt>
                <dd>{{ selected.obtain }}</dd>
              </div>
              <div v-if="selected.price">
                <dt>价格</dt>
                <dd>{{ selected.price }}</dd>
              </div>
              <div v-if="selected.related.length">
                <dt>相关</dt>
                <dd>{{ selected.related.join('、') }}</dd>
              </div>
            </dl>

            <a :href="wikiUrl(selected)" target="_blank" rel="noreferrer" class="cosmetic-sheet__source">
              BWIKI 原始条目 <ArrowUpRight :size="14" />
            </a>
          </div>
        </article>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.gallery-page {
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
  font-size: clamp(44px, 5.4vw, 72px);
  line-height: 1.1;
  letter-spacing: -0.05em;
}

.page-head__copy > p:nth-of-type(2) {
  max-width: 640px;
  margin-top: 18px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

.page-head__links {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 24px;
  margin-top: 16px;
  color: var(--ink-soft);
  line-height: 1.6;
}

.page-head__links a {
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line-strong);
  color: var(--pine);
  font-size: 16px;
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
}

.page-head__count strong {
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
  width: 260px;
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

.kind-tabs {
  display: flex;
  align-items: center;
  gap: 4px;
}

.kind-tabs button {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  padding: 6px 12px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--muted);
  font-size: 16px;
}

.kind-tabs button .mono {
  color: var(--faint);
  letter-spacing: 0.04em;
}

.kind-tabs button:hover {
  color: var(--ink);
}

.kind-tabs button.is-active {
  border-color: var(--line-strong);
  background: var(--surface);
  color: var(--pine);
}

.kind-tabs button.is-active .mono {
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
  align-items: flex-start;
  gap: 22px 28px;
  padding: 16px 0 20px;
  border-top: 1px solid var(--line);
}

.filter-group {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  min-width: 0;
  max-width: 100%;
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

.filter-chips--scroll {
  max-height: 116px;
  overflow-y: auto;
  padding-right: 4px;
}

.filter-chips button {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  padding: 3px 9px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--muted);
  font-size: 16px;
}

.filter-chips button .mono {
  color: var(--faint);
  letter-spacing: 0.04em;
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

.cosmetic-grid {
  display: grid;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  gap: 18px 14px;
}

.cosmetic-card {
  display: flex;
  flex-direction: column;
  padding: 0;
  border: 1px solid var(--line);
  background: var(--surface);
  text-align: left;
  transition: border-color 160ms ease, transform 200ms var(--ease);
}

.cosmetic-card:hover {
  border-color: var(--line-strong);
  transform: translateY(-3px);
}

.cosmetic-card__visual {
  position: relative;
  display: block;
  aspect-ratio: 3 / 4;
  background: linear-gradient(180deg, #f0ece1 0%, #e7e0d2 100%);
  overflow: hidden;
}

.cosmetic-card__visual img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  object-position: center bottom;
}

.cosmetic-card__empty {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.cosmetic-card__limited {
  position: absolute;
  top: 8px;
  left: 8px;
  padding: 1px 6px;
  background: rgba(246, 243, 236, 0.92);
  border: 1px solid var(--gold);
  color: #8a6428;
  font-size: 16px;
  line-height: 1.7;
}

.cosmetic-card__body {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 11px 12px 13px;
}

.cosmetic-card__quality {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  color: var(--faint);
}

.quality-badge {
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.06em;
  border-bottom: 1px solid var(--line-strong);
}

.cosmetic-card.is-mythic {
  border-top: 2px solid #6b4a7a;
}

.cosmetic-card.is-legend {
  border-top: 2px solid var(--gold);
}

.cosmetic-card.is-epic {
  border-top: 2px solid var(--clay);
}

.cosmetic-card.is-unique {
  border-top: 2px solid var(--pine);
}

.cosmetic-card.is-common {
  border-top: 2px solid var(--line-strong);
}

.cosmetic-card.is-legend .quality-badge,
.cosmetic-sheet.is-legend .quality-badge {
  color: #8a6428;
  border-color: var(--gold);
}

.cosmetic-card.is-mythic .quality-badge,
.cosmetic-sheet.is-mythic .quality-badge {
  color: #6b4a7a;
  border-color: #6b4a7a;
}

.cosmetic-card.is-epic .quality-badge,
.cosmetic-sheet.is-epic .quality-badge {
  color: var(--clay);
  border-color: var(--clay);
}

.cosmetic-card.is-unique .quality-badge,
.cosmetic-sheet.is-unique .quality-badge {
  color: var(--pine);
  border-color: var(--pine);
}

.cosmetic-card__name {
  color: var(--ink);
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 600;
  line-height: 1.45;
}

.cosmetic-card__character {
  color: var(--muted);
  font-size: 16px;
}

.cosmetic-card--skeleton {
  pointer-events: none;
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

.empty-state .btn {
  margin-top: 18px;
}

.load-more {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 36px 0 8px;
}

.load-more .btn {
  min-width: 220px;
  justify-content: center;
}

.load-more p {
  color: var(--faint);
  font-size: 16px;
}

.cosmetic-dialog {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: grid;
  place-items: center;
  padding: 40px 24px;
  background: rgba(30, 39, 34, 0.55);
  backdrop-filter: blur(2px);
}

.cosmetic-sheet {
  position: relative;
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 40px;
  width: min(960px, 100%);
  max-height: calc(100vh - 80px);
  overflow: auto;
  padding: 34px 38px 34px 34px;
  background: var(--paper);
  border: 1px solid var(--line-strong);
  box-shadow: var(--shadow-soft);
}

.cosmetic-sheet__close {
  position: absolute;
  top: 12px;
  right: 12px;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--muted);
}

.cosmetic-sheet__close:hover {
  color: var(--ink);
}

.cosmetic-sheet__figure {
  display: grid;
  place-items: center;
  align-self: start;
  min-height: 340px;
  padding: 18px;
  background: linear-gradient(180deg, #f0ece1 0%, #e7e0d2 100%);
  border: 1px solid var(--line);
}

.cosmetic-sheet__figure img {
  width: 100%;
  max-height: 420px;
  object-fit: contain;
}

.cosmetic-sheet__empty {
  color: var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.cosmetic-sheet__copy {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-right: 20px;
}

.cosmetic-sheet__copy h2 {
  font-size: clamp(30px, 3.4vw, 42px);
  line-height: 1.2;
}

.cosmetic-sheet__en {
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.cosmetic-sheet__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 2px;
}

.tag-link {
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--pine);
  cursor: pointer;
}

.cosmetic-sheet__section {
  margin-top: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.cosmetic-sheet__label {
  display: block;
  margin-bottom: 6px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.cosmetic-sheet__text {
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.9;
}

.cosmetic-sheet__facts {
  display: grid;
  gap: 6px;
  margin: 8px 0 0;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.cosmetic-sheet__facts > div {
  display: grid;
  grid-template-columns: 84px 1fr;
  gap: 10px;
}

.cosmetic-sheet__facts dt {
  color: var(--faint);
  font-size: 16px;
}

.cosmetic-sheet__facts dd {
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.7;
}

.cosmetic-sheet__source {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  align-self: flex-start;
  margin-top: 14px;
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line-strong);
  color: var(--pine);
  font-size: 16px;
}

.cosmetic-sheet__source:hover {
  color: var(--clay);
  border-color: var(--clay);
}

@media (max-width: 1400px) {
  .cosmetic-grid {
    grid-template-columns: repeat(6, minmax(0, 1fr));
  }
}

@media (max-width: 1200px) {
  .cosmetic-grid {
    grid-template-columns: repeat(5, minmax(0, 1fr));
  }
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

  .cosmetic-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .filter-bar {
    top: 62px;
  }

  .cosmetic-dialog {
    padding: 20px 12px;
    align-items: start;
  }

  .cosmetic-sheet {
    grid-template-columns: 1fr;
    gap: 22px;
    padding: 26px 20px;
    max-height: calc(100vh - 40px);
  }

  .cosmetic-sheet__copy {
    padding-right: 0;
  }

  .cosmetic-sheet__figure {
    min-height: 260px;
  }
}

@media (max-width: 680px) {
  .cosmetic-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .kind-tabs {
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
    gap: 16px;
  }

  .filter-group {
    flex-direction: column;
    gap: 6px;
    width: 100%;
  }

  .filter-chips--scroll {
    max-height: 96px;
  }

  .clear-filters {
    margin-left: 0;
  }
}
</style>
