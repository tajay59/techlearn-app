import { beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { allPages, countOf } from './paging'

vi.mock('@/composables/useApi', () => ({ default: { get: vi.fn() } }))

const get = vi.mocked(api.get)

type Asked = { page?: number; per_page: number }

/** An API list of `count` numbers. */
function serve(count: number) {
  get.mockImplementation(async (_path, config) => {
    const { page = 1, per_page } = config!.params as Asked
    const all = Array.from({ length: count }, (_, i) => i)
    return {
      data: {
        data: all.slice((page - 1) * per_page, page * per_page),
        meta: { total: count, page, per_page, pages: Math.max(1, Math.ceil(count / per_page)) },
      },
    }
  })
}

beforeEach(() => {
  get.mockReset()
})

describe('allPages', () => {
  it('collects every page, in order, with the filters on each request', async () => {
    serve(250)
    expect(await allPages<number>('/users', { status: 'x' })).toEqual([...Array(250).keys()])
    expect(get.mock.calls.map(([, c]) => c!.params)).toEqual(
      [1, 2, 3].map(page => ({ status: 'x', page, per_page: 100 })),
    )
  })

  it('asks once for an empty list and for one full page', async () => {
    serve(0)
    expect(await allPages('/users')).toEqual([])
    serve(100)
    expect(await allPages('/users')).toHaveLength(100)
    expect(get).toHaveBeenCalledTimes(2)
  })

  it('stops at the most it was asked for', async () => {
    serve(1000)
    expect(await allPages('/audit', {}, 150)).toHaveLength(150)
    expect(get).toHaveBeenCalledTimes(2)
  })

  it('fails as a whole when a page fails', async () => {
    get.mockRejectedValue(new Error('down'))
    await expect(allPages('/users')).rejects.toThrow('down')
  })
})

it('countOf asks for the total only', async () => {
  serve(321)
  expect(await countOf('/assets')).toBe(321)
  expect((get.mock.calls[0][1]!.params as Asked).per_page).toBe(1)
})
