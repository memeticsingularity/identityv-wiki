<script setup lang="ts">
import { pad } from '../lib/format'

defineProps<{
  items: { id: string; label: string }[]
  title?: string
  active?: string
}>()

function jump(id: string) {
  const target = document.getElementById(id)
  if (!target) return
  target.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
</script>

<template>
  <nav class="toc" aria-label="本页目录">
    <span class="toc__title">{{ title || '本页目录' }}</span>
    <button
      v-for="(item, index) in items"
      :key="item.id"
      type="button"
      class="toc__link"
      :class="{ 'is-active': active === item.id }"
      :aria-current="active === item.id ? 'true' : undefined"
      @click="jump(item.id)"
    >
      <span class="toc__num">{{ pad(index + 1) }}</span>
      <span>{{ item.label }}</span>
    </button>
  </nav>
</template>

<style scoped>
.toc {
  display: flex;
  flex-direction: column;
  border-top: 1px solid var(--line);
}

.toc__title {
  padding: 12px 0 10px;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.toc__link {
  display: grid;
  grid-template-columns: 34px 1fr;
  gap: 8px;
  align-items: baseline;
  width: 100%;
  padding: 10px 0;
  border: 0;
  border-bottom: 1px solid var(--line);
  background: transparent;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.55;
  text-align: left;
  transition: color 150ms ease, padding 180ms var(--ease);
}

.toc__link:hover {
  padding-left: 5px;
  color: var(--pine);
}

.toc__link.is-active {
  padding-left: 5px;
  color: var(--pine);
  font-weight: 600;
}

.toc__link.is-active .toc__num {
  color: var(--pine);
}

.toc__num {
  color: var(--gold);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.04em;
}
</style>
