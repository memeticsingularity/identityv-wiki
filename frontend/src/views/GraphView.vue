<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowRight, ArrowUpRight, Network, RotateCcw, Users } from 'lucide-vue-next'
import { api } from '../api'
import type { CharacterDetail, GraphData, GraphEdge, GraphNode } from '../types'
import RelationGraph from '../components/RelationGraph.vue'
import { factionLabel, splitParagraphs } from '../lib/format'

const graph = ref<GraphData | null>(null)
const loading = ref(true)
const error = ref('')

const scope = ref<'core' | 'all'>('core')
const faction = ref('all')
const activeCategories = ref(new Set(['family', 'bond', 'conflict', 'contract', 'other']))
const selectedSlug = ref<string | null>(null)
const selectedCharacter = ref<CharacterDetail | null>(null)
const selectedLoading = ref(false)

const categories = [
  { key: 'family', label: '亲缘', words: ['父女', '母女', '父子', '母子', '兄妹', '姐弟', '夫妻', '亲属'] },
  { key: 'bond', label: '羁绊', words: ['朋友', '帮助', '同情', '合作', '保护', '收养', '治疗', '追随', '爱慕'] },
  { key: 'conflict', label: '冲突', words: ['憎恨', '出卖', '虐待', '仇敌', '利用', '欺骗', '杀害', '复仇', '敌对', '怀疑', '背叛', '竞争', '追捕', '囚禁'] },
  { key: 'contract', label: '交易', words: ['求助', '雇佣', '交易', '契约', '实验'] },
  { key: 'other', label: '其他', words: [] },
]

function categoryOf(edge: GraphEdge): string {
  for (const category of categories) {
    if (category.words.some((word) => edge.relation.includes(word))) return category.key
  }
  return 'other'
}

const allNodes = computed(() => graph.value?.nodes ?? [])
const allEdges = computed(() => graph.value?.edges ?? [])

const degreeMap = computed(() => {
  const map = new Map<string, number>()
  for (const edge of allEdges.value) {
    map.set(edge.source, (map.get(edge.source) ?? 0) + 1)
    map.set(edge.target, (map.get(edge.target) ?? 0) + 1)
  }
  return map
})

const coreSlugs = computed(() => {
  const set = new Set<string>()
  for (const node of allNodes.value) if (node.featured) set.add(node.slug)
  for (const edge of allEdges.value) {
    if (set.has(edge.source) || set.has(edge.target)) {
      set.add(edge.source)
      set.add(edge.target)
    }
  }
  return set
})

const filteredNodes = computed(() => {
  let nodes = allNodes.value
  if (faction.value !== 'all') nodes = nodes.filter((node) => node.faction === faction.value)
  if (scope.value === 'core') nodes = nodes.filter((node) => coreSlugs.value.has(node.slug))
  return nodes
})

const filteredEdges = computed(() => {
  const allowed = new Set(filteredNodes.value.map((node) => node.slug))
  return allEdges.value.filter(
    (edge) =>
      allowed.has(edge.source) &&
      allowed.has(edge.target) &&
      activeCategories.value.has(categoryOf(edge)),
  )
})

const selectedNode = computed(() =>
  selectedSlug.value ? allNodes.value.find((node) => node.slug === selectedSlug.value) : null,
)

const selectedEdges = computed(() => {
  if (!selectedSlug.value) return []
  return allEdges.value.filter(
    (edge) => edge.source === selectedSlug.value || edge.target === selectedSlug.value,
  )
})

const topConnected = computed(() =>
  allNodes.value
    .map((node) => ({ node, degree: degreeMap.value.get(node.slug) ?? 0 }))
    .sort((a, b) => b.degree - a.degree)
    .slice(0, 5),
)

const storyLead = computed(() => splitParagraphs(selectedCharacter.value?.story)[0] ?? '')

