import type { Faction } from '../types'

export const factionLabel: Record<Faction, string> = {
  survivor: '求生者',
  hunter: '监管者',
  personal: '个人角色',
  other: '其他',
}

export const factionClass: Record<Faction, string> = {
  survivor: 'is-survivor',
  hunter: 'is-hunter',
  personal: 'is-personal',
  other: 'is-other',
}

export function pad(value: number, length = 2): string {
  return String(value).padStart(length, '0')
}

export function difficultyMarks(value?: number | null): string {
  if (!value) return '—'
  return `${value.toFixed(1)} / 3`
}

export function confidenceTone(value?: string | null): string {
  if (!value) return 'unknown'
  if (value.includes('高')) return 'high'
  if (value.includes('低')) return 'low'
  return 'mid'
}

export function evidenceClass(type: string): string {
  if (type === '原文') return 'is-source'
  if (type === '整理') return 'is-arranged'
  return 'is-inference'
}

export function splitParagraphs(value?: string | null): string[] {
  if (!value) return []
  return value
    .split(/\n+/)
    .map((line) => line.trim())
    .filter(Boolean)
}
