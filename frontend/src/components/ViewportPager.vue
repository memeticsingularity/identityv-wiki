<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    page: number
    pageCount: number
    pageSize: number
    total: number
    /** 当前页第一条在整个列表里的序号（0 起）；分页长度不等时传入 */
    start?: number
    /** 当前页实际条数；分页长度不等时传入 */
    visible?: number
    /** 计量单位，例如「份档案」「条」 */
    unit?: string
    label?: string
  }>(),
  { unit: '条', label: '分页导航' },
)

const emit = defineEmits<{ (e: 'update:page', value: number): void }>()

const root = ref<HTMLElement | null>(null)

const visibleCount = computed(() => {
  if (props.visible !== undefined) return props.visible
  const start = props.start ?? (props.page - 1) * props.pageSize
  return Math.max(0, Math.min(props.pageSize, props.total - start))
})

function go(next: number) {
  const target = Math.min(props.pageCount, Math.max(1, next))
  if (target !== props.page) emit('update:page', target)
}

let observer: ResizeObserver | null = null

function publishHeight() {
  const height = root.value?.offsetHeight ?? 64
  document.documentElement.style.setProperty('--pager-h', `${height}px`)
}

onMounted(async () => {
  document.body.classList.add('has-viewport-pager')
  await nextTick()
  publishHeight()
  if ('ResizeObserver' in window && root.value) {
    observer = new ResizeObserver(publishHeight)
    observer.observe(root.value)
  }
})

onBeforeUnmount(() => {
  observer?.disconnect()
  observer = null
  document.body.classList.remove('has-viewport-pager')
  document.documentElement.style.removeProperty('--pager-h')
})
</script>

<template>
  <nav ref="root" class="viewport-pager" :aria-label="label">
    <div class="viewport-pager__inner container">
      <button
        type="button"
        class="viewport-pager__btn"
        :disabled="page <= 1"
        aria-label="上一页"
        @click="go(page - 1)"
      >
        <ChevronLeft :size="16" :stroke-width="1.8" />
        上一页
      </button>

      <p class="viewport-pager__status" aria-live="polite">
        <span class="viewport-pager__page">
          第 <strong class="mono">{{ page }}</strong> / {{ pageCount }} 页
        </span>
        <span class="viewport-pager__sep" aria-hidden="true">·</span>
        <span class="viewport-pager__detail">
          本页 {{ visibleCount }} 条 · 共 {{ total }} {{ unit }}
        </span>
      </p>

      <button
        type="button"
        class="viewport-pager__btn"
        :disabled="page >= pageCount"
        aria-label="下一页"
        @click="go(page + 1)"
      >
        下一页
        <ChevronRight :size="16" :stroke-width="1.8" />
      </button>
    </div>
  </nav>
</template>

<style scoped>
.viewport-pager {
  position: fixed;
  inset-inline: 0;
  bottom: 0;
  z-index: 30;
  background: var(--paper);
  border-top: 1px solid var(--line-strong);
  box-shadow: 0 -18px 40px -38px rgba(32, 36, 31, 0.7);
  padding-bottom: env(safe-area-inset-bottom, 0);
}

.viewport-pager::before {
  content: "";
  position: absolute;
  inset: 0 0 auto;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--gold), transparent);
  opacity: 0.5;
}

.viewport-pager__inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 64px;
  padding-block: 10px;
}

.viewport-pager__btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 40px;
  padding: 0 16px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--ink-soft);
  font-size: 16px;
  letter-spacing: 0.02em;
  transition: border-color 160ms ease, color 160ms ease, background 160ms ease;
}

.viewport-pager__btn:hover:not(:disabled) {
  border-color: var(--pine);
  color: var(--pine);
}

.viewport-pager__btn:disabled {
  border-color: var(--line);
  background: transparent;
  color: var(--faint);
  cursor: default;
}

.viewport-pager__status {
  display: flex;
  align-items: baseline;
  gap: 8px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.5;
  text-align: center;
}

.viewport-pager__page {
  color: var(--ink-soft);
  white-space: nowrap;
}

.viewport-pager__page strong {
  color: var(--pine);
  font-size: 17px;
  font-weight: 500;
}

.viewport-pager__sep {
  color: var(--line-strong);
}

.viewport-pager__detail {
  white-space: nowrap;
}

@media (max-width: 560px) {
  .viewport-pager__inner {
    gap: 8px;
  }

  .viewport-pager__btn {
    padding: 0 12px;
  }

  .viewport-pager__sep,
  .viewport-pager__detail {
    display: none;
  }
}
</style>
