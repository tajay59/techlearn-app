import type { Api } from './api.ts'
import { expect, test, type Page } from './test.ts'

// Notifications. No screen shows them yet (APD FLOW-1), so their cases go
// through the API and the notification socket, as
// docs/testing/cases/notifications.md says.

export interface Notice {
  id: string
  message: string
  event: string
  tutorial_id: string
  read: boolean
}

export const noticesOf = async (api: Api) =>
  (await api.get<{ data: Notice[] }>('/notifications')).data

/** The messages with these words in them. */
export const about = (notices: Notice[], words: string) =>
  notices.filter(n => n.message.includes(words)).map(n => n.message)

/** Listen on the notification socket, in a browser of this person's. Returns
 *  what has arrived with the words in it so far. */
export async function listen(page: Page, api: Api) {
  await page.goto('/privacy')
  const { ticket } = await api.post('/notifications/ws-ticket')
  await page.evaluate(async t => {
    const heard: string[] = ((window as any).heard = [])
    const ws = new WebSocket(`wss://${location.host}/ws/notifications?ticket=${t}`)
    ws.onmessage = e => heard.push(JSON.parse(e.data).message)
    await new Promise((resolve, reject) => {
      ws.onopen = resolve
      ws.onerror = reject
    })
  }, ticket)
  return (words: string) =>
    page.evaluate(w => (window as any).heard.filter((m: string) => m.includes(w)), words)
}

/** The last step of these cases: the person sees it under the bell. */
export async function expectBell(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
  test.fail(true, 'FLOW-1: no page shows the notifications')
  await expect(page.getByRole('button', { name: /notifications/i })).toBeVisible({ timeout: 3_000 })
}
