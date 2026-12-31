// The words the audit log is shown in (Data Schema 5.18). The API answers with
// names such as `tutorial.push_live`; an action without words here is shown by
// its name, so a newer server never leaves a row empty.

export interface AuditDetails {
  from_status?: string
  to_status?: string
  version_id?: string
  version_number?: number
  role?: string
  role_from?: string
  role_to?: string
  changed_fields?: string[]
}

export interface AuditEntry {
  id: string
  at: string
  action: string
  actor: { id: string | null; name: string | null; role: string }
  target: { type: string; id: string; name: string | null }
  details: AuditDetails
}

const WORKFLOW = {
  submit: 'Submitted for review',
  withdraw: 'Took back from review',
  request_changes: 'Requested changes',
  approve: 'Approved',
  publish: 'Published',
  push_live: 'Pushed live',
  unpublish: 'Unpublished',
  archive: 'Archived',
  unarchive: 'Brought back from the archive',
  delete: 'Deleted',
}

const CHANGES = { create: 'Added', update: 'Changed', delete: 'Deleted' }

const ACTIONS: Record<string, Record<string, string>> = {
  tutorial: WORKFLOW,
  series: WORKFLOW,
  user: {
    invite: 'Invited',
    role_change: 'Changed the role',
    activate: 'Activated',
    deactivate: 'Deactivated',
    second_factor_reset: 'Reset the second factor',
    delete: 'Deleted',
  },
  settings: { update: 'Changed the settings' },
  theme: { update: 'Changed the theme' },
  banners: { update: 'Changed the banners' },
  track: CHANGES,
  font_pairing: CHANGES,
  product: CHANGES,
  broker: CHANGES,
  lock: { force_release: 'Released the lock' },
  asset: { purge: 'Deleted for good' },
}

/** The kinds of things an action is done to: one, and several (for the filter). */
export const KINDS: Record<string, { one: string; many: string }> = {
  tutorial: { one: 'Tutorial', many: 'Tutorials' },
  series: { one: 'Series', many: 'Series' },
  user: { one: 'Person', many: 'People' },
  asset: { one: 'File', many: 'Files' },
  lock: { one: 'Editing lock', many: 'Editing locks' },
  track: { one: 'Track', many: 'Tracks' },
  product: { one: 'Product', many: 'Products' },
  broker: { one: 'MQTT broker', many: 'MQTT brokers' },
  font_pairing: { one: 'Font pairing', many: 'Font pairings' },
  settings: { one: 'Site settings', many: 'Site settings' },
}

export function actionText(action: string): string {
  const [kind, name] = action.split('.')
  return ACTIONS[kind]?.[name] ?? action
}

export function kindText(type: string): string {
  return KINDS[type]?.one ?? type
}

export function actorText({ id, name }: AuditEntry['actor']): string {
  return name ?? (id ? 'Deleted account' : 'System')
}

export function targetText({ type, id, name }: AuditEntry['target']): string {
  if (name) return name
  if (type === 'user') return 'Deleted account'
  if (type === 'settings') return kindText(type)
  return id
}

const words = (name: string) => name.replace(/_/g, ' ')

/** What changed, in a few short pieces: `draft → in review`, `v4`, `name, price`. */
export function detailTexts(details: AuditDetails): string[] {
  const texts: string[] = []
  const change = (from?: string, to?: string) => {
    if (from && to && from !== to) texts.push(`${words(from)} → ${words(to)}`)
    else if (to || from) texts.push(words((to || from)!))
  }
  change(details.from_status, details.to_status)
  change(details.role_from, details.role_to)
  if (details.role) texts.push(words(details.role))
  if (details.version_number) texts.push(`v${details.version_number}`)
  if (details.changed_fields?.length) texts.push(details.changed_fields.map(words).join(', '))
  return texts
}

/** When it happened, on the reader's clock: `2026-12-24 09:05`. */
export function timeText(iso: string): string {
  const at = new Date(iso)
  const two = (n: number) => String(n).padStart(2, '0')
  return (
    `${at.getFullYear()}-${two(at.getMonth() + 1)}-${two(at.getDate())} ` +
    `${two(at.getHours())}:${two(at.getMinutes())}`
  )
}
