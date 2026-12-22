// Writes src/assets/tutorial-fonts/<family>.css and public/tutorial-fonts-licences.txt
// from the @fontsource packages, for the fonts authors can choose
// (FAMILIES in src/utils/tutorialFonts.ts). Run it after changing that list or
// updating the packages, and commit what it writes:
//
//   npm run tutorial-fonts
//
// Each stylesheet has the family's weights in Latin and Latin Extended (design
// brief DD-4), each with its unicode-range, so a page downloads only the files
// for the characters it shows. Only woff2: every browser TechLearn supports
// reads it, and leaving out the woff copies halves the files the build ships.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
const source = fs.readFileSync(path.join(root, 'src/utils/tutorialFonts.ts'), 'utf8')
const list = source.slice(
  source.indexOf('const FAMILIES'),
  source.indexOf('\n}\n', source.indexOf('const FAMILIES')),
)
const families = [...list.matchAll(/^\s+'?([A-Za-z0-9 ]+?)'?: '([^']*)',$/gm)].map(
  ([, name, axes]) => ({ name, axes }),
)
if (families.length < 10)
  throw new Error(`found only ${families.length} families in tutorialFonts.ts`)

const slug = name => name.toLowerCase().replace(/ /g, '-')

const outDir = path.join(root, 'src/assets/tutorial-fonts')
fs.rmSync(outDir, { recursive: true, force: true })
fs.mkdirSync(outDir, { recursive: true })

const licences = [
  'The fonts authors can choose for a tutorial, from the @fontsource packages.',
  'TechLearn serves them itself; src/assets/tutorial-fonts/ has the stylesheets.',
  '',
]
for (const { name, axes } of families) {
  const pkg = path.join(root, 'node_modules/@fontsource', slug(name))
  const meta = JSON.parse(fs.readFileSync(path.join(pkg, 'metadata.json'), 'utf8'))
  if (meta.family !== name)
    throw new Error(`@fontsource/${slug(name)} is "${meta.family}", not "${name}"`)
  const weights = axes ? axes.replace('wght@', '').split(';') : [String(meta.weights[0])]
  const css = weights.flatMap(w => {
    const file = path.join(pkg, `${w}.css`)
    const faces = fs
      .readFileSync(file, 'utf8')
      .split(/(?=\/\* )/)
      .filter(face => new RegExp(`-latin(-ext)?-${w}-normal\\.woff2\\)`).test(face))
      .map(face =>
        face
          .replace(/, url\(\.\/files\/[^)]+\.woff\) format\('woff'\)/g, '')
          .replaceAll('url(./files/', `url(@fontsource/${slug(name)}/files/`)
          .trim(),
      )
    if (
      !faces.some(f => f.includes(`-latin-${w}-normal`)) ||
      faces.some(f => /\.woff\)/.test(f) || !f.includes('unicode-range'))
    )
      throw new Error(`unexpected CSS in ${file}`)
    return faces
  })
  fs.writeFileSync(
    path.join(outDir, `${slug(name)}.css`),
    `/* ${name} ${weights.join(', ')}: written by scripts/tutorial-fonts.mjs from @fontsource/${slug(name)} ${JSON.parse(fs.readFileSync(path.join(pkg, 'package.json'), 'utf8')).version}. Don't edit. */\n${css.join('\n')}\n`,
  )
  licences.push(
    '='.repeat(78),
    name,
    '='.repeat(78),
    fs.readFileSync(path.join(pkg, 'LICENSE'), 'utf8').trim(),
    '',
  )
}
fs.writeFileSync(path.join(root, 'public/tutorial-fonts-licences.txt'), licences.join('\n'))
console.log(`wrote ${families.length} stylesheets and the licences`)
