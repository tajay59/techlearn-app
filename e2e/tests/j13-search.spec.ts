// J-13: find a tutorial by its words, its text and its filters. The cases are
// in docs/testing/cases/reading.md.
import { expectAccessible } from '../helpers/a11y.ts'
import { unique } from '../helpers/env.ts'
import { expect, test, type Page } from '../helpers/test.ts'
import { expectSearch, paragraph, takeTo, type Block } from '../helpers/tutorials.ts'

/** A word that no other tutorial has. */
const word = (kind: string) => `${kind}${unique()}`

/** The titles in the result list, in any order. */
const results = (page: Page) => page.getByRole('link').getByRole('heading', { level: 2 })

test('TC-READ-08 Search by words in the title, description and tags @phone', async ({
  page,
  admin,
  isMobile,
  newPerson,
  newTutorial,
}) => {
  const { api } = await newPerson('author')
  const [inTitle, inDescription, inTags] = ['title', 'about', 'tag'].map(word)
  const found = await newTutorial(api, { name: `Found ${inTitle}` })
  const draft = await newTutorial(api, { name: `Hidden ${inTitle}` })
  for (const { id } of [found, draft])
    await api.put(`/tutorials/${id}`, {
      description: `It explains ${inDescription}.`,
      tags: [inTags],
    })
  await takeTo(api, admin, found.id, 'published')

  for (const words of [inDescription, inTags]) {
    await expectSearch(page, words, found.title, true)
    await expect(results(page)).toHaveText([found.title])
  }
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeAttached()
  // A phone has a button instead of the keys.
  if (isMobile) await page.getByRole('button', { name: 'Search', exact: true }).click()
  else await page.keyboard.press('ControlOrMeta+k')
  const box = page.getByRole('searchbox', { name: /^Search tutorials/ })
  await expect(box).toBeFocused()
  await box.fill(inTitle)
  await box.press('Enter')
  await expect(page).toHaveURL(`/search?q=${inTitle}`)
  await expect(results(page)).toHaveText([found.title])
  await expectAccessible(page, 'search')
  await page.getByRole('link', { name: found.title }).click()
  await expect(page).toHaveURL(`/tutorial/${found.slug}`)
  await expect(page.getByRole('heading', { level: 1, name: found.title })).toBeVisible()
})

test('TC-READ-09 Search finds text inside the tutorial', async ({
  page,
  newPerson,
  newTutorial,
}) => {
  const words = {
    paragraph: word('para'),
    callout: word('call'),
    note: word('note'),
    table: word('cell'),
    tab: word('tab'),
    accordion: word('fold'),
  }
  const inside = (id: string, text: string): Block => paragraph(id, `Inside: ${text}.`)
  const { api } = await newPerson('author')
  const made = await newTutorial(api, {
    status: 'published',
    blocks: [
      paragraph('text', `In a paragraph: ${words.paragraph}.`),
      {
        id: 'callout',
        type: 'callout',
        props: { variant: 'tip', header: 'Tip', body: `Mind the ${words.callout}.` },
      },
      {
        id: 'note',
        type: 'note',
        props: { variant: 'tip', badge: 'TIP', body: `See ${words.note}.` },
      },
      {
        id: 'table',
        type: 'table',
        props: { columns: [{ key: 'a', label: 'A' }], rows: [{ a: words.table }] },
      },
      {
        id: 'tabs',
        type: 'tabs',
        props: { tabs: [{ id: 't1', label: 'One', blockIds: ['in-tab'] }] },
        children: [inside('in-tab', words.tab)],
      },
      {
        id: 'folds',
        type: 'accordion',
        props: { items: [{ id: 'i1', title: 'One', blockIds: ['in-fold'] }] },
        children: [inside('in-fold', words.accordion)],
      },
    ],
  })
  await expectSearch(page, words.paragraph, made.title, true)
  test.fail(true, 'READ-4: the text of callouts, notes, tables, tabs and accordions isn’t found')
  for (const text of [words.callout, words.note, words.table, words.tab, words.accordion]) {
    await page.goto(`/search?q=${text}`)
    await expect(results(page)).toHaveText([made.title], { timeout: 5_000 })
  }
})

test('TC-READ-10 Filter by category, difficulty and tags, and share the search @phone', async ({
  page,
  admin,
  openAs,
  newPerson,
  newTutorial,
}) => {
  const { api } = await newPerson('author')
  const shared = word('filter')
  const make = async (name: string, category: string, difficulty: string, tags: string[]) => {
    const made = await newTutorial(api, { name })
    await api.put(`/tutorials/${made.id}`, {
      category,
      tags,
      metadata: { difficulty },
      description: `One of four for ${shared}.`,
    })
    return made
  }
  const four = [
    await make('All three', 'Seed electronics', 'beginner', ['seed']),
    await make('No tag', 'Seed electronics', 'beginner', []),
    await make('Too hard', 'Seed electronics', 'advanced', ['seed']),
    await make('Elsewhere', 'Seed networking', 'beginner', ['seed']),
  ]
  for (const { id } of four) await takeTo(api, admin, id, 'published')
  const shows = async (where: Page, ...titles: string[]) => {
    await expect(results(where)).toHaveCount(titles.length)
    expect((await results(where).allInnerTexts()).sort()).toEqual([...titles].sort())
  }
  const [all, noTag, hard, elsewhere] = four.map(t => t.title)

  await page.goto(`/search?q=${shared}`)
  await shows(page, all, noTag, hard, elsewhere)
  await page.getByRole('button', { name: 'Seed electronics', exact: true }).click()
  await shows(page, all, noTag, hard)
  await page.getByRole('button', { name: 'beginner', exact: true }).click()
  await shows(page, all, noTag)
  await page.getByRole('button', { name: '#seed', exact: true }).click()
  await shows(page, all)

  const other = await openAs()
  await other.goto(page.url())
  await shows(other, all)
  await other.getByRole('button', { name: 'Clear', exact: true }).click()
  await expect(other.getByText('Enter a search term or pick a filter above')).toBeVisible()
  await expect(results(other)).toHaveCount(0)
  await expect(other).toHaveURL('/search')
})

test('TC-READ-11 Search with nothing to match @phone', async ({ page }) => {
  await page.goto('/search')
  await expect(page.getByText('Enter a search term or pick a filter above')).toBeVisible()
  await expect(results(page)).toHaveCount(0)
  await page.getByRole('textbox', { name: 'Search tutorials' }).fill(word('nothing'))
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  await expect(page.getByText('No results')).toBeVisible()
  await expect(page.getByText('No tutorials found')).toBeVisible()
  await expectAccessible(page, 'search: nothing found')
})
