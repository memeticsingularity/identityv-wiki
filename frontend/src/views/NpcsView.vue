<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowUpRight, BookOpen } from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterDetail, CharacterSummary } from '../types'
import { factionLabel, pad, parseRoleDay, splitParagraphs } from '../lib/format'

const npcs = ref<CharacterSummary[]>([])
const details = ref<Record<string, CharacterDetail>>({})
const loading = ref(true)
const error = ref('')

const roleDayText = (value?: string | null) => {
  const parsed = parseRoleDay(value)
  return parsed ? value ?? '待考' : '待考'
}

const aliasOf = (slug: string) => details.value[slug]?.aliases?.trim() || '视角人物'

const excerpt = (slug: string) => {
  const story = details.value[slug]?.story
  const [first] = splitParagraphs(story)
  if (!first) return ''
  return first.length > 108 ? `${first.slice(0, 108)}……` : first
}

const sorted = computed(() => [...npcs.value].sort((a, b) => a.sort_order - b.sort_order))

onMounted(async () => {
  try {
    const rows = await api.characters()
    npcs.value = rows.filter((item) => item.faction === 'personal')
    const loaded = await Promise.all(
      npcs.value.map((item) => api.character(item.slug).catch(() => null)),
    )
    details.value = Object.fromEntries(
      loaded.filter((item): item is CharacterDetail => Boolean(item)).map((item) => [item.slug, item]),
    )
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="npcs-page">
    <header class="npcs-head container">
      <div>
        <p class="kicker">NPC INDEX · STORY PERSPECTIVE</p>
        <h1 class="serif">NPC 图鉴</h1>
        <p class="npcs-lede">
          奥尔菲斯与爱丽丝·德罗斯不属于求生者或监管者阵容，而是主线的视角人物。
          他们不参与对局，却决定了每一卷剧情从谁的记忆开始。这里单列他们的档案与角色日。
        </p>
        <p class="npcs-links">
          <RouterLink to="/characters">返回人物索引 <span aria-hidden="true">→</span></RouterLink>
          <RouterLink to="/role-days">全年角色日日历 <span aria-hidden="true">→</span></RouterLink>
        </p>
      </div>
      <div class="npcs-count">
        <strong class="serif">{{ npcs.length }}</strong>
        <span>位视角人物</span>
      </div>
    </header>

    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在调取 NPC 档案
    </div>

    <div v-else-if="error" class="container state">
      <strong>NPC 档案暂时无法打开</strong>
      <p>{{ error }}</p>
    </div>

    <section v-else class="container npcs-section">
      <div class="section-head">
        <div>
          <span class="section-index">PERSONAL · 个人角色</span>
          <h2 class="serif">谁在讲故事</h2>
        </div>
        <p>两张档案都同时是叙事装置：一个写别人的故事，一个把故事带回来。</p>
      </div>

      <div class="npc-grid">
        <RouterLink
          v-for="(npc, index) in sorted"
          :key="npc.slug"
          :to="`/characters/${npc.slug}`"
          class="npc-card"
        >
          <div class="npc-card__portrait">
            <img
              v-if="npc.portrait || npc.avatar"
              :src="npc.portrait ?? npc.avatar ?? ''"
              :alt="`${npc.name}立绘`"
              loading="lazy"
            />
            <div v-else class="npc-card__fallback">
              <BookOpen :size="24" :stroke-width="1.1" />
              <span>PORTRAIT PENDING</span>
            </div>
            <span class="mono npc-card__no">{{ pad(index + 1, 2) }}</span>
          </div>

          <div class="npc-card__body">
            <p class="eyebrow">{{ factionLabel[npc.faction] }} · {{ aliasOf(npc.slug) }}</p>
            <h3 class="serif">{{ npc.name }}</h3>
            <p v-if="npc.full_name && npc.full_name !== npc.name" class="npc-card__full">
              {{ npc.full_name }}
            </p>

            <dl class="npc-card__facts">
              <div>
                <dt>角色日</dt>
                <dd>{{ roleDayText(npc.birthday) }}</dd>
              </div>
              <div v-if="npc.roles.length">
                <dt>定位</dt>
                <dd>{{ npc.roles.join(' · ') }}</dd>
              </div>
              <div v-if="npc.difficulty">
                <dt>难度</dt>
                <dd class="mono">{{ npc.difficulty.toFixed(1) }}</dd>
              </div>
            </dl>

            <p v-if="excerpt(npc.slug)" class="npc-card__excerpt">{{ excerpt(npc.slug) }}</p>

            <span class="npc-card__cta">
              打开档案
              <ArrowUpRight :size="15" />
            </span>
          </div>
        </RouterLink>
      </div>

      <aside class="npcs-note">
        <p class="eyebrow">WHY SEPARATE</p>
        <p>
          人物索引只收录可对局角色，避免「可玩阵容」和「剧情视角」混在同一张筛选表里。
          两张 NPC 档案仍然使用同一套详情页、关系网与登场章节。
        </p>
      </aside>
    </section>
  </div>
</template>

<style scoped>
.npcs-page {
  padding-bottom: 60px;
}

.npcs-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 48px;
  padding: 64px 0 44px;
  border-bottom: 1px solid var(--line);
}

.npcs-head h1 {
  margin-top: 16px;
  font-size: clamp(48px, 6vw, 80px);
  line-height: 1.1;
  letter-spacing: -0.05em;
}

.npcs-lede {
  max-width: 620px;
  margin-top: 18px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.95;
}

.npcs-links {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 24px;
  margin-top: 18px;
}

.npcs-links a {
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line-strong);
  color: var(--pine);
  font-size: 16px;
}

.npcs-links a:hover {
  border-color: var(--clay);
  color: var(--clay);
}

.npcs-count {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding-bottom: 8px;
  flex-shrink: 0;
}

.npcs-count strong {
  color: var(--pine);
  font-size: 50px;
  font-weight: 500;
  line-height: 1;
}

.npcs-count span {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.08em;
}

.npcs-section {
  padding-top: 48px;
}

.npc-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.npc-card {
  display: grid;
  grid-template-columns: 200px minmax(0, 1fr);
  min-height: 340px;
  background: var(--surface);
  border: 1px solid var(--line);
  transition: border-color 200ms ease, transform 200ms ease;
}

.npc-card:hover {
  border-color: var(--pine);
  transform: translateY(-3px);
}

.npc-card__portrait {
  position: relative;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 16px 8px 0;
  background: var(--paper-deep);
  border-right: 1px solid var(--line);
  overflow: hidden;
}

.npc-card__portrait img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  object-position: center bottom;
}

