<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { BookOpen, CornerDownLeft, Search, ScrollText, User, X } from 'lucide-vue-next'
import { api } from '../api'
import type { SearchHit } from '../types'
import { useSearchPalette } from '../composables/useSearchPalette'

const { isOpen, close } = useSearchPalette()
const router = useRouter()
const query = ref('')
const hits = ref<SearchHit[]>([])
const loading = ref(false)
const activeIndex = ref(0)
const inputRef = ref<HTMLInputElement | null>(null)
let timer: number | undefined
let requestId = 0

watch(isOpen, (open) => {
  document.body.style.overflow = open ? 'hidden' : ''
  if (open) {
    window.setTimeout(() => inputRef.value?.focus(), 30)
  } else {
    query.value = ''
    hits.value = []
    activeIndex.value = 0
  }
})

onBeforeUnmount(() => {
  document.body.style.overflow = ''
})

function runSearch() {
  const value = query.value.trim()
  if (!value) {
    hits.value = []
    loading.value = false
    return
  }
  const current = ++requestId
  loading.value = true
  window.clearTimeout(timer)
  timer = window.setTimeout(async () => {
    try {
      const result = await api.search(value)
      if (current === requestId) {
        hits.value = result.hits
        activeIndex.value = 0
      }
    } catch {
      if (current === requestId) hits.value = []
    } finally {
      if (current === requestId) loading.value = false
    }
  }, 160)
}

function go(hit: SearchHit) {
  close()
  router.push(hit.href)
}

function onKeydown(event: KeyboardEvent) {
  if (!isOpen.value) return
  if (event.key === 'Escape') {
    event.preventDefault()
    close()
  } else if (event.key === 'ArrowDown') {
    event.preventDefault()
    if (hits.value.length) activeIndex.value = (activeIndex.value + 1) % hits.value.length
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    if (hits.value.length)
      activeIndex.value = (activeIndex.value - 1 + hits.value.length) % hits.value.length
  } else if (event.key === 'Enter') {
    event.preventDefault()
    const hit = hits.value[activeIndex.value]
    if (hit) go(hit)
  }
}

const typeLabel: Record<SearchHit['type'], string> = {
  character: '人物',
  chapter: '章节',
  insight: '专题',
  cosmetic: '图鉴',
}
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="isOpen"
        class="palette-backdrop"
        role="dialog"
        aria-modal="true"
        aria-label="搜索档案"
        @mousedown.self="close"
        @keydown="onKeydown"
      >
        <div class="palette">
          <div class="palette-input">
            <Search :size="18" :stroke-width="1.6" />
            <input
              ref="inputRef"
              v-model="query"
              type="search"
              placeholder="搜索人物、章节、分析专题……"
              autocomplete="off"
              @input="runSearch"
            />
            <button type="button" aria-label="关闭搜索" @click="close">
              <X :size="16" />
            </button>
          </div>

          <div class="palette-body">
            <div v-if="!query.trim()" class="palette-hint">
              <p class="eyebrow">QUICK START</p>
              <div class="quick-links">
                <RouterLink to="/characters/yuan-ding" @click="close">
                  <User :size="14" /> 园丁 · 艾玛·伍兹
                </RouterLink>
                <RouterLink to="/stories/wake-from-memory" @click="close">
                  <BookOpen :size="14" /> 从记忆中醒来
                </RouterLink>
                <RouterLink to="/analysis/memory-as-stage" @click="close">
                  <ScrollText :size="14" /> 记忆不是背景
                </RouterLink>
              </div>
            </div>

            <div v-else-if="loading" class="palette-loading">
              <span class="spinner" />
              正在翻找档案
            </div>

            <div v-else-if="!hits.length" class="palette-empty">
              没有找到「{{ query }}」相关条目
            </div>

            <ul v-else class="palette-results">
              <li v-for="(hit, index) in hits" :key="`${hit.type}-${hit.href}`">
                <button
                  type="button"
                  class="result-row"
                  :class="{ 'is-active': index === activeIndex }"
                  @mouseenter="activeIndex = index"
                  @click="go(hit)"
                >
                  <span class="result-type" :class="`is-${hit.type}`">
                    {{ typeLabel[hit.type] }}
                  </span>
                  <span class="result-text">
                    <strong>{{ hit.title }}</strong>
                    <small>{{ hit.subtitle }}</small>
                  </span>
                  <span class="result-meta">{{ hit.meta }}</span>
                  <CornerDownLeft v-if="index === activeIndex" :size="13" class="enter-icon" />
                </button>
              </li>
            </ul>
          </div>

          <div class="palette-footer">
            <span><kbd>↑</kbd><kbd>↓</kbd> 选择</span>
            <span><kbd>↵</kbd> 打开</span>
            <span><kbd>esc</kbd> 关闭</span>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.palette-backdrop {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 12vh 20px 20px;
  background: rgba(30, 39, 34, 0.36);
  backdrop-filter: blur(2px);
}

