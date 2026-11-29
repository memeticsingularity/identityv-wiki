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

export interface RoleDay {
  month: number
  day: number
  lunar: boolean
}

/** 角色日 = 角色生日；数据里允许「农历7月15日」这种写法 */
export function parseRoleDay(value?: string | null): RoleDay | null {
  if (!value) return null
  const match = /^(农历)?\s*(\d{1,2})月(\d{1,2})日$/.exec(value.trim())
  if (!match) return null
  return { lunar: Boolean(match[1]), month: Number(match[2]), day: Number(match[3]) }
}

/** 排序键：公历/农历月日都按字面月日排，未知日期排到最后 */
export function roleDaySortValue(value?: string | null): number {
  const parsed = parseRoleDay(value)
  return parsed ? parsed.month * 100 + parsed.day : Number.POSITIVE_INFINITY
}

export const monthNames = [
  '一月',
  '二月',
  '三月',
  '四月',
  '五月',
  '六月',
  '七月',
  '八月',
  '九月',
  '十月',
  '十一月',
  '十二月',
]

export const monthNamesEn = [
  'JAN',
  'FEB',
  'MAR',
  'APR',
  'MAY',
  'JUN',
  'JUL',
  'AUG',
  'SEP',
  'OCT',
  'NOV',
  'DEC',
]

/** 求生者的生日活动叫「角色日」，监管者叫「纪念日」 */
export function roleDayLabel(faction?: Faction | null): string {
  return faction === 'hunter' ? '纪念日' : '角色日'
}
