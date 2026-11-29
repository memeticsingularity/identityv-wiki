<script setup lang="ts">
import { computed, ref } from 'vue'
import { Search } from 'lucide-vue-next'
import type { CharacterSummary } from '../types'
import { factionClass, factionLabel, pad, roleDayLabel } from '../lib/format'

const props = withDefaults(
  defineProps<{
    character: CharacterSummary
    index?: number
    size?: 'default' | 'compact'
    variant?: 'avatar' | 'portrait'
  }>(),
  { index: 0, size: 'default', variant: 'avatar' },
)

const imageFailed = ref(false)
const imageSrc = computed(() =>
  props.variant === 'portrait'
    ? props.character.portrait ?? props.character.avatar ?? ''
    : props.character.avatar ?? props.character.portrait ?? '',
)

const roleDay = computed(() => {
  const value = props.character.birthday?.trim()
  return value && value !== '暂无' ? value : '待考'
})

const roleDayName = computed(() => roleDayLabel(props.character.faction))
</script>

<template>
  <RouterLink
    :to="`/characters/${character.slug}`"
    class="character-card"
    :class="{ 'is-compact': size === 'compact', 'is-portrait': variant === 'portrait' }"
  >
    <div class="character-card__visual">
      <span class="character-card__faction tag" :class="factionClass[character.faction]">
        {{ factionLabel[character.faction] }}
      </span>
      <span class="character-card__num">{{ pad(index || character.sort_order, 3) }}</span>
      <img
        v-if="imageSrc && !imageFailed"
        class="character-card__portrait character-card__avatar"
        :src="imageSrc"
        :alt="`${character.name}${variant === 'portrait' ? '立绘' : '头像'}`"
        loading="lazy"
        @error="imageFailed = true"
      />
      <div v-else class="portrait-fallback">
        <Search :size="22" :stroke-width="1" />
        <span>PORTRAIT PENDING</span>
      </div>
    </div>
    <div class="character-card__body">
      <div class="character-card__name">
        {{ character.name }}
        <span v-if="character.difficulty" class="difficulty">{{ character.difficulty.toFixed(1) }}</span>
      </div>
      <p class="character-card__full">{{ character.full_name || '身份待考' }}</p>
      <p class="character-card__day">
        <span class="character-card__day-label">{{ roleDayName }}</span>
        <span class="character-card__day-value mono">{{ roleDay }}</span>
      </p>
    </div>
  </RouterLink>
</template>

<style scoped>
.difficulty {
  margin-left: auto;
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  font-weight: 400;
}

.portrait-fallback {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: var(--line-strong);
}

.portrait-fallback span {
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.16em;
}

.is-compact .character-card__body {
  padding: 12px 13px 14px;
}

.is-compact .character-card__name {
  font-size: 17px;
}
</style>
