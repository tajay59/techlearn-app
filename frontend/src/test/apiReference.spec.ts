// The public API reference (scripts/build-api-reference.mjs), made from the
// contract in docs/api/ as it is in this repository.
// @vitest-environment node
/// <reference types="node" />
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { parse } from 'yaml'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
// @ts-expect-error a plain script, without types
import * as reference from '../../scripts/build-api-reference.mjs'

const contract = path.resolve('../docs/api')
const out = fs.mkdtempSync(path.join(os.tmpdir(), 'api-reference-'))
const read = (file: string) => fs.readFileSync(path.join(out, file), 'utf8')

beforeAll(() => reference.buildReference(contract, out))
afterAll(() => fs.rmSync(out, { recursive: true, force: true }))

const files = (dir = out): string[] =>
  fs
    .readdirSync(dir, { withFileTypes: true })
    .flatMap(e => (e.isDirectory() ? files(path.join(dir, e.name)) : [path.join(dir, e.name)]))

describe('the API reference', () => {
  it('has a page for every service that has public operations', () => {
    const services = fs
      .readdirSync(contract)
      .filter(f => f.endsWith('.openapi.yaml') && f !== 'notif-svc.openapi.yaml')
      .map(f => f.replace('.openapi.yaml', ''))
    expect(services).toHaveLength(8)
    for (const name of services) {
      expect(read(`${name}/index.html`)).toContain(
        `data-spec="/developers/api/${name}.openapi.yaml"`,
      )
      expect(read('index.html')).toContain(`href="/developers/api/${name}/"`)
    }
    expect(files().some(f => f.includes('notif-svc'))).toBe(false)
  })

  it('leaves out what describes the code, and the internal health checks', () => {
    for (const file of files().filter(f => f.endsWith('.yaml'))) {
      const text = fs.readFileSync(file, 'utf8')
      expect(text, file).not.toMatch(/x-(source|kong-route|internal|roles)|services\/\w+-svc\//)
      expect(text, file).not.toMatch(/\((finding )?(API|DATA|RISK)-\d+/)
    }
    expect(read('auth-svc.openapi.yaml')).not.toContain('localhost')
    expect(parse(read('auth-svc.openapi.yaml')).paths).not.toHaveProperty('/api/v1/health')
  })

  it('names no field that it leaves out', () => {
    for (const file of files().filter(f => /\.(yaml|html)$/.test(f)))
      expect(fs.readFileSync(file, 'utf8'), file).not.toMatch(
        /x-(source|kong-route|internal|roles|access|rate-limit)\b/,
      )
  })

  it('sends readers to the per-route table, which is on GitHub', () => {
    expect(read('guide/index.html')).toMatch(/blob\/main\/docs\/api\/ENDPOINTS\.md"/)
  })

  it('has a skip link that Redoc does not take for a page of its own', () => {
    // The script moves the focus to <main>, which has to be able to take it.
    for (const name of ['auth-svc', 'events'])
      expect(read(`${name}/index.html`)).toContain('<main id="main" class="wide" tabindex="-1">')
    expect(read('assets/reference.js')).toMatch(/\.skip[\s\S]*preventDefault[\s\S]*import\(/)
  })

  it('says who may use an operation, and its limits', () => {
    const { description } = parse(read('auth-svc.openapi.yaml')).paths['/api/v1/auth/login'].post
    expect(description).toContain('**Who:** anyone, no sign-in needed.')
    expect(description).toMatch(/\*\*Limit:\*\* 10 a minute per client IP/)
  })

  it('has no link that leads nowhere', () => {
    const pages = files().filter(f => f.endsWith('.html'))
    const broken: string[] = []
    for (const file of pages) {
      const html = fs.readFileSync(file, 'utf8')
      for (const [, href] of html.matchAll(/(?:href|src|data-spec)="([^"]*)"/g)) {
        const [target, hash] = href.split('#')
        if (/^https?:/.test(target) || target === '/') continue
        const local = target.replace(/^\/developers\/api\//, '').replace(/(^|\/)$/, '$1index.html')
        const to = target ? path.join(out, local) : file
        if (!fs.existsSync(to) || (hash && !fs.readFileSync(to, 'utf8').includes(`id="${hash}"`)))
          broken.push(`${path.relative(out, file)}: ${href}`)
      }
      for (const [, doc] of html.matchAll(/techlearn-app\/blob\/main\/(docs\/[^"#]+)/g))
        if (!fs.existsSync(path.resolve(contract, '../..', doc))) broken.push(doc)
    }
    expect(broken).toEqual([])
  })

  it('names one contract version, and only what is released', () => {
    const { version } = parse(read('events.asyncapi.yaml')).info
    for (const file of files().filter(f => f.endsWith('.html')))
      expect(fs.readFileSync(file, 'utf8'), file).toContain(`Contract ${version}`)
    expect(read('changelog/index.html')).not.toContain('Unreleased')
  })

  it('takes the addresses of other sites out of Redoc', () => {
    const script = read('assets/redoc.standalone.js')
    expect(script).not.toMatch(/cdn\.redoc|otel\.cloud/)
    expect(() => reference.withoutOutsideAddresses('nothing to replace')).toThrow(/Redoc/)
  })
})
