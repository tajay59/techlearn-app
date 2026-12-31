// J-14: live data, from the broker an admin adds to the reading on a reader's
// page. The cases are in docs/testing/cases/live-data.md.
import { expectAccessible } from '../helpers/a11y.ts'
import { Builder } from '../helpers/builder.ts'
import { unique } from '../helpers/env.ts'
import { listenTo, livePage, seedBroker, Sensor, TEST_BROKER } from '../helpers/live.ts'
import { block, openTutorial } from '../helpers/reading.ts'
import { expect, test as base, type Page } from '../helpers/test.ts'
import { takeTo, type Tutorial } from '../helpers/tutorials.ts'
import type { Locator } from '@playwright/test'

interface Live extends Tutorial {
  topic: string
}

const test = base.extend<{
  sensor: Sensor
  broker: string
  /** Admin › MQTT, as an admin of this test's own. */
  bridges: () => Promise<Page>
  /** A bridge to the test broker, removed after the test. */
  ownBridge: (settings?: Record<string, unknown>) => Promise<{ id: string; name: string }>
  /** Remove the bridges with this name after the test. */
  removeLater: (name: string) => void
  /** A tutorial with a live value and a chart, on a topic of its own. */
  live: (status?: 'draft' | 'published', broker?: string) => Promise<Live>
}>({
  sensor: async ({}, use) => {
    const sensor = await Sensor.connect()
    await use(sensor)
    await sensor.close()
  },
  broker: async ({ admin }, use) => use(await seedBroker(admin)),
  bridges: async ({ newPerson, openAs }, use) => {
    await use(async () => {
      const page = await openAs((await newPerson('admin')).session)
      await page.goto('/admin/mqtt')
      await expect(page.getByRole('heading', { level: 1 })).toContainText('MQTT brokers')
      await expect(page.getByRole('heading', { name: 'Topic browser' })).toBeVisible()
      return page
    })
  },
  removeLater: async ({ admin }, use) => {
    const names: string[] = []
    await use(name => void names.push(name))
    if (!names.length) return
    const { data } = await admin.get<{ data: { id: string; name: string }[] }>(
      '/mqtt/brokers?per_page=100',
    )
    for (const { id } of data.filter(b => names.includes(b.name)))
      await admin.delete(`/mqtt/brokers/${id}`)
  },
  ownBridge: async ({ admin, removeLater }, use) => {
    await use(async (settings = {}) => {
      const name = `Test bridge ${unique()}`
      removeLater(name)
      const { id } = await admin.post('/mqtt/brokers', { ...TEST_BROKER, ...settings, name })
      return { id, name }
    })
  },
  live: async ({ broker, newPerson, newTutorial }, use) => {
    const { api } = await newPerson('author')
    await use(async (status = 'published', on = broker) => {
      const topic = `techlearn/test/${unique()}`
      const blocks = livePage(on, topic)
      return { ...(await newTutorial(api, { name: 'Live', blocks, status })), topic }
    })
  },
})

/** A bridge's row in the list. */
const bridge = (page: Page, name: string): Locator =>
  page.getByRole('row').filter({ hasText: name })

const CONNECTED = /(?<!DIS)CONNECTED/

/** The state in a bridge's row. The page asks again now and then; a person who
 *  doesn't wait for that reloads it. */
async function expectState(page: Page, name: string, state: RegExp, timeout: number) {
  await expect(async () => {
    await page.reload()
    await expect(bridge(page, name)).toBeVisible()
    await expect(bridge(page, name)).toContainText(state, { timeout: 2_000 })
  }).toPass({ timeout })
}

test('TC-LIVE-01 Add a broker and test the connection', async ({ bridges, live, removeLater }) => {
  const page = await bridges()
  await expectAccessible(page, 'admin mqtt')
  const name = `Test bridge ${unique()}`
  removeLater(name)
  await page.getByRole('button', { name: 'Add bridge' }).click()
  await page.getByLabel('Bridge name').fill(name)
  await page.getByLabel('Broker URL').fill(TEST_BROKER.url)
  await page.getByLabel(/^Username/).fill(TEST_BROKER.username)
  await page.getByLabel(/^Password/).fill(TEST_BROKER.password)
  await page.getByLabel('Default QoS').selectOption('1 — At least once')
  await expectAccessible(page, 'admin mqtt: add')
  const answered = page.waitForResponse(
    r => r.url().endsWith('/mqtt/brokers') && r.request().method() === 'POST',
  )
  await page.getByRole('button', { name: 'Add bridge' }).last().click()
  await expect(page.getByText('Bridge added')).toBeVisible()
  await expect(bridge(page, name)).toContainText(TEST_BROKER.url)

  await bridge(page, name).getByTitle('Edit').click()
  await expect(page.getByRole('checkbox', { name: 'Active' })).toBeChecked()
  await page.getByRole('button', { name: 'Test connection' }).click()
  await expect(page.getByText('Connection successful')).toBeVisible()
  await page.getByRole('button', { name: 'Cancel' }).click()

  // TechLearn connects once a tutorial uses a topic of the broker.
  const { id } = await (await answered).json()
  await live('draft', id)
  await expectState(page, name, CONNECTED, 45_000)
})

