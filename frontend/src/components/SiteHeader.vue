<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Menu, Search, X } from 'lucide-vue-next'
import { useSearchPalette } from '../composables/useSearchPalette'

const route = useRoute()
const { open } = useSearchPalette()
const mobileOpen = ref(false)

const nav = [
  { label: '首页', to: '/', match: (path: string) => path === '/' },
  { label: '人物索引', to: '/characters', match: (path: string) => path.startsWith('/characters') },
  { label: 'NPC图鉴', to: '/npcs', match: (path: string) => path.startsWith('/npcs') },
  { label: '角色日', to: '/role-days', match: (path: string) => path.startsWith('/role-days') },
  { label: '时装图鉴', to: '/gallery', match: (path: string) => path.startsWith('/gallery') },
  { label: '剧情卷宗', to: '/stories', match: (path: string) => path.startsWith('/stories') },
  { label: '叙事分析', to: '/analysis', match: (path: string) => path.startsWith('/analysis') },
  { label: '关系图谱', to: '/graph', match: (path: string) => path.startsWith('/graph') },
]

const activePath = computed(() => route.path)

watch(
  () => route.fullPath,
  () => {
    mobileOpen.value = false
  },
)

function onKeydown(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    open()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <header class="site-header">
    <div class="container header-inner">
      <RouterLink to="/" class="brand" aria-label="夜莺档案首页">
        <span class="brand-mark" aria-hidden="true">
          <span class="brand-mark__char">夜</span>
        </span>
        <span class="brand-text">
          <strong>夜莺档案</strong>
          <em>NIGHTINGALE ARCHIVE</em>
        </span>
      </RouterLink>

      <nav class="desktop-nav" aria-label="主导航">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ 'is-active': item.match(activePath) }"
        >
          {{ item.label }}
        </RouterLink>
      </nav>

      <div class="header-actions">
        <button class="search-trigger" type="button" @click="open">
          <Search :size="15" :stroke-width="1.6" />
          <span>搜索档案</span>
          <kbd>Ctrl K</kbd>
        </button>
        <button
          class="mobile-toggle"
          type="button"
          :aria-label="mobileOpen ? '关闭菜单' : '打开菜单'"
          @click="mobileOpen = !mobileOpen"
        >
          <X v-if="mobileOpen" :size="19" />
          <Menu v-else :size="19" />
        </button>
      </div>
    </div>

    <div v-if="mobileOpen" class="mobile-nav">
      <div class="container">
        <RouterLink
          v-for="(item, index) in nav"
          :key="item.to"
          :to="item.to"
          class="mobile-link"
          :class="{ 'is-active': item.match(activePath) }"
        >
          <span class="mono">{{ String(index + 1).padStart(2, '0') }}</span>
          {{ item.label }}
        </RouterLink>
        <button class="mobile-search" type="button" @click="open(); mobileOpen = false">
          <Search :size="15" />
          搜索人物、章节、专题
        </button>
      </div>
    </div>
  </header>
</template>

<style scoped>
.site-header {
  position: sticky;
  top: 0;
  z-index: 40;
  background: var(--paper);
  border-bottom: 1px solid var(--line);
}

.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
  height: 72px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border: 1px solid var(--pine);
  color: var(--pine);
  position: relative;
}

.brand-mark::after {
  content: "";
  position: absolute;
  inset: 4px;
  border: 1px solid rgba(47, 74, 61, 0.22);
}

.brand-mark__char {
  font-family: var(--font-display);
  font-size: 18px;
  line-height: 1;
  transform: translateY(-1px);
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.brand-text strong {
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.brand-text em {
  margin-top: 4px;
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 16px;
  font-style: normal;
  letter-spacing: 0.18em;
}

.desktop-nav {
  display: flex;
  align-items: center;
  gap: 30px;
  margin-left: auto;
}

.nav-link {
  position: relative;
  padding: 6px 0;
  color: var(--ink-soft);
  font-size: 16px;
  letter-spacing: 0.04em;
  transition: color 160ms ease;
}

.nav-link::after {
  content: "";
  position: absolute;
  left: 0;
  right: 100%;
  bottom: 0;
  height: 1px;
  background: var(--pine);
  transition: right 220ms var(--ease);
}

.nav-link:hover,
.nav-link.is-active {
  color: var(--pine);
}

.nav-link:hover::after,
.nav-link.is-active::after {
  right: 0;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.search-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 34px;
  padding: 0 10px 0 12px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--muted);
  font-size: 16px;
  transition: border-color 160ms ease, color 160ms ease;
}

.search-trigger:hover {
  border-color: var(--line-strong);
  color: var(--ink);
}

.search-trigger kbd {
  margin-left: 4px;
  padding: 2px 5px;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--paper);
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.04em;
}

.mobile-toggle {
  display: none;
  width: 34px;
  height: 34px;
  border: 1px solid var(--line);
  background: var(--surface);
  align-items: center;
  justify-content: center;
}

.mobile-nav {
  display: none;
  border-top: 1px solid var(--line);
  padding: 12px 0 20px;
  background: var(--paper);
}

.mobile-link {
  display: flex;
  align-items: baseline;
  gap: 14px;
  padding: 13px 0;
  border-bottom: 1px solid var(--line);
  font-family: var(--font-display);
  font-size: 20px;
}

.mobile-link .mono {
  color: var(--gold);
  font-size: 16px;
  letter-spacing: 0.12em;
}

.mobile-link.is-active {
  color: var(--pine);
}

.mobile-search {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 10px;
  margin-top: 16px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--muted);
  font-size: 16px;
}

@media (max-width: 1050px) {
  .desktop-nav {
    gap: 20px;
  }

  .search-trigger span,
  .search-trigger kbd {
    display: none;
  }

  .search-trigger {
    width: 34px;
    justify-content: center;
    padding: 0;
  }
}

@media (max-width: 820px) {
  .desktop-nav {
    display: none;
  }

  .mobile-toggle,
  .mobile-nav {
    display: flex;
  }

  .mobile-nav {
    flex-direction: column;
  }
}

@media (max-width: 480px) {
  .header-inner {
    height: 62px;
  }

  .brand-text em {
    display: none;
  }
}
</style>
