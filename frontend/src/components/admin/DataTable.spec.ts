import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import DataTable from './DataTable.vue'

const columns = [
  { key: 'name', label: 'Name' },
  { key: 'state', label: 'State', wide: true },
  { key: 'actions', label: 'Actions', quiet: true },
]
const rows = [
  { id: 'a', name: 'Resistor', state: 'ready' },
  { id: 'b', name: 'Relay', state: 'failed' },
]
const table = (props = {}, slots = {}) =>
  mount(DataTable as any, {
    props: { label: 'Parts', columns, rows, rowKey: 'id', ...props },
    slots,
  })

describe('the table of the admin pages', () => {
  it('says its roles, which a table laid out as blocks loses in some browsers', () => {
    const t = table()
    expect(t.get('[role=table]').attributes('aria-label')).toBe('Parts')
    expect(t.findAll('[role=columnheader]').map(h => h.text())).toEqual([
      'Name',
      'State',
      'Actions',
    ])
    expect(t.findAll('tbody [role=row]')).toHaveLength(2)
    expect(t.findAll('[role=cell]')[0].text()).toBe('Resistor')
  })

  it('keeps the name of a column of buttons for screen readers only', () => {
    expect(table().findAll('th')[2].find('.sr-only').text()).toBe('Actions')
  })

  it('shows the reason instead of an empty table', () => {
    const t = table({ rows: [] }, { empty: 'No parts yet' })
    expect(t.text()).toBe('No parts yet')
    expect(t.find('table').exists()).toBe(false)
  })

  it('says that it is loading, and keeps old rows in sight meanwhile', () => {
    expect(table({ rows: [], loading: true }).get('[role=status]').text()).toBe('Loading…')
    const again = table({ loading: true })
    expect(again.findAll('tbody tr')).toHaveLength(2)
    expect(again.attributes('aria-busy')).toBe('true')
  })
})
