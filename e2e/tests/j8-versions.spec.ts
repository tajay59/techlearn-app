// J-8: the versions of a tutorial: name one, compare two, go back to one. The
// cases are in docs/testing/cases/builder.md.
import { expectAccessible } from '../helpers/a11y.ts'
import { Builder } from '../helpers/builder.ts'
import { expect, test } from '../helpers/test.ts'
import { paragraph, savePage } from '../helpers/tutorials.ts'

test('TC-BLD-14 Name a version when saving', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(builder.blocks.first())
  await builder.fill('Write your content here…', 'Second version.')
  await builder.save()
  await builder.openVersions(2)
  test.fail(true, 'TPF-2: neither Save nor the list of versions can give a version a name')
  await expect(
    page.getByRole('textbox', { name: /(version|save).*name|name.*(version|save)/i }),
  ).toBeVisible({ timeout: 3_000 })
})

test('TC-BLD-19 Compare two versions', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [paragraph('changes', 'Before.'), paragraph('goes', 'To be deleted.')],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.add('Content', 'Callout')
  await builder.save()
  await builder.edit(builder.blocks.nth(0))
  await builder.fill('Write your content here…', 'After.')
  await builder.save()
  await builder.edit(builder.blocks.nth(1))
  await builder.drawer.getByTitle('Delete block').click()
  await expect(builder.blocks).toHaveCount(2)
  await builder.save()

  await builder.openVersions(4)
  await builder.versions.getByTitle('Compare two versions').click()
  await expect(builder.versions.getByText('Select two versions to compare')).toBeVisible()
  // Picked newest first: the comparison still goes from the older to the newer.
  await builder.versions.getByText('v4', { exact: true }).click()
  await builder.versions.getByText('v1', { exact: true }).click()
  await builder.versions.getByRole('button', { name: 'Compare', exact: true }).last().click()
  await expect(page.getByText('v1 → v4')).toBeVisible()
  for (const [count, what] of [
    ['+1', 'Added'],
    ['-1', 'Removed'],
    ['~1', 'Modified'],
  ])
    await expect(
      page.getByText(new RegExp(`^\\s*\\${count}\\s*${what}\\s*$`)).first(),
    ).toBeVisible()
  await expect(page.getByText('Added callout')).toBeVisible()
  await expect(page.getByText('Removed paragraph')).toBeVisible()
  await expect(page.getByText(/^Changed /)).toBeVisible()
  await expectAccessible(page, 'builder: compare versions')
})

test('TC-BLD-20 Restore an earlier version', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  await savePage(author.api, made.id, [paragraph('text', 'Second version.')])
  await savePage(author.api, made.id, [paragraph('other', 'Third version.')])
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await expect(builder.blocks).toContainText(['Third version.'])

  await builder.openVersions(3)
  // Look before going back.
  await builder.version(1).getByRole('button', { name: 'Preview' }).click()
  await expect(page.getByText('Snapshot — v1')).toBeVisible()
  await expect(page.getByText('First version.')).toBeVisible()
  await expectAccessible(page, 'builder: version preview')
  await page.reload()
  await builder.ready()
  await expect(builder.blocks).toContainText(['Third version.'])

  await builder.openVersions(3)
  await builder.version(1).getByRole('button', { name: 'Restore' }).click()
  await expect(builder.blocks).toContainText(['First version.'])
  await page.reload()
  await builder.ready()
  await expect(builder.blocks).toContainText(['First version.'])

  await builder.openVersions(4)
  await expect.poll(() => builder.listedVersions()).toEqual(['v4', 'v3', 'v2', 'v1'])
  await builder.version(1).getByRole('button', { name: 'Restore' }).click()
  test.fail(true, 'TPF-14: the list closes at once, and takes the message with it')
  await expect(page.getByText('Restored to v1')).toBeVisible({ timeout: 3_000 })
})
