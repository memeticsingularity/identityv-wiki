<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Minus, Plus, RotateCcw } from 'lucide-vue-next'
import type { GraphEdge, GraphNode } from '../types'

const props = defineProps<{
  nodes: GraphNode[]
  edges: GraphEdge[]
  selected?: string | null
}>()

const emit = defineEmits<{ select: [slug: string] }>()

interface SimNode extends GraphNode {
  x: number
  y: number
  vx: number
  vy: number
  radius: number
  degree: number
}

const WIDTH = 1000
const HEIGHT = 700
const simNodes = ref<SimNode[]>([])
const hovered = ref<string | null>(null)
const zoom = ref(1)
const pan = ref({ x: 0, y: 0 })
const dragging = ref(false)
const pointer = ref({ x: 0, y: 0 })
const moved = ref(false)

const nodeMap = computed(() => {
  const map = new Map<string, SimNode>()
  for (const node of simNodes.value) map.set(node.slug, node)
  return map
})

function hash(value: string): number {
  let h = 2166136261
  for (let i = 0; i < value.length; i += 1) {
    h ^= value.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return (h >>> 0) / 4294967295
}

function layout() {
  const degrees = new Map<string, number>()
  for (const edge of props.edges) {
    degrees.set(edge.source, (degrees.get(edge.source) ?? 0) + 1)
    degrees.set(edge.target, (degrees.get(edge.target) ?? 0) + 1)
  }

  const anchors: Record<string, [number, number]> = {
    survivor: [280, 360],
    hunter: [730, 350],
    personal: [500, 610],
    other: [500, 110],
  }

  const groups = new Map<string, GraphNode[]>()
  for (const node of props.nodes) {
    const group = groups.get(node.faction) ?? []
    group.push(node)
    groups.set(node.faction, group)
  }

  const next: SimNode[] = []
  for (const [faction, group] of groups) {
    const anchor = anchors[faction] ?? anchors.other
    group.forEach((node, index) => {
      const seed = hash(node.slug)
      const angle = (index / Math.max(group.length, 1)) * Math.PI * 2 + seed * 0.6
      const spread = 70 + (index % 5) * 22
      const degree = degrees.get(node.slug) ?? 0
      next.push({
        ...node,
        x: anchor[0] + Math.cos(angle) * spread + (seed - 0.5) * 24,
        y: anchor[1] + Math.sin(angle) * spread * 0.8 + (seed - 0.5) * 24,
        vx: 0,
        vy: 0,
        degree,
        radius: node.featured ? 11 : degree >= 5 ? 8 : 6.2,
      })
    })
  }

  const count = next.length
  if (!count) {
    simNodes.value = []
    return
  }

  const anchorFor = (node: SimNode) => anchors[node.faction] ?? anchors.other
  const iterations = count > 60 ? 260 : 220
  for (let step = 0; step < iterations; step += 1) {
    const cooling = 1 - step / iterations
    for (let i = 0; i < count; i += 1) {
      const a = next[i]
      for (let j = i + 1; j < count; j += 1) {
        const b = next[j]
        let dx = b.x - a.x
        let dy = b.y - a.y
        if (dx === 0 && dy === 0) {
          dx = (hash(a.slug + b.slug) - 0.5) * 2
          dy = (hash(b.slug + a.slug) - 0.5) * 2
        }
        const distanceSq = dx * dx + dy * dy + 0.01
        const distance = Math.sqrt(distanceSq)
        const strength = (3400 / distanceSq) * cooling
        const fx = (dx / distance) * strength
        const fy = (dy / distance) * strength
        a.vx -= fx
        a.vy -= fy
        b.vx += fx
        b.vy += fy
      }
    }

    for (const edge of props.edges) {
      const a = next.find((node) => node.slug === edge.source)
      const b = next.find((node) => node.slug === edge.target)
      if (!a || !b) continue
      const dx = b.x - a.x
      const dy = b.y - a.y
      const distance = Math.sqrt(dx * dx + dy * dy) + 0.01
      const target = 96
      const force = (distance - target) * 0.012 * cooling
      const fx = (dx / distance) * force
      const fy = (dy / distance) * force
      a.vx += fx
      a.vy += fy
      b.vx -= fx
      b.vy -= fy
    }

    for (const node of next) {
      const [ax, ay] = anchorFor(node)
      node.vx += (ax - node.x) * 0.0035
      node.vy += (ay - node.y) * 0.0035
      node.vx += (WIDTH / 2 - node.x) * 0.0006
      node.vy += (HEIGHT / 2 - node.y) * 0.0006
      node.vx *= 0.86
      node.vy *= 0.86
      node.x += node.vx
      node.y += node.vy
      node.x = Math.max(50, Math.min(WIDTH - 50, node.x))
      node.y = Math.max(46, Math.min(HEIGHT - 46, node.y))
    }
  }

  // Normalise into a comfortable frame while keeping relative structure.
  const xs = next.map((node) => node.x)
  const ys = next.map((node) => node.y)
  const minX = Math.min(...xs)
  const maxX = Math.max(...xs)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const spanX = Math.max(maxX - minX, 1)
  const spanY = Math.max(maxY - minY, 1)
  for (const node of next) {
    node.x = 70 + ((node.x - minX) / spanX) * (WIDTH - 140)
    node.y = 64 + ((node.y - minY) / spanY) * (HEIGHT - 128)
  }

  simNodes.value = next
  resetView()
}

function resetView() {
  zoom.value = 1
  pan.value = { x: 0, y: 0 }
}

function zoomBy(delta: number) {
  zoom.value = Math.max(0.7, Math.min(2.4, zoom.value + delta))
}

function onWheel(event: WheelEvent) {
  event.preventDefault()
  const direction = event.deltaY > 0 ? -0.1 : 0.1
  zoomBy(direction)
}

function onPointerDown(event: PointerEvent) {
  if ((event.target as Element).closest('.node')) return
  dragging.value = true
  moved.value = false
  pointer.value = { x: event.clientX, y: event.clientY }
  ;(event.currentTarget as SVGElement).setPointerCapture?.(event.pointerId)
}

function onPointerMove(event: PointerEvent) {
  if (!dragging.value) return
  const dx = event.clientX - pointer.value.x
  const dy = event.clientY - pointer.value.y
  if (Math.abs(dx) + Math.abs(dy) > 3) moved.value = true
  pan.value = { x: pan.value.x + dx, y: pan.value.y + dy }
  pointer.value = { x: event.clientX, y: event.clientY }
}

function onPointerUp() {
  dragging.value = false
}

function selectNode(node: SimNode) {
  emit('select', node.slug)
}

watch(
  () => [props.nodes, props.edges],
  () => layout(),
  { immediate: true, deep: false },
)

const highlighted = computed(() => hovered.value ?? props.selected ?? null)
const neighbors = computed(() => {
  const slug = highlighted.value
  if (!slug) return new Set<string>()
  const set = new Set<string>([slug])
  for (const edge of props.edges) {
    if (edge.source === slug) set.add(edge.target)
    if (edge.target === slug) set.add(edge.source)
  }
  return set
})

function nodeOpacity(node: SimNode): number {
  if (!highlighted.value) return 1
  return neighbors.value.has(node.slug) ? 1 : 0.3
}

function isEdgeActive(edge: GraphEdge): boolean {
  if (!highlighted.value) return true
  return edge.source === highlighted.value || edge.target === highlighted.value
}

function shouldLabel(node: SimNode): boolean {
  return (
    props.nodes.length <= 36 ||
    node.featured ||
    node.slug === highlighted.value ||
    (highlighted.value ? neighbors.value.has(node.slug) : false)
  )
}
</script>

<template>
  <div class="graph-shell">
    <div class="graph-tools">
      <span class="graph-hint">滚轮缩放 · 拖拽平移</span>
      <div class="zoom-controls">
        <button type="button" aria-label="缩小" @click="zoomBy(-0.15)"><Minus :size="13" /></button>
        <span class="mono">{{ Math.round(zoom * 100) }}%</span>
        <button type="button" aria-label="放大" @click="zoomBy(0.15)"><Plus :size="13" /></button>
        <button type="button" aria-label="重置视图" @click="resetView"><RotateCcw :size="13" /></button>
      </div>
    </div>

    <svg
      class="graph-svg"
      :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
      role="img"
      aria-label="人物关系图谱"
      @wheel="onWheel"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointerleave="onPointerUp"
    >
      <g :transform="`translate(${pan.x} ${pan.y}) scale(${zoom})`">
        <line
          v-for="(edge, index) in edges"
          :key="`${edge.source}-${edge.target}-${edge.relation}-${index}`"
          :x1="nodeMap.get(edge.source)?.x"
          :y1="nodeMap.get(edge.source)?.y"
          :x2="nodeMap.get(edge.target)?.x"
          :y2="nodeMap.get(edge.target)?.y"
          class="edge"
          :class="{ 'is-active': isEdgeActive(edge) }"
          :stroke-width="isEdgeActive(edge) ? 1.2 : 0.6"
        />

        <g
          v-for="node in simNodes"
          :key="node.slug"
          class="node"
          :class="{
            'is-featured': node.featured,
            'is-selected': selected === node.slug,
            'is-dimmed': nodeOpacity(node) < 1,
          }"
          :transform="`translate(${node.x} ${node.y})`"
          :opacity="nodeOpacity(node)"
          role="button"
          tabindex="0"
          @mouseenter="hovered = node.slug"
          @mouseleave="hovered = null"
          @focus="hovered = node.slug"
          @blur="hovered = null"
          @pointerdown.stop
          @click.stop="selectNode(node)"
          @keydown.enter="selectNode(node)"
        >
          <circle
            :r="node.radius + 8"
            class="node-halo"
            :class="`faction-${node.faction}`"
          />
          <circle :r="node.radius" class="node-core" :class="`faction-${node.faction}`" />
          <text
            v-if="shouldLabel(node)"
            class="node-label"
            :y="node.radius + 14"
            text-anchor="middle"
          >
            {{ node.name }}
          </text>
          <title>{{ node.name }} · {{ node.full_name }}</title>
        </g>
      </g>
    </svg>

    <div class="graph-legend">
      <span><i class="legend-dot survivor" /> 求生者</span>
      <span><i class="legend-dot hunter" /> 监管者</span>
      <span><i class="legend-dot personal" /> 个人角色</span>
      <span class="legend-note">节点大小 = 关系数量</span>
    </div>
  </div>