function toggleCategory(key: string) {
  const next = new Set(activeCategories.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  activeCategories.value = next
}

function otherName(edge: GraphEdge): GraphNode | undefined {
  const slug = edge.source === selectedSlug.value ? edge.target : edge.source
  return allNodes.value.find((node) => node.slug === slug)
}

function selectNode(slug: string) {
  selectedSlug.value = slug
  selectedCharacter.value = null
  selectedLoading.value = true
  api
    .character(slug)
    .then((data) => {
      if (selectedSlug.value === slug) selectedCharacter.value = data
    })
    .catch(() => undefined)
    .finally(() => {
      if (selectedSlug.value === slug) selectedLoading.value = false
    })
}

function resetControls() {
  scope.value = 'core'
  faction.value = 'all'
  activeCategories.value = new Set(['family', 'bond', 'conflict', 'contract', 'other'])
  selectedSlug.value = null
  selectedCharacter.value = null
}

onMounted(async () => {
  try {
    graph.value = await api.graph()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '数据加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="graph-page">
    <header class="graph-head container">
      <div>
        <p class="kicker">RELATION MAP · EVENT REASONING</p>
        <h1 class="serif">关系图谱</h1>
        <p class="graph-lede">
          关系来自游戏内「事件推理」，不是玩家配对。
          先看谁与谁相连，再回到章节里确认这段关系发生在什么时刻。
        </p>
      </div>
      <div class="graph-stats">
        <div>
          <strong class="serif">{{ allNodes.length }}</strong>
          <span>人物节点</span>
        </div>
        <div>
          <strong class="serif">{{ allEdges.length }}</strong>
          <span>关系边</span>
        </div>
        <div>
          <strong class="serif">{{ coreSlugs.size }}</strong>
          <span>核心网络</span>
        </div>
      </div>
    </header>

    <div v-if="loading" class="container state">
      <span class="spinner" />
      正在计算关系位置
    </div>

    <div v-else-if="error" class="container state">
      <strong>关系图谱暂时无法生成</strong>
      <p>{{ error }}</p>
    </div>

    <template v-else>
      <div class="control-bar">
        <div class="container control-inner">
          <div class="scope-tabs">
            <button
              type="button"
              :class="{ 'is-active': scope === 'core' }"
              @click="scope = 'core'"
            >
              核心网络
            </button>
            <button
              type="button"
              :class="{ 'is-active': scope === 'all' }"
              @click="scope = 'all'"
            >
              全部人物
            </button>
          </div>

          <select v-model="faction" aria-label="按阵营筛选">
            <option value="all">全部阵营</option>
            <option value="survivor">求生者</option>
            <option value="hunter">监管者</option>
            <option value="personal">个人角色</option>
          </select>

          <div class="category-toggles">
            <button
              v-for="category in categories"
              :key="category.key"
              type="button"
              :class="{ 'is-active': activeCategories.has(category.key) }"
              @click="toggleCategory(category.key)"
            >
              <span class="category-dot" :class="category.key" />
              {{ category.label }}
            </button>
          </div>

          <button type="button" class="reset-btn" @click="resetControls">
            <RotateCcw :size="12" /> 重置
          </button>
        </div>
      </div>

      <div class="graph-layout container">
        <div class="graph-main">
          <RelationGraph
            :nodes="filteredNodes"
            :edges="filteredEdges"
            :selected="selectedSlug"
            @select="selectNode"
          />
          <div class="graph-footnote">
            <span class="mono">{{ filteredNodes.length }} NODES / {{ filteredEdges.length }} EDGES</span>
            <span>点击节点查看档案；再次点击空白处不会取消选择。</span>
          </div>
        </div>

        <aside class="graph-aside">
          <div v-if="!selectedNode" class="aside-placeholder">
            <div class="placeholder-icon"><Network :size="24" :stroke-width="1.2" /></div>
            <h2 class="serif">从一个人开始</h2>
            <p>
              点击任意节点，查看其关系链条与登场章节。
              默认只展示「本期人物 + 直接关系人」，切换到「全部人物」可看到完整网络。
            </p>
            <div class="top-connected">
              <span class="eyebrow">MOST CONNECTED</span>
              <button
                v-for="item in topConnected"
                :key="item.node.slug"
                type="button"
                class="top-row"
                @click="selectNode(item.node.slug)"
              >
                <span>{{ item.node.name }}</span>
                <span class="mono">{{ item.degree }} 条</span>
                <ArrowRight :size="12" />
              </button>
            </div>
          </div>

          <div v-else class="selected-panel">
            <div class="selected-top">
              <div class="selected-portrait">
                <img
                  v-if="selectedNode.portrait"
                  :src="selectedNode.portrait"
                  :alt="selectedNode.name"
                />
                <Users v-else :size="24" />
              </div>
              <div>
                <span class="eyebrow">{{ factionLabel[selectedNode.faction] }}</span>
                <h2 class="serif">{{ selectedNode.name }}</h2>
                <p>{{ selectedNode.full_name }}</p>
              </div>
            </div>

            <div v-if="selectedLoading" class="selected-loading">
              <span class="spinner" /> 读取档案
            </div>
            <template v-else>
              <p v-if="storyLead" class="selected-story">{{ storyLead }}</p>
              <div class="selected-actions">
                <RouterLink :to="`/characters/${selectedNode.slug}`" class="btn btn-primary">
                  完整档案 <ArrowUpRight :size="14" />
                </RouterLink>
                <RouterLink
                  v-if="selectedCharacter?.chapters.length"
                  :to="`/stories/${selectedCharacter.chapters[0].slug}`"
                  class="btn btn-ghost"
                >
                  首个章节
                </RouterLink>
              </div>
            </template>

            <div class="selected-relations">
              <div class="selected-relations__head">
                <span class="eyebrow">CONNECTIONS</span>
                <span class="mono">{{ selectedEdges.length }}</span>
              </div>
              <div
                v-for="edge in selectedEdges.slice(0, 8)"
                :key="`${edge.source}-${edge.target}-${edge.relation}`"
                class="selected-edge"
              >
                <button
                  v-if="otherName(edge)"
                  type="button"
                  class="edge-person"
                  @click="selectNode(otherName(edge)!.slug)"
                >
                  {{ otherName(edge)?.name }}
                </button>
                <span class="edge-relation">
                  {{ edge.source === selectedNode.slug ? '→' : '←' }} {{ edge.relation }}
                </span>
                <span class="edge-direction">
                  {{ edge.source === selectedNode.slug ? edge.target : edge.source }}
                </span>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
.graph-page {
  padding-bottom: 60px;
}

.graph-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 56px;
  padding: 66px 0 40px;
}

.graph-head h1 {
  margin-top: 16px;
  font-size: clamp(52px, 6.5vw, 88px);
  line-height: 1.05;
  letter-spacing: -0.055em;
}

.graph-lede {
  max-width: 600px;
  margin-top: 18px;
  color: var(--ink-soft);
  font-size: 13.5px;
  line-height: 1.95;
}

.graph-stats {
  display: flex;
  gap: 32px;
  flex-shrink: 0;
  padding-bottom: 4px;
}

.graph-stats > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.graph-stats strong {
  color: var(--pine);
  font-size: 34px;
  line-height: 1;
  font-weight: 500;
}

.graph-stats span {
  color: var(--muted);
  font-size: 9.5px;
}

.control-bar {
  position: sticky;
  top: 72px;
  z-index: 20;
  background: rgba(246, 243, 236, 0.97);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.control-inner {
  display: flex;
  align-items: center;
  gap: 22px;
  min-height: 58px;
}

.scope-tabs {
  display: flex;
  gap: 2px;
  padding: 3px;
  border: 1px solid var(--line);
  background: var(--paper);
}

.scope-tabs button {
  padding: 4px 10px;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 10.5px;
}

.scope-tabs button.is-active {
  background: var(--surface);
  color: var(--pine);
}

.control-inner select {
  height: 32px;
  padding: 0 26px 0 9px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink-soft);
  font-size: 10.5px;
}

.category-toggles {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}

.category-toggles button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 8px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--faint);
  font-size: 10px;
  opacity: 0.55;
  transition: all 140ms ease;
}

.category-toggles button.is-active {
  border-color: var(--line);
  background: var(--surface);
  color: var(--ink-soft);
  opacity: 1;
}

.category-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--line-strong);
}

