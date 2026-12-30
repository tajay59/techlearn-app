import { afterEach, beforeEach, expect, it, vi } from 'vitest'

const shiki = vi.hoisted(() => ({
  createHighlighter: vi.fn(),
  loadTheme: vi.fn(),
  loadLanguage: vi.fn(),
  codeToHtml: vi.fn(),
}))
vi.mock('shiki', () => ({ createHighlighter: shiki.createHighlighter }))

beforeEach(() => {
  vi.resetModules()
  shiki.createHighlighter.mockResolvedValue(shiki)
  shiki.loadTheme.mockResolvedValue(undefined)
  shiki.loadLanguage.mockResolvedValue(undefined)
  shiki.codeToHtml.mockReturnValue('<pre>coloured</pre>')
})
afterEach(() => vi.resetAllMocks())

const load = async () => (await import('./useShiki')).highlightCode

it('fetches only the language and theme of the block', async () => {
  const highlightCode = await load()
  expect(await highlightCode('int a;', 'cpp', 'nord')).toBe('<pre>coloured</pre>')
  await highlightCode('int b;', 'cpp', 'nord')
  expect(shiki.createHighlighter.mock.calls).toEqual([[{ themes: [], langs: [] }]])
  expect(shiki.loadTheme).toHaveBeenLastCalledWith('nord')
  expect(shiki.loadLanguage).toHaveBeenLastCalledWith('cpp')

  await highlightCode('```python\nprint(1)\n```\n```brainfuck\n+\n```', 'markdown', 'gone')
  expect(shiki.loadLanguage).toHaveBeenLastCalledWith('markdown', 'python')
  expect(shiki.loadTheme).toHaveBeenLastCalledWith('dark-plus')
})

it('shows the code without colours when they can’t be fetched, and tries again', async () => {
  const highlightCode = await load()
  shiki.createHighlighter.mockRejectedValueOnce(new Error('offline'))
  const html = await highlightCode('if (a < b && c)\n  go();', 'cpp', 'nord', [2])
  expect(html).toContain('if (a &lt; b &amp;&amp; c)')
  expect(html).toContain('background-color:#1e1e1e;color:#d4d4d4')
  expect(html).toContain('data-line="2" data-highlighted=""')
  expect(await highlightCode('go();', 'cpp', 'nord')).toBe('<pre>coloured</pre>')
})
