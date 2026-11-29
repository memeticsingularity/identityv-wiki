import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, type Ref } from 'vue'

/**
 * 动态分页：每页条数由「当前栅格列数 × 一屏能放下的行数」实时算出。
 *
 * 参考隔壁神绊的角色图鉴：列数从 grid 的 computedStyle 里数，行数用
 * 「视口高 − 吸顶筛选栏下沿 − 固定底部分页条」除以实测卡片高，再留一行缓冲。
 * 只把当前页切片挂进 DOM，几百张卡片也不会一次性渲染。
 */
export interface ViewportPaginationOptions {
  /** 承载卡片的 grid 容器 */
  grid: Ref<HTMLElement | null>
  /** grid 上方的吸顶元素（筛选栏），用于计算可视区起点 */
  boundary?: Ref<HTMLElement | null>
  /** 卡片尚未渲染时的兜底高度 */
  estimateItemHeight?: number
  /** 最少行数，避免大屏首屏只剩一条 */
  minRows?: number
  /** 最多行数，避免超长屏一页塞太多 */
  maxRows?: number
  /** 额外缓冲行数；默认 0，页内必须完整落在「吸顶栏下沿 — 分页条」之间 */
  bufferRows?: number
}

export function useViewportPagination(total: Ref<number>, options: ViewportPaginationOptions) {
  const perPage = ref(12)
  const page = ref(1)

  const pageCount = computed(() => Math.max(1, Math.ceil(total.value / Math.max(1, perPage.value))))
  const pageStart = computed(() => (page.value - 1) * perPage.value)
  const pageSize = computed(() =>
    Math.max(0, Math.min(perPage.value, total.value - pageStart.value)),
  )

  let frame = 0
  let resizeTimer: number | undefined
  let observer: ResizeObserver | null = null

  /** 底部分页条实际占位；组件挂载后会写入 --pager-h */
  function pagerReserve() {
    const raw = getComputedStyle(document.documentElement).getPropertyValue('--pager-h')
    const height = Number.parseFloat(raw)
    return (Number.isFinite(height) && height > 0 ? height : 64) + 24
  }

  function measure() {
    const grid = options.grid.value
    if (!grid) return

    const style = getComputedStyle(grid)
    const columns = (style.gridTemplateColumns || '').split(' ').filter(Boolean).length || 1
    const rawGap = Number.parseFloat(style.rowGap)
    const gap = Number.isFinite(rawGap) ? rawGap : 16

    const card = grid.firstElementChild as HTMLElement | null
    const itemHeight = card?.getBoundingClientRect().height || options.estimateItemHeight || 280
    if (!itemHeight) return

    const boundary = options.boundary?.value
    let stickyBottom = 72
    if (boundary) {
      // 吸顶栏未滚动时还在页面中部，取它「贴住」时的下沿（top + 高度），
      // 这样翻到下一页、页面滚到栅格顶部时的可用高度才一致。
      const rect = boundary.getBoundingClientRect()
      const stickyTop = Number.parseFloat(getComputedStyle(boundary).top) || 72
      stickyBottom = Math.min(rect.bottom, stickyTop + rect.height)
    }
    const available = window.innerHeight - stickyBottom - pagerReserve()
    if (!Number.isFinite(available)) return

    const minRows = options.minRows ?? 2
    const maxRows = options.maxRows ?? 6
    const buffer = options.bufferRows ?? 0
    const fit = Math.floor((available + gap) / (itemHeight + gap))
    const rows = Math.min(maxRows, Math.max(minRows, fit + buffer))

    const next = Math.max(columns, columns * rows)
    if (next !== perPage.value) perPage.value = next
  }

  async function refresh() {
    await nextTick()
    cancelAnimationFrame(frame)
    frame = requestAnimationFrame(measure)
  }

  function reset() {
    page.value = 1
  }

  watch(total, () => {
    if (page.value > pageCount.value) page.value = pageCount.value
    void refresh()
  })

  watch(pageCount, (count) => {
    if (page.value > count) page.value = count
  })

  watch(options.grid, () => void refresh())

  function onResize() {
    window.clearTimeout(resizeTimer)
    resizeTimer = window.setTimeout(() => void refresh(), 160)
  }

  onMounted(() => {
    window.addEventListener('resize', onResize)
    window.addEventListener('orientationchange', onResize)
    if (options.boundary?.value && 'ResizeObserver' in window) {
      observer = new ResizeObserver(() => void refresh())
      observer.observe(options.boundary.value)
      if (options.grid.value) observer.observe(options.grid.value)
    }
    void refresh()
    void document.fonts?.ready.then(() => refresh())
  })

  onBeforeUnmount(() => {
    cancelAnimationFrame(frame)
    window.clearTimeout(resizeTimer)
    window.removeEventListener('resize', onResize)
    window.removeEventListener('orientationchange', onResize)
    observer?.disconnect()
    observer = null
  })

  return { perPage, page, pageCount, pageStart, pageSize, measure: refresh, reset }
}
