import { expect } from '@playwright/test'
import { MAIL_URL } from './env.ts'

export interface Mail {
  id: string
  subject: string
  text: string
  html: string
}

async function mailpit(path: string) {
  const res = await fetch(`${MAIL_URL}/api/v1${path}`)
  if (!res.ok) throw new Error(`Mailpit ${path}: ${res.status}`)
  return res.json()
}

/** The e-mails to this address, newest first. */
export async function mailsTo(address: string): Promise<{ id: string; subject: string }[]> {
  const found = await mailpit(`/search?query=${encodeURIComponent(`to:"${address}"`)}`)
  return found.messages.map((m: any) => ({ id: m.ID, subject: m.Subject }))
}

/** The newest e-mail to this address with this subject, once `count` have come. */
export async function mailTo(
  address: string,
  subject: string | RegExp,
  { count = 1, timeout = 20_000 } = {},
): Promise<Mail> {
  const matches = (s: string) => (typeof subject === 'string' ? s === subject : subject.test(s))
  let id = ''
  await expect
    .poll(
      async () => {
        const mails = (await mailsTo(address)).filter(m => matches(m.subject))
        id = mails[0]?.id
        return mails.length
      },
      { message: `e-mail "${subject}" to ${address}`, timeout },
    )
    .toBeGreaterThanOrEqual(count)
  const mail = await mailpit(`/message/${id}`)
  return { id, subject: mail.Subject, text: mail.Text, html: mail.HTML }
}

/** The code in a sign-up or reset e-mail. */
export function codeIn(mail: Mail): string {
  const code = /\b\d{8}\b/.exec(mail.text)?.[0]
  if (!code) throw new Error(`No 8-digit code in "${mail.subject}": ${mail.text.slice(0, 300)}`)
  return code
}
