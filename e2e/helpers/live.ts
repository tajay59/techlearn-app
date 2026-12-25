import { connectAsync } from 'mqtt'
import type { Page } from '@playwright/test'
import type { Api } from './api.ts'
import { BROKER_URL } from './env.ts'
import { expect } from './test.ts'
import type { Block } from './tutorials.ts'

/** The test broker as TechLearn reaches it, and its one user, whose password is
 *  in this public repository (docker-compose.test.yml). */
export const TEST_BROKER = {
  name: 'Seed test broker',
  url: 'mqtt://test-broker:1883',
  username: 'techlearn-test',
  password: 'test-broker-only',
}

type Client = Awaited<ReturnType<typeof connectAsync>>

/** Something that measures and sends its readings to the test broker. */
export class Sensor {
  private readonly client: Client

  private constructor(client: Client) {
    this.client = client
  }

  static async connect(): Promise<Sensor> {
    const { username, password } = TEST_BROKER
    return new Sensor(await connectAsync(BROKER_URL, { username, password }))
  }

  /** Send a reading, and wait until the broker has it. */
  async send(topic: string, value: string | number): Promise<void> {
    await this.client.publishAsync(topic, String(value), { qos: 1 })
  }

  /**
   * Send a reading until TechLearn passes it on. It listens to a topic once a
   * saved tutorial uses it, and looks for new ones every ten seconds.
   */
  async sendUntilHeard(admin: Api, topic: string, value: string | number): Promise<void> {
    await expect(async () => {
      await this.send(topic, value)
      const tail = await admin.get<{ topic: string; value: string }[]>(
        '/mqtt/brokers/payload-tail?limit=100',
      )
      expect(tail).toContainEqual(expect.objectContaining({ topic, value: String(value) }))
    }).toPass({ timeout: 45_000, intervals: [1_000] })
  }

  close = () => this.client.endAsync()
}

/** The ID of the broker that the seed adds. */
export async function seedBroker(admin: Api): Promise<string> {
  const { data } = await admin.get<{ data: { id: string; name: string }[] }>('/mqtt/brokers')
  return data.find(b => b.name === TEST_BROKER.name)!.id
}

/** A tutorial's page with the latest reading of a topic, and a chart of it. */
export const livePage = (brokerId: string, topic: string): Block[] => [
  { id: 'intro', type: 'paragraph', props: { text: 'The room, right now.' } },
  {
    id: 'value',
    type: 'mqtt_value',
    props: { brokerId, topic, label: 'Temperature now', unit: '°C', decimals: 1 },
  },
  {
    id: 'chart',
    type: 'mqtt_chart',
    props: { brokerId, topic, title: 'Temperature over time', chartType: 'line' },
  },
]

/** Open a topic's socket on this page as a live block does. Returns the code
 *  the server closed it with, or "open" with the first reading. */
export function listenTo(page: Page, broker: string, topic: string, ticket = ''): Promise<string> {
  const query = new URLSearchParams({ broker_id: broker, topic, ...(ticket && { ticket }) })
  return page.evaluate(
    q =>
      new Promise<string>(resolve => {
        const ws = new WebSocket(`wss://${location.host}/ws/mqtt?${q}`)
        ws.onclose = e => resolve(`closed ${e.code}`)
        ws.onmessage = e => {
          resolve(`open ${JSON.parse(e.data).value}`)
          ws.close()
        }
      }),
    query.toString(),
  )
}