test('TC-LIVE-02 A wrong password or address', async ({ bridges, ownBridge }) => {
  const made = [
    [await ownBridge({ password: 'not the password' }), /not authori[sz]ed|password|refused/i],
    [await ownBridge({ url: 'mqtt://test-broker:1999' }), /refused|can.t|could ?n.t|timed? ?out/i],
  ] as const
  const page = await bridges()
  for (const [{ name }, reason] of made) {
    await bridge(page, name).getByTitle('Edit').click()
    await page.getByRole('button', { name: 'Test connection' }).click()
    await expect(page.getByText(reason).last()).toBeVisible({ timeout: 7_000 })
    await expect(page.getByText('Connection successful')).toHaveCount(0)
    await page.getByRole('button', { name: 'Cancel' }).click()
  }
})

test('TC-LIVE-03 Broker passwords are never shown again', async ({
  bridges,
  ownBridge,
  newPerson,
}) => {
  const { name } = await ownBridge({ qos_default: 2, reconnect_delay_ms: 7000 })
  const page = await bridges()
  await bridge(page, name).getByTitle('Edit').click()
  await expect(page.getByText('New password (leave blank to keep)')).toBeVisible()
  await expect(page.locator('input[type="password"]')).toHaveValue('')
  // The rest is as it was saved, and an emptied user name is taken away.
  const user = page.getByLabel(/^Username/)
  await expect(user).toHaveValue(TEST_BROKER.username)
  await expect(page.getByLabel('Default QoS')).toHaveValue('2')
  await expect(page.getByLabel(/^Reconnect delay/)).toHaveValue('7000')
  await user.fill('')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByText('Bridge updated')).toBeVisible()
  await bridge(page, name).getByTitle('Edit').click()
  await expect(page.getByLabel('Default QoS')).toHaveValue('2')
  await expect(user).toHaveValue('')
  for (const role of ['admin', 'author', 'student'] as const) {
    const { api } = await newPerson(role)
    const { data } = await api.get<{ data: object[] }>('/mqtt/brokers?per_page=100')
    expect(data.length).toBeGreaterThan(1)
    expect(JSON.stringify(data)).not.toMatch(/password|gAAAA/i)
  }
})

test('TC-LIVE-04 Change a broker’s settings @main', async ({
  admin,
  bridges,
  live,
  ownBridge,
  page: reader,
  sensor,
}) => {
  test.slow()
  const { id, name } = await ownBridge()
  const made = await live('published', id)
  await sensor.sendUntilHeard(admin, made.topic, '20.1')
  await openTutorial(reader, made)
  await expect(block(reader, 'value')).toContainText('20.1')
  const page = await bridges()
  await expectState(page, name, CONNECTED, 45_000)
  await bridge(page, name).getByTitle('Edit').click()
  await page.locator('input[type="password"]').fill('not the password')
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByText('Bridge updated')).toBeVisible()
  test.fail(true, 'API-18: the open connection goes on with the old settings')
  await expectState(page, name, /DISCONNECTED|RECONNECTING/, 20_000)
  await sensor.send(made.topic, '99.9')
  await expect(block(reader, 'value')).not.toContainText('99.9')
})

