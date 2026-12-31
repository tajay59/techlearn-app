import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import MqttStatusBar from './MqttStatusBar.vue'

const lastAt = new Date(2026, 11, 25, 14, 3).getTime()
const bar = (status: 'open' | 'connecting' | 'closed' | 'error', at: number | null = lastAt) =>
  mount(MqttStatusBar, { props: { statuses: [status], topics: ['lab/temp'], lastAt: at } })

describe('MqttStatusBar', () => {
  it.each(['connecting', 'closed', 'error'] as const)(
    'says that the value is old while the connection is %s',
    status => {
      expect(bar(status).text()).toMatch(/connection lost, last value from 25 Dec,? 14:03/)
      expect(bar(status).get('[role=status]').text()).toBe('Connection lost')
    },
  )

  it('reads nothing out while values arrive, or before the first one', () => {
    for (const w of [bar('open'), bar('connecting', null), bar('error', null)]) {
      expect(w.get('[role=status]').text()).toBe('')
      expect(w.text()).not.toContain('lost')
    }
  })
})
