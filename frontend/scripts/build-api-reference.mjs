// Writes the public API reference (docs/api/REFERENCE.md, section 6) from the
// contract in docs/api/ into dist/developers/api/, which nginx serves at
// /developers/api/. `npm run build` runs it after Vite:
//
//   node scripts/build-api-reference.mjs [contract folder] [output folder]
//
// Every page is a plain HTML file. Redoc draws the specifications in the
// browser from the YAML files beside the pages; it is copied from node_modules,
// so nothing comes from another site.
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { Marked } from 'marked'
import { parse, stringify } from 'yaml'

const BASE = '/developers/api/'
const REPO = 'https://github.com/tajay59/techlearn-app/blob/main/docs/'
const METHODS = ['get', 'put', 'post', 'delete', 'options', 'head', 'patch', 'trace']

const escapeHtml = text =>
  String(text).replace(
    /[&<>"']/g,
    c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )

/** The anchor GitHub gives a heading, so that links between the documents work here too. */
export const slug = heading =>
  heading
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s_-]/gu, '')
    .trim()
    .replace(/\s/g, '-')

/** Where a link written for the repository leads on the site. */
export function siteLink(href) {
  if (/^(https?:|mailto:|#|\/)/.test(href)) return href
  const [file, hash] = href.split('#')
  const anchor = hash ? `#${hash}` : ''
  if (file === 'README.md') return `${BASE}guide/${anchor}`
  if (file === 'CHANGELOG.md') return `${BASE}changelog/${anchor}`
  if (file === 'ENDPOINTS.md') return BASE
  if (file === 'events.asyncapi.yaml') return `${BASE}events/`
  const service = file.match(/^([a-z]+-svc)\.openapi\.yaml$/)
  if (service) return `${BASE}${service[1]}/`
  return REPO + path.posix.normalize(`api/${file}`) + anchor
}

// Links whose text is a file's name.
const LABELS = { 'README.md': 'the guide', 'events.asyncapi.yaml': 'the events page' }

// Paragraphs about how the files are made, not about the contract, and the
// numbers of internal findings and decisions.
function publicText(text) {
  return text
    .split(/\n{2,}/)
    .filter(p => !/^Built by `scripts\/api\//.test(p))
    .join('\n\n')
    .replace(/\n## Extensions\n[\s\S]*?(?=\n## |$)/, '\n')
    .replace(/\s+findings\s+\(`API-n`\),\s+decisions\s+\(`A-n`\)/, '')
    .replace(/\s*\((?:finding|decision|TAD)?\s*(?:API|DATA|RISK|TH|ADR|A|C|D)-\d+\)/g, '')
    .replace(
      /\[([^\]]+)\]\(([^)\s]+)\)/g,
      (_, label, href) => `[${LABELS[path.posix.basename(label)] ?? label}](${siteLink(href)})`,
    )
    .trimEnd()
}

function walk(node, visit) {
  if (Array.isArray(node)) node.forEach(child => walk(child, visit))
  else if (node && typeof node === 'object') {
    visit(node)
    Object.values(node).forEach(child => walk(child, visit))
  }
}

function cleanTexts(doc) {
  walk(doc, node => {
    for (const key of ['description', 'summary'])
      if (typeof node[key] === 'string') node[key] = publicText(node[key])
  })
}

const PEOPLE = { anyone: 'anyone, no sign-in needed', 'signed-in': 'anyone signed in' }

function accessLines(op) {
  const roles = (op['x-roles'] ?? []).map(role => PEOPLE[role] ?? role)
  const lines = []
  if (roles.length) lines.push(`**Who:** ${roles.join(', ')}.`)
  if (op['x-access']) lines.push(`**Rule:** ${op['x-access'].trim()}`)
  const limits = [op['x-rate-limit'] ?? []].flat()
  if (limits.length) lines.push(`**Limit:** ${limits.join('; ')}.`)
  return lines.map(line => `- ${line}`).join('\n')
}

/**
 * A service's specification as it is published: without what describes the code
 * (GD-3) and without the operations Kong doesn't route; roles, rules and limits
 * become part of each operation's description.
 */
export function publicOpenApi(source) {
  const doc = structuredClone(source)
  for (const [route, item] of Object.entries(doc.paths)) {
    for (const method of METHODS) {
      const op = item[method]
      if (!op) continue
      if (op['x-internal']) {
        delete item[method]
        continue
      }
      const access = accessLines(op)
      if (access) op.description = [access, op.description].filter(Boolean).join('\n\n')
    }
    if (!METHODS.some(method => item[method])) delete doc.paths[route]
  }
  doc.servers = doc.servers?.filter(server => !server.url.includes('localhost'))
  const used = new Set(operations(doc).flatMap(op => op.tags ?? []))
  if (doc.tags) doc.tags = doc.tags.filter(tag => used.has(tag.name))
  walk(doc, node => {
    for (const key of Object.keys(node)) if (key.startsWith('x-')) delete node[key]
  })
  cleanTexts(doc)
  return doc
}

/** The event contract as it is published: without the code behind each operation. */
export function publicAsyncApi(source) {
  const doc = structuredClone(source)
  walk(doc, node => {
    delete node['x-source']
  })
  if (doc.info.externalDocs)
    doc.info.externalDocs = {
      description: 'Conventions and change policy',
      url: `https://tutorials.yanacreations.com${BASE}guide/`,
    }
  cleanTexts(doc)
  return doc
}

export function operations(doc) {
  return Object.values(doc.paths).flatMap(item =>
    METHODS.filter(method => item[method]).map(method => item[method]),
  )
}

// The parts of README.md that a client needs; the others are about these files.
const GUIDE = [
  'Conventions',
  'Errors',
  'Authentication and roles',
  'Rate limits',
  'Services',
  'Change policy',
]

/** The guide: README.md's sections for clients, with their numbers, so links to them work. */
export function guideText(readme) {
  // notif-svc has no public operation, so no page either.
  const sections = readme.replace(/^\| notif-svc \|.*\n/m, '').split(/^(?=## )/m)
  return GUIDE.map(title => {
    const section = sections.find(s => new RegExp(`^## \\d+\\. ${title}\\n`).test(s))
    if (!section) throw new Error(`docs/api/README.md has no section "${title}"`)
    // Section 11 is about the way to 1.0.0, and isn't part of the guide.
    return section.replace(/ Section 11 lists [^\n]*/, '').trim()
  }).join('\n\n')
}

/** The contract's changelog, without what isn't released: the site shows what is deployed (GD-5). */
export const changelogText = text =>
  text.replace(/^# .*\n/, '').replace(/^## \[Unreleased\]\n[\s\S]*?(?=^## )/m, '')

export function markdown(text) {
  const contents = []
  const marked = new Marked({
    renderer: {
      heading({ tokens, depth, text: raw }) {
        const id = slug(raw)
        const html = this.parser.parseInline(tokens)
        if (depth === 2) contents.push({ id, html })
        return `<h${depth} id="${id}">${html}</h${depth}>\n`
      },
      link({ href, tokens }) {
        const label = this.parser.parseInline(tokens)
        return `<a href="${escapeHtml(siteLink(href))}">${LABELS[label] ?? label}</a>`
      },
      table(token) {
        const cells = (row, tag) =>
          `<tr>${row.map(c => `<${tag}>${this.parser.parseInline(c.tokens)}</${tag}>`).join('')}</tr>`
        const head = token.header.some(c => c.text)
          ? `<thead>${cells(token.header, 'th')}</thead>`
          : ''
        const body = token.rows.map(row => cells(row, 'td')).join('\n')
        return `<div class="scroll" tabindex="0"><table>${head}<tbody>${body}</tbody></table></div>\n`
      },
    },
  })
  return { html: marked.parse(text), contents }
}

function page({ title, current, version, main, scripts = '', wide = false }) {
  const links = [
    ['', 'Overview'],
    ['guide/', 'Guide'],
    ['events/', 'Events'],
    ['changelog/', 'Changelog'],
  ]
  const nav = links
    .map(([href, label]) => {
      const here = href === current ? ' aria-current="page"' : ''
      return `<a href="${BASE}${href}"${here}>${label}</a>`
    })
    .join('\n        ')
  return `<!doctype html>
<html lang="en" class="light">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>${escapeHtml(title)} | TechLearn API</title>
    <link rel="stylesheet" href="${BASE}assets/reference.css" />
  </head>
  <body>
    <a class="skip" href="#main">Skip to content</a>
    <header class="bar">
      <a class="home" href="/">techlearn</a>
      <nav aria-label="API reference">
        ${nav}
      </nav>
      <span class="version">Contract ${escapeHtml(version)}</span>
    </header>
    <main id="main"${wide ? ' class="wide"' : ''}>
${main}
    </main>
${scripts}  </body>
</html>
`
}

const specPage = ({ title, current, version, file, count }) =>
  page({
    title,
    current,
    version,
    wide: true,
    main: `      <div class="spec-head">
        <p>${escapeHtml(title)}: ${escapeHtml(count)} <a href="${BASE}${file}" download>Download ${escapeHtml(file)}</a></p>
      </div>
      <div id="reference" data-spec="${BASE}${file}">
        <p class="note">Loading the reference. Without JavaScript, use the file above.</p>
      </div>`,
    scripts: `    <script type="module" src="${BASE}assets/reference.js"></script>\n`,
  })

/**
 * Redoc's script without the addresses it would load a logo and icons from and
 * report its use to. nginx's policy for these pages refuses them too; this way
 * the browser doesn't even try.
 */
export function withoutOutsideAddresses(script) {
  const clean = script.replace(
    /https:\/\/(?:cdn\.redoc\.ly|cdn\.redocly\.com|otel\.cloud\.redocly\.com)[^`'"]*/g,
    'data:,',
  )
  if (clean === script)
    throw new Error('Redoc no longer has the addresses this replaces: see what it loads now')
  return clean
}

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

export function buildReference(from, to) {
  const read = file => fs.readFileSync(path.join(from, file), 'utf8')
  const write = (file, text) => {
    const target = path.join(to, file)
    fs.mkdirSync(path.dirname(target), { recursive: true })
    fs.writeFileSync(target, text)
  }
  fs.rmSync(to, { recursive: true, force: true })

  const events = publicAsyncApi(parse(read('events.asyncapi.yaml')))
  const version = events.info.version
  const services = []
  for (const file of fs.readdirSync(from).filter(f => f.endsWith('.openapi.yaml'))) {
    const doc = publicOpenApi(parse(read(file)))
    if (doc.info.version !== version)
      throw new Error(`${file} is contract ${doc.info.version}, the events are ${version}`)
    const count = operations(doc).length
    if (!count) continue // notif-svc: nothing but its internal health check
    const name = file.replace('.openapi.yaml', '')
    const title = doc.info.title.replace(/^TechLearn (.*) API$/, '$1')
    services.push({ name, title, count, about: doc.info.description.split('\n\n')[0] })
    write(file, stringify(doc, { lineWidth: 0 }))
    write(
      `${name}/index.html`,
      specPage({
        title,
        current: `${name}/`,
        version,
        file,
        count: `${plural(count, 'operation')}.`,
      }),
    )
  }
  write('events.asyncapi.yaml', stringify(events, { lineWidth: 0 }))
  write(
    'events/index.html',
    specPage({
      title: 'Events and real-time',
      current: 'events/',
      version,
      file: 'events.asyncapi.yaml',
      count: `${plural(Object.keys(events.channels).length, 'channel')}.`,
    }),
  )

  const text = (file, title, source) => {
    const { html, contents } = markdown(source)
    const toc = contents
      .map(({ id, html: label }) => `<li><a href="#${id}">${label}</a></li>`)
      .join('\n          ')
    write(
      `${file}/index.html`,
      page({
        title,
        current: `${file}/`,
        version,
        main: `      <h1>${title}</h1>
      <nav class="toc" aria-label="On this page">
        <ul>
          ${toc}
        </ul>
      </nav>
${html}`,
      }),
    )
  }
  text('guide', 'Guide', guideText(read('README.md')))
  text('changelog', 'Changelog', changelogText(read('CHANGELOG.md')))

  const rows = services
    .map(
      s => `          <li>
            <a href="${BASE}${s.name}/">${escapeHtml(s.title)}</a> <span>${plural(s.count, 'operation')}</span>
            ${markdown(s.about).html.trim()}
          </li>`,
    )
    .join('\n')
  write(
    'index.html',
    page({
      title: 'API reference',
      current: '',
      version,
      main: `      <h1>TechLearn API</h1>
      <p>
        Everything TechLearn accepts and sends: the HTTP API of each service, and the events and live
        connections. Read the <a href="${BASE}guide/">guide</a> first: signing in, errors, paging and limits
        are the same everywhere.
      </p>
      <h2>HTTP API</h2>
      <ul class="services">
${rows}
      </ul>
      <h2>Events and real time</h2>
      <p>
        <a href="${BASE}events/">Kafka events, WebSockets, the video progress stream and MQTT</a>.
      </p>
      <h2>What may change</h2>
      <p>
        The <a href="${BASE}guide/#10-change-policy">change policy</a> says what a client may rely on, and the
        <a href="${BASE}changelog/">changelog</a> what changed. These pages describe contract ${escapeHtml(version)}.
      </p>`,
    }),
  )

  const here = path.dirname(fileURLToPath(import.meta.url))
  const redoc = path.dirname(createRequire(import.meta.url).resolve('redoc/package.json'))
  fs.cpSync(path.join(here, 'api-reference'), path.join(to, 'assets'), { recursive: true })
  write(
    'assets/redoc.standalone.js',
    withoutOutsideAddresses(
      fs.readFileSync(path.join(redoc, 'bundles/redoc.standalone.js'), 'utf8'),
    ),
  )
  fs.copyFileSync(path.join(redoc, 'LICENSE'), path.join(to, 'assets/redoc-licence.txt'))
  return { version, services }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
  const from = process.argv[2] ?? process.env.API_DOCS_DIR ?? path.join(root, '../docs/api')
  const to = process.argv[3] ?? path.join(root, 'dist/developers/api')
  const { version, services } = buildReference(from, to)
  console.log(`API reference: contract ${version}, ${services.length} services, in ${to}`)
}