</template>

<style scoped>
.graph-shell {
  position: relative;
  overflow: hidden;
  min-height: 560px;
  background: var(--surface);
  border: 1px solid var(--line);
  background-image: radial-gradient(rgba(47, 74, 61, 0.08) 0.7px, transparent 0.7px);
  background-size: 20px 20px;
}

.graph-tools {
  position: absolute;
  top: 14px;
  left: 16px;
  right: 16px;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  align-items: center;
  pointer-events: none;
}

.graph-hint {
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.zoom-controls {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px;
  background: var(--surface);
  border: 1px solid var(--line);
  pointer-events: auto;
}

.zoom-controls button {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: 0;
  background: transparent;
  color: var(--muted);
}

.zoom-controls button:hover {
  background: var(--paper);
  color: var(--ink);
}

.zoom-controls .mono {
  min-width: 38px;
  text-align: center;
  color: var(--faint);
  font-size: 8px;
}

.graph-svg {
  display: block;
  width: 100%;
  height: 620px;
  cursor: grab;
  touch-action: none;
  user-select: none;
}

.graph-svg:active {
  cursor: grabbing;
}

.edge {
  stroke: var(--line-strong);
  opacity: 0.38;
  transition: opacity 160ms ease;
}

.edge.is-active {
  stroke: var(--pine);
  opacity: 0.42;
}

.node {
  cursor: pointer;
  outline: none;
  transition: opacity 180ms ease;
}

.node-halo {
  fill: transparent;
  stroke: transparent;
  stroke-width: 1;
}

.node:hover .node-halo,
.node.is-selected .node-halo {
  stroke: var(--gold);
}

.node-core {
  stroke: var(--surface);
  stroke-width: 1.4;
  transition: r 160ms ease;
}

.node-core.faction-survivor {
  fill: var(--pine);
}

.node-core.faction-hunter {
  fill: var(--clay);
}

.node-core.faction-personal {
  fill: var(--gold);
}

.node-core.faction-other {
  fill: var(--faint);
}

.node.is-featured .node-core {
  stroke: var(--gold-soft);
  stroke-width: 2;
}

.node.is-selected .node-core {
  stroke: var(--ink);
  stroke-width: 2;
}

.node-label {
  fill: var(--ink-soft);
  font-family: var(--font-body);
  font-size: 10px;
  letter-spacing: 0.02em;
  pointer-events: none;
  paint-order: stroke;
  stroke: var(--surface);
  stroke-width: 3px;
  stroke-linejoin: round;
}

.node.is-featured .node-label {
  fill: var(--ink);
  font-size: 10.5px;
  font-weight: 500;
}

.node.is-selected .node-label {
  fill: var(--clay-deep);
  font-weight: 600;
}

.graph-legend {
  position: absolute;
  left: 16px;
  bottom: 14px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  padding: 7px 10px;
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 8.5px;
}

.graph-legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.legend-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.legend-dot.survivor {
  background: var(--pine);
}

.legend-dot.hunter {
  background: var(--clay);
}

.legend-dot.personal {
  background: var(--gold);
}

.legend-note {
  color: var(--faint);
  font-family: var(--font-mono);
  font-size: 7.5px;
  letter-spacing: 0.06em;
}

@media (max-width: 900px) {
  .graph-svg {
    height: 480px;
  }

  .graph-shell {
    min-height: 440px;
  }

  .graph-hint,
  .legend-note {
    display: none;
  }
}
</style>