test('TC-LIVE-05 Place a chart, value, gauge and sensor feed', async ({
  admin,
  broker,
  newPerson,
  newTutorial,
  openAs,
  page: reader,
  sensor,
}) => {
  test.slow()
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const { drawer } = builder
  const topic = `techlearn/test/${unique()}`
  for (const [name, topicBox, key] of [
    ['MQTT Value', 'sensors/temperature', 'temperature'],
    ['MQTT Chart', 'sensors/temperature', 'temperature'],
    ['MQTT Gauge', 'sensors/speed', 'speed'],
    ['Sensor Feed', 'sensors/+/data', 'value'],
  ] as const) {
    await builder.edit(await builder.add('MQTT / Telemetry', name))
    await drawer.getByPlaceholder('broker-uuid').fill(broker)
    await drawer.getByPlaceholder(topicBox).first().fill(topic)
    if (name === 'Sensor Feed')
      await drawer.getByRole('button', { name: 'Add', exact: true }).click()
    await drawer.getByPlaceholder(key, { exact: true }).fill('celsius')
  }
  await expectAccessible(page, 'builder: live data')
  await builder.save()
  await sensor.sendUntilHeard(admin, topic, '{"celsius": 23.4}')
  /** Every block shows the value; the gauge, a drawing, tells it to a screen reader. */
  const shows = async (blocks: Locator) => {
    await expect(blocks).toHaveCount(4)
    for (const n of [0, 1, 3]) {
      await blocks.nth(n).scrollIntoViewIfNeeded()
      await expect(blocks.nth(n)).toContainText('23.4', { timeout: 5_000 })
    }
    await expect(blocks.nth(2).locator('[aria-label*="23.4"]')).toHaveCount(1)
  }
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  await shows(reader.locator('[data-block-id]'))

  await builder.mode('preview')
  await shows(page.locator('[data-block-id]'))
  await builder.mode('edit')
  await builder.edit(builder.blocks.nth(0))
  test.fail(true, 'FLOW-6: the broker is asked for by its ID')
  await expect(drawer.getByRole('combobox', { name: /broker/i })).toBeVisible({ timeout: 3_000 })
})

test('TC-LIVE-06 A block with a wrong topic', async ({ live, newPerson, openAs, page: reader }) => {
  const made = await live()
  const waits = async (where: Page) => {
    await expect(where.getByText('Waiting for data…').first()).toBeVisible({ timeout: 5_000 })
    await expect(where.getByText('The room, right now.')).toBeVisible()
    await expect(where.getByRole('alert')).toHaveCount(0)
    await expect(where.getByRole('button', { name: 'Reconnect' })).toHaveCount(0)
  }
  await openTutorial(reader, made)
  await waits(reader)
  const editor = await openAs((await newPerson('editor')).session)
  const builder = await Builder.open(editor, made.id)
  await builder.mode('preview')
  await expect(editor.getByText('The room, right now.')).toBeVisible()
  await waits(editor)
})

test('TC-LIVE-07 The latest value at once, then updates within 2 seconds @phone', async ({
  admin,
  live,
  page,
  sensor,
}) => {
  test.slow()
  const made = await live()
  await sensor.sendUntilHeard(admin, made.topic, '21.5')
  await openTutorial(page, made)
  const value = block(page, 'value')
  const chart = block(page, 'chart')
  await expect(value).toContainText('21.5')
  await expect(value).toContainText('Temperature now')
  await expectAccessible(page, 'live tutorial')

  // The least the chart has shown is the first reading it got.
  await chart.scrollIntoViewIfNeeded()
  for (let n = 0; n <= 10; n++) {
    const reading = (22 + n / 10).toFixed(1)
    await sensor.send(made.topic, reading)
    await expect(value).toContainText(reading, { timeout: 2_000 })
    await expect(chart).toContainText(`latest ${Number(reading)} `, { timeout: 2_000 })
    await expect(chart).toContainText(/min 2[12]/)
    await expect(chart).toContainText(`max ${Number(reading)}`)
  }
})

test('TC-LIVE-08 Live data after the connection drops @phone', async ({
  admin,
  live,
  page,
  sensor,
}) => {
  test.slow()
  const made = await live()
  await sensor.sendUntilHeard(admin, made.topic, '20.0')
  // The page's sockets go through here, so that they can be cut.
  let cut = false
  const open = new Set<{ close: () => Promise<void> }>()
  await page.routeWebSocket(/\/ws\/mqtt/, ws => {
    if (cut) return void ws.close({ code: 1001 })
    ws.connectToServer()
    open.add(ws)
  })
  const drop = async () => {
    cut = true
    for (const ws of open) await ws.close()
    open.clear()
  }
  // It tries again after 1, 2, 4, 8 and 16 seconds. The page's clock is moved on.
  await page.clock.install()
  await openTutorial(page, made)
  const value = block(page, 'value')
  await expect(value).toContainText('20.0')

  await drop()
  await sensor.send(made.topic, '20.7')
  await page.clock.runFor(2_500)
  await expect(value).toContainText('20.0') // what it had stays in sight
  cut = false
  await expect(async () => {
    await page.clock.runFor(5_000)
    await expect(value).toContainText('20.7', { timeout: 1_000 })
  }).toPass({ timeout: 30_000 })

  // Cut for longer than it goes on trying: then there is a button.
  await drop()
  const again = value.getByRole('button', { name: 'Reconnect' })
  await expect(async () => {
    await page.clock.runFor(16_000)
    await expect(again).toBeVisible({ timeout: 500 })
  }).toPass({ timeout: 30_000 })
  await expect(value).toContainText(/connection lost, last value from \d/)
  await expect(value.getByRole('status')).toHaveText('Connection lost')
  await sensor.send(made.topic, '21.3')
  cut = false
  await again.click()
  await expect(value).toContainText('21.3')
  await expect(again).toHaveCount(0)
  await expect(value).not.toContainText(/connection lost/i)
})

