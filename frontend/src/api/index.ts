import type {
  Arc,
  ChapterDetail,
  CharacterDetail,
  CharacterSummary,
  Cosmetic,
  CosmeticDetail,
  GraphData,
  InsightDetail,
  InsightSummary,
  Meta,
  SearchResult,
} from '../types'

const BASE = import.meta.env.VITE_API_BASE ?? ''

async function request<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  const url = new URL(`${BASE}${path}`, window.location.origin)
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== '' && value !== 'all') {
        url.searchParams.set(key, String(value))
      }
    }
  }
  const response = await fetch(url.toString(), { headers: { Accept: 'application/json' } })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || `请求失败（${response.status}）`)
  }
  return (await response.json()) as T
}

export const api = {
  meta: () => request<Meta>('/api/meta'),
  health: () => request<{ status: string; characters: number; chapters: number }>('/api/health'),
  characters: (params?: Record<string, string | number | undefined>) =>
    request<CharacterSummary[]>('/api/characters', params),
  character: (slug: string) => request<CharacterDetail>(`/api/characters/${slug}`),
  cosmetics: (params?: Record<string, string | number | undefined>) =>
    request<Cosmetic[]>('/api/cosmetics', params),
  cosmetic: (slug: string) => request<CosmeticDetail>(`/api/cosmetics/${slug}`),
  stories: () => request<Arc[]>('/api/stories'),
  chapter: (slug: string) => request<ChapterDetail>(`/api/stories/${slug}`),
  insights: () => request<InsightSummary[]>('/api/insights'),
  insight: (slug: string) => request<InsightDetail>(`/api/insights/${slug}`),
  graph: (faction = 'all') => request<GraphData>('/api/graph', { faction }),
  search: (q: string) => request<SearchResult>('/api/search', { q, limit: 24 }),
}
