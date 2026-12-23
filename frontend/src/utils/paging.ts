// Every list of the API comes a page at a time (docs/api/README.md, section 4.5).
import api from '@/composables/useApi'

export interface PageMeta {
  total: number
  page: number
  per_page: number
  pages: number
}

export interface Page<T> {
  data: T[]
  meta: PageMeta
}

const MAX_PER_PAGE = 100

/**
 * The whole list, for a screen that searches, filters and counts in the browser.
 * It stops after `most` records, for a list that never stops growing.
 */
export async function allPages<T>(
  path: string,
  params: Record<string, string | number> = {},
  most = Infinity,
): Promise<T[]> {
  const all: T[] = []
  for (let page = 1; ; page++) {
    const { data } = await api.get<Page<T>>(path, {
      params: { ...params, page, per_page: MAX_PER_PAGE },
    })
    all.push(...data.data)
    if (page >= data.meta.pages || all.length >= most) return all.slice(0, most)
  }
}

/** How many records a list has. */
export async function countOf(
  path: string,
  params: Record<string, string | number> = {},
): Promise<number> {
  const { data } = await api.get<Page<unknown>>(path, { params: { ...params, per_page: 1 } })
  return data.meta.total
}