.category-dot.family {
  background: var(--gold);
}

.category-dot.bond {
  background: var(--pine);
}

.category-dot.conflict {
  background: var(--clay);
}

.category-dot.contract {
  background: #6f7d8c;
}

.category-dot.other {
  background: var(--faint);
}

.reset-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 9.5px;
}

.reset-btn:hover {
  color: var(--clay);
}

.graph-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 22px;
  padding-top: 22px;
}

.graph-main {
  min-width: 0;
}

.graph-footnote {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding-top: 10px;
  color: var(--faint);
  font-size: 9px;
}

.graph-footnote .mono {
  font-size: 8px;
  letter-spacing: 0.1em;
}

.graph-aside {
  min-height: 560px;
}

.aside-placeholder,
.selected-panel {
  height: 100%;
  padding: 24px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.placeholder-icon {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border: 1px solid var(--line);
  color: var(--pine);
}

.aside-placeholder h2 {
  margin-top: 18px;
  font-size: 25px;
}

.aside-placeholder > p {
  margin-top: 10px;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.9;
}

.top-connected {
  margin-top: 28px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.top-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 9px 0;
  border: 0;
  border-bottom: 1px solid var(--line);
  background: transparent;
  color: var(--ink-soft);
  font-size: 11px;
  text-align: left;
}

.top-row:hover {
  color: var(--pine);
}

.top-row span:first-child {
  flex: 1;
}

.top-row .mono {
  color: var(--faint);
  font-size: 8px;
}

.selected-top {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
}

.selected-portrait {
  display: grid;
  place-items: center;
  width: 78px;
  height: 94px;
  flex-shrink: 0;
  background: var(--paper-deep);
  overflow: hidden;
  color: var(--line-strong);
}

.selected-portrait img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 8%;
}

