export type Faction = 'survivor' | 'hunter' | 'personal' | 'other'

export interface CharacterSummary {
  slug: string
  name: string
  full_name?: string | null
  faction: Faction
  faction_label?: string | null
  roles: string[]
  difficulty?: number | null
  gender?: string | null
  birthday?: string | null
  portrait?: string | null
  avatar?: string | null
  featured: boolean
  sort_order: number
}

export interface Relation {
  source: string
  target: string
  relation: string
  note?: string | null
  source_slug?: string | null
  target_slug?: string | null
  source_character?: CharacterSummary | null
  target_character?: CharacterSummary | null
}

export interface GalleryEntry {
  name: string
  quality: string
  slug?: string
  image?: string | null
  description?: string | null
  note?: string | null
  limited?: string | null
  series?: string | null
  season?: number | null
  obtain?: string | null
  price?: string | null
}

export interface RoleDayLetterItem {
  title: string
  body: string
}

export interface RoleDayLetter {
  year: number
  index: number
  items: RoleDayLetterItem[]
}

export interface RoleDayReward {
  index: number
  type: string
  name: string
  obtain?: string | null
  icon?: string | null
}

export interface CharacterDetail extends CharacterSummary {
  source_name?: string | null
  release_date?: string | null
  story?: string | null
  traits: { name: string; kind: string; description?: string }[]
  skins: GalleryEntry[]
  accessories: GalleryEntry[]
  deductions: {
    index: number
    title: string
    content: string
    conclusion: string
  }[]
  profile: Record<string, string>
  role_days: { title: string; content: string }[]
  role_day_letters: RoleDayLetter[]
  role_day_rewards: RoleDayReward[]
  relations: Relation[]
  diary?: string | null
  voice: Record<string, string>
  price?: string | null
  aliases?: string | null
  chapters: ChapterSummary[]
}

export interface ChapterSummary {
  slug: string
  arc_slug: string
  arc_title: string
  arc_order: number
  order: number
  title: string
  era?: string | null
  summary?: string | null
  quote?: string | null
  cover_tone?: string | null
  characters: CharacterSummary[]
}

export interface AnalysisBlock {
  question?: string
  thesis?: string
  confidence?: string
  points?: { title: string; text: string }[]
  counterpoints?: string[]
}

export interface Evidence {
  label: string
  type: '原文' | '整理' | '推论' | string
  source: string
  excerpt: string
  note: string
}

export interface ChapterDetail extends ChapterSummary {
  beats: { label: string; title: string; text: string }[]
  evidence: Evidence[]
  analysis: AnalysisBlock
  insight_slugs: string[]
  insights: InsightSummary[]
  prev?: ChapterSummary | null
  next?: ChapterSummary | null
}

export interface Arc {
  slug: string
  title: string
  subtitle?: string | null
  era?: string | null
  summary?: string | null
  themes: string[]
  status?: string | null
  order: number
  chapters: ChapterSummary[]
}

export interface InsightSummary {
  slug: string
  title: string
  question?: string | null
  thesis?: string | null
  confidence?: string | null
  tags: string[]
  summary?: string | null
  order: number
  related_characters: CharacterSummary[]
}

export interface InsightDetail extends InsightSummary {
  sections: { heading: string; body: string }[]
  evidence: Evidence[]
  counterpoints: string[]
  open_questions: string[]
  related_chapters: ChapterSummary[]
}

export interface GraphNode {
  slug: string
  name: string
  full_name?: string | null
  faction: Faction
  portrait?: string | null
  featured: boolean
}

export interface GraphEdge {
  source: string
  target: string
  relation: string
}

export interface GraphData {
  nodes: GraphNode[]
  edges: GraphEdge[]
}

export interface SearchHit {
  type: 'character' | 'chapter' | 'insight' | 'cosmetic'
  title: string
  subtitle?: string | null
  href: string
  meta?: string | null
}

export interface SearchResult {
  query: string
  hits: SearchHit[]
}

export type CosmeticKind = 'skin' | 'accessory'

export interface Cosmetic {
  slug: string
  name: string
  kind: CosmeticKind
  quality: string
  character?: string | null
  character_slug?: string | null
  character_kind?: string | null
  obtain?: string | null
  price?: string | null
  description?: string | null
  note?: string | null
  limited?: string | null
  english_name?: string | null
  collab?: string | null
  series?: string | null
  season?: number | null
  related: string[]
  image?: string | null
  page?: string | null
}

export interface CosmeticDetail extends Cosmetic {
  character_character?: CharacterSummary | null
  related_items: Cosmetic[]
}

export interface Meta {
  fetched_at: string
  source: string
  source_label: string
  characters: number
  arcs: number
  chapters: number
  insights: number
  portraits: number
  cosmetics: number
  skins: number
  accessories: number
  license_note: string
}