test('TC-LIVE-09 Signed-out readers see live data @phone', async ({
  admin,
  live,
  openAs,
  sensor,
}) => {
  const made = await live()
  await sensor.sendUntilHeard(admin, made.topic, '18.2')
  const page = await openAs()
  await openTutorial(page, made)
  await expect(block(page, 'value')).toContainText('18.2')
  await sensor.send(made.topic, '18.6')
  await expect(block(page, 'value')).toContainText('18.6')
  await expect(page.getByRole('main').getByText(/sign in|log in/i)).toHaveCount(0)
})

test('TC-LIVE-10 See active topics and the latest messages', async ({
  admin,
  bridges,
  live,
  sensor,
}) => {
  const made = [await live('draft'), await live('draft')]
  for (const [i, { topic }] of made.entries()) await sensor.sendUntilHeard(admin, topic, `1${i}.5`)
  const page = await bridges()
  const list = page.getByRole('button', { name: /^techlearn/ })
  for (const { topic } of made) await expect(list.filter({ hasText: topic })).toBeVisible()
  const row = (topic: string, value: string) =>
    page
      .getByText(topic, { exact: true })
      .last()
      .locator('xpath=ancestor::*[2]')
      .filter({ hasText: value })
  await expect(row(made[0].topic, '10.5').first()).toContainText(/\d{1,2}:\d{2}/)
  await expect(row(made[1].topic, '11.5').first()).toBeVisible()
  await list.filter({ hasText: made[0].topic }).click()
  await expect(page.getByText('11.5', { exact: true })).toHaveCount(0)
  await expect(page.getByText('10.5', { exact: true }).first()).toBeVisible()
  await page.getByRole('button', { name: 'Clear filter' }).click()
  await expect(page.getByText('11.5', { exact: true }).first()).toBeVisible()

  // The stack always has topics, so this answer is made up.
  await page.route('**/api/v1/mqtt/brokers/topics', route => route.fulfill({ json: [] }))
  await page.reload()
  await expect(
    page.getByText('No topics seen yet. Only topics that tutorials use are shown.'),
  ).toBeVisible()
})

test('TC-LIVE-11 Signed-out readers get only the topics published tutorials use @main', async ({
  admin,
  broker,
  live,
  newPerson,
  openAs,
  page,
  sensor,
}) => {
  test.slow()
  const shown = await live()
  const draft = await live('draft')
  await sensor.sendUntilHeard(admin, shown.topic, '15.0')
  await sensor.sendUntilHeard(admin, draft.topic, '16.0')
  const student = await newPerson('student')
  const { ticket } = await student.api.post('/notifications/ws-ticket')
  await page.goto('/privacy')
  expect(await listenTo(page, broker, shown.topic)).toBe('open 15.0')
  expect(await listenTo(page, broker, draft.topic)).toBe('closed 4003')
  expect(await listenTo(page, broker, draft.topic, ticket)).toBe('closed 4003')

  // An author may: the page asks for a ticket first, as in the preview of a version.
  const author = await newPerson('author')
  const own = await openAs(author.session)
  await own.goto('/privacy')
  const theirs = await author.api.post('/notifications/ws-ticket')
  expect(await listenTo(own, broker, draft.topic, theirs.ticket)).toBe('open 16.0')
  const editor = await openAs((await newPerson('editor')).session)
  const builder = await Builder.open(editor, draft.id)
  await builder.openVersions(1)
  await builder.version(1).getByRole('button', { name: 'Preview' }).click()
  await expect(editor.getByText('16.0').first()).toBeVisible()

  // A block that is refused offers to try again, and doesn't by itself.
  let asked = 0
  const reader = await openAs()
  await reader.routeWebSocket(/\/ws\/mqtt/, ws => {
    asked++
    void ws.close({ code: 4003 })
  })
  await openTutorial(reader, shown)
  await expect(block(reader, 'value').getByRole('button', { name: 'Reconnect' })).toBeVisible()
  const before = asked
  await reader.waitForTimeout(1_500) // the first retry would come after a second
  expect(asked).toBe(before)

  await admin.post(`/tutorials/${shown.id}/unpublish`)
  await expect
    .poll(() => listenTo(page, broker, shown.topic), { timeout: 60_000 })
    .toBe('closed 4003')
})