.selected-top h2 {
  margin-top: 2px;
  font-size: 27px;
}

.selected-top p {
  color: var(--muted);
  font-size: 10px;
}

.selected-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 18px 0;
  color: var(--muted);
  font-size: 10px;
}

.selected-loading .spinner {
  margin: 0;
  width: 14px;
  height: 14px;
}

.selected-story {
  margin-top: 16px;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.9;
}

.selected-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 18px;
}

.selected-actions .btn {
  min-height: 34px;
  padding: 0 12px;
  font-size: 10px;
}

.selected-relations {
  margin-top: 24px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
}

.selected-relations__head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.selected-edge {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 7px;
  align-items: baseline;
  padding: 7px 0;
  border-bottom: 1px solid var(--line);
  font-size: 10px;
}

.edge-person {
  border: 0;
  background: transparent;
  padding: 0;
  color: var(--pine);
  font-size: 10px;
  text-align: left;
}

.edge-person:hover {
  color: var(--clay);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.edge-relation {
  color: var(--clay);
  font-size: 9px;
}

.edge-direction {
  color: var(--faint);
  font-size: 8.5px;
  text-align: right;
}

@media (max-width: 1080px) {
  .graph-layout {
    grid-template-columns: 1fr;
  }

  .graph-aside {
    min-height: auto;
  }

  .aside-placeholder {
    display: grid;
    grid-template-columns: 44px 1fr;
    column-gap: 16px;
  }

  .aside-placeholder > p,
  .top-connected {
    grid-column: 1 / -1;
  }
}

@media (max-width: 900px) {
  .graph-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 24px;
    padding-top: 44px;
  }

  .control-inner {
    flex-wrap: wrap;
    gap: 8px;
    padding: 10px 0;
  }

  .control-bar {
    top: 62px;
  }

  .category-toggles {
    width: 100%;
  }

  .reset-btn {
    margin-left: 0;
  }
}

@media (max-width: 600px) {
  .graph-stats {
    gap: 22px;
  }

  .graph-stats strong {
    font-size: 26px;
  }

  .graph-footnote span:last-child {
    display: none;
  }

  .selected-top {
    align-items: flex-start;
  }

  .selected-portrait {
    width: 60px;
    height: 74px;
  }
}
</style>
