// @vitest-environment jsdom
// jsdom: happy-dom drops the <svg> element when DOMPurify parses it.
import { describe, expect, it } from 'vitest'
import { cleanDiagramSvg } from './diagramSvg'

const XLINK = 'http://www.w3.org/1999/xlink'

function svg(body: string): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="${XLINK}" id="d"><style>#d .node{fill:#eee}</style>${body}</svg>`
}

function parse(html: string | null): HTMLElement {
  const box = document.createElement('div')
  box.innerHTML = html ?? ''
  return box
}

describe('cleanDiagramSvg', () => {
  it('keeps the drawing: shapes, text, markers and the diagram\'s own style', () => {
    const out = parse(cleanDiagramSvg(svg(
      '<defs><marker id="arrow"><path d="M0,0 L10,5"/></marker></defs>'
      + '<g class="node"><rect width="10" height="10"/><text>Sensor</text></g>'
      + '<path d="M0,0 L1,1" marker-end="url(#arrow)"/>',
    )))
    expect(out.querySelector('style')?.textContent).toContain('fill:#eee')
    expect(out.querySelector('marker#arrow')).not.toBeNull()
    expect(out.querySelector('text')?.textContent).toBe('Sensor')
    expect(out.querySelector('path[marker-end]')?.getAttribute('marker-end')).toBe('url(#arrow)')
  })

  it.each([
    ['http://evil.example/a.exe'],
    ['javascript:alert(1)'],
    ['data:text/html,hi'],
    ['//evil.example/x'],
    ['java\tscript:alert(1)'],
  ])('drops the link address %s', (href) => {
    const out = parse(cleanDiagramSvg(svg(`<a href="${href}"><text>go</text></a>`)))
    const a = out.querySelector('a')
    expect(a?.getAttribute('href') ?? null).toBeNull()
    expect(out.querySelector('text')?.textContent).toBe('go')
  })

  it('drops an unsafe xlink:href', () => {
    const out = parse(cleanDiagramSvg(svg(`<a xlink:href="http://evil.example/b"><text>go</text></a>`)))
    const a = out.querySelector('a')!
    expect(a.getAttributeNS(XLINK, 'href')).toBeNull()
    expect(a.getAttribute('xlink:href')).toBeNull()
  })

  it.each([
    ['https://example.com/ok'],
    ['/learn'],
    ['#step-2'],
  ])('keeps the link address %s', (href) => {
    const out = parse(cleanDiagramSvg(svg(`<a href="${href}"><text>go</text></a>`)))
    expect(out.querySelector('a')?.getAttribute('href')).toBe(href)
  })

  it('opens links in the same tab, so they can\'t reach back into this page', () => {
    const out = parse(cleanDiagramSvg(svg('<a href="https://example.com" target="_blank"><text>go</text></a>')))
    expect(out.querySelector('a')?.getAttribute('target')).toBeNull()
  })

  it('removes images, HTML in foreignObject, scripts and event handlers', () => {
    const out = parse(cleanDiagramSvg(svg(
      '<image href="https://tracker.example/p.png"/>'
      + '<foreignObject><div><img src="https://tracker.example/q.png"></div></foreignObject>'
      + '<script>window.__x=1</script>'
      + '<rect onclick="window.__y=1" onload="window.__z=1"/>',
    )))
    expect(out.querySelector('image, img, foreignObject, script')).toBeNull()
    const rect = out.querySelector('rect')!
    expect(rect.getAttribute('onclick')).toBeNull()
    expect(rect.getAttribute('onload')).toBeNull()
  })

  it('leaves Markdown\'s sanitising alone', async () => {
    cleanDiagramSvg(svg('<a href="http://evil.example"><text>go</text></a>'))
    const { renderInlineMarkdown } = await import('./markdown')
    // Markdown has its own rules; this instance's link hook must not run there.
    expect(renderInlineMarkdown('[x](http://example.com/plain)')).toContain('href="http://example.com/plain"')
  })
})