.palette {
  width: min(680px, 100%);
  max-height: 72vh;
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--line-strong);
  box-shadow: 0 40px 90px -50px rgba(20, 30, 25, 0.6);
}

.palette-input {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 18px 20px;
  border-bottom: 1px solid var(--line);
  color: var(--muted);
}

.palette-input input {
  flex: 1;
  border: 0;
  outline: 0;
  background: transparent;
  font-family: var(--font-display);
  font-size: 20px;
  color: var(--ink);
}

.palette-input input::placeholder {
  color: var(--faint);
}

.palette-input button {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border: 0;
  background: transparent;
  color: var(--muted);
}

.palette-body {
  overflow-y: auto;
  padding: 10px;
  min-height: 150px;
}

.palette-hint {
  padding: 15px 12px;
}

.quick-links {
  display: grid;
  gap: 2px;
  margin-top: 10px;
}

.quick-links a {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  color: var(--ink-soft);
  font-size: 16px;
  transition: background 140ms ease, color 140ms ease;
}

.quick-links a:hover {
  background: var(--paper);
  color: var(--pine);
}

.palette-loading,
.palette-empty {
  padding: 42px 20px;
  color: var(--muted);
  text-align: center;
  font-size: 16px;
}

.palette-results {
  margin: 0;
  padding: 0;
  list-style: none;
}

.result-row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 11px 12px;
  border: 0;
  border-bottom: 1px solid var(--line);
  background: transparent;
  text-align: left;
}

.result-row:last-child {
  border-bottom: 0;
}

.result-row.is-active {
  background: var(--paper);
}

.result-type {
  flex-shrink: 0;
  width: 42px;
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.result-type.is-character {
  color: var(--pine);
}

.result-type.is-insight {
  color: var(--clay);
}

.result-type.is-cosmetic {
  color: var(--gold);
}

.result-text {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.result-text strong {
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.result-text small {
  margin-top: 2px;
  color: var(--muted);
  font-size: 16px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.result-meta {
  flex-shrink: 0;
  color: var(--faint);
  font-size: 16px;
}

.enter-icon {
  color: var(--pine);
}

.palette-footer {
  display: flex;
  gap: 20px;
  padding: 10px 20px;
  border-top: 1px solid var(--line);
  color: var(--faint);
  font-size: 16px;
}

kbd {
  display: inline-block;
  min-width: 16px;
  padding: 1px 4px;
  margin-right: 3px;
  border: 1px solid var(--line);
  border-radius: 2px;
  font-family: var(--font-mono);
  font-size: 16px;
  text-align: center;
}

@media (max-width: 640px) {
  .palette-backdrop {
    padding: 6vh 10px 10px;
  }

  .palette {
    max-height: 84vh;
  }

  .palette-input input {
    font-size: 17px;
  }

  .result-meta {
    display: none;
  }
}
</style>