.npc-card__fallback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: var(--line-strong);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.12em;
}

.npc-card__no {
  position: absolute;
  top: 12px;
  left: 12px;
  color: var(--faint);
  font-size: 16px;
  letter-spacing: 0.1em;
}

.npc-card__body {
  display: flex;
  flex-direction: column;
  padding: 24px 26px 22px;
}

.npc-card__body .eyebrow {
  color: var(--gold);
}

.npc-card__body h3 {
  margin-top: 12px;
  font-size: 30px;
  line-height: 1.25;
}

.npc-card__full {
  margin-top: 4px;
  color: var(--ink-soft);
  font-size: 16px;
}

.npc-card__facts {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 26px;
  margin: 18px 0 0;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.npc-card__facts div {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.npc-card__facts dt {
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.06em;
}

.npc-card__facts dd {
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
}

.npc-card__excerpt {
  margin-top: 16px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.85;
}

.npc-card__cta {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: auto;
  padding-top: 18px;
  color: var(--pine);
  font-size: 16px;
}

.npc-card:hover .npc-card__cta {
  color: var(--clay);
}

.npcs-note {
  margin-top: 26px;
  padding: 22px 26px;
  background: var(--paper-deep);
  border: 1px solid var(--line);
}

.npcs-note p:last-child {
  max-width: 760px;
  margin-top: 8px;
  color: var(--muted);
  font-size: 16px;
  line-height: 1.9;
}

@media (max-width: 1000px) {
  .npc-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 820px) {
  .npcs-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 24px;
    padding-top: 44px;
  }

  .npcs-count {
    padding-bottom: 0;
  }

  .npc-card {
    grid-template-columns: 150px minmax(0, 1fr);
  }
}

@media (max-width: 560px) {
  .npc-card {
    grid-template-columns: 1fr;
  }

  .npc-card__portrait {
    min-height: 240px;
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }

  .npc-card__body {
    padding: 20px;
  }

  .npc-card__body h3 {
    font-size: 26px;
  }
}
</style>
