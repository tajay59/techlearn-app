import { expect, request, type APIRequestContext, type Page } from '@playwright/test'
import { Api } from './api.ts'
import { BASE_URL, clientAddress, unique } from './env.ts'
import { mailTo } from './mail.ts'
import { fromBase32, totp, untilNextCode } from './totp.ts'

export type Role = 'admin' | 'editor' | 'author' | 'viewer' | 'student'

/** Someone with an account. `secret` is their authenticator app's, if they have one. */
export interface Person {
  /** Known for the people a test made. */
  id?: string
  email: string
  username: string
  fullName: string
  password: string
  role: Role
  secret?: Buffer
}

export type Cookies = Awaited<ReturnType<APIRequestContext['storageState']>>['cookies']

/** A person who has signed in: an access token for the API, cookies for a browser. */
export interface Session {
  token: string
  cookies: Cookies
}

export const PASSWORD = 'smoke-Passw0rd!'
// RFC 6238's own test secret, as in scripts/ci/seed_smoke_users.py.
const SEED_SECRET = Buffer.from('12345678901234567890') // gitleaks:allow (throwaway stack only)

/** A user of the seed (tests/seed/seed.py). Tests share them, so don't change them. */
export function seedPerson(name: Role | 'second-student'): Person {
  // The two students are readers: `viewer` is the one role for them (ACC-9).
  const role = name === 'second-student' || name === 'student' ? 'viewer' : name
  return {
    email: `smoke-${name}@example.com`,
    username: `smoke_${name.replace('-', '_')}`,
    fullName: `Smoke ${name === 'second-student' ? 'Second Student' : name[0].toUpperCase() + name.slice(1)}`,
    password: PASSWORD,
    role,
    secret: role === 'admin' || role === 'editor' ? SEED_SECRET : undefined,
  }
}

/** Sign in through the API. Someone who needs an authenticator app and has none
 *  yet sets one up, and `person.secret` is filled in. */
export async function signIn(person: Person): Promise<Session> {
  const http = await request.newContext({
    baseURL: BASE_URL,
    ignoreHTTPSErrors: true,
    extraHTTPHeaders: { 'X-Forwarded-For': clientAddress() },
  })
  try {
    // A code works once, so signing in twice within 30 seconds needs a second
    // try with the next code, and so a new challenge.
    for (let attempt = 0; ; attempt++) {
      let res = await http.post('/api/v1/auth/login', {
        form: { username: person.email, password: person.password },
      })
      let body = await res.json()
      if (body.challenge) {
        if (body.second_step === 'setup') person.secret = fromBase32(body.secret)
        const step = body.second_step === 'setup' ? 'setup' : 'code'
        res = await http.post(`/api/v1/auth/login/${step}`, {
          data: { challenge: body.challenge, code: totp(person.secret!) },
        })
        body = await res.json()
        if (res.status() === 400 && attempt < 4) {
          await untilNextCode()
          continue
        }
      }
      if (!res.ok())
        throw new Error(`${person.email} can't sign in: ${res.status()} ${JSON.stringify(body)}`)
      return { token: body.access_token, cookies: (await http.storageState()).cookies }
    }
  } finally {
    await http.dispose()
  }
}

/** A new person: invited by an admin, and in with the link in the e-mail. */
export async function createPerson(admin: Api, role: Role): Promise<Person> {
  const id = unique()
  const person: Person = {
    email: `e2e-${role}-${id}@example.com`,
    username: `e2e-${role}-${id}`, // the address before the @
    fullName: `Test ${role} ${id}`,
    password: PASSWORD,
    role,
  }
  const { id: userId } = await admin.post('/users/invite', {
    email: person.email,
    full_name: person.fullName,
    role,
  })
  person.id = userId
  const mail = await mailTo(person.email, "You've been invited to TechLearn")
  const token = /accept-invite\?token=([\w-]+)/.exec(mail.text)?.[1]
  const visitor = await Api.as()
  await visitor.post('/auth/invite/accept', { token, password: person.password })
  await visitor.close()
  return person
}

/** Fill in the sign-in page, as the person would. Ends when they have signed in. */
export async function signInOnPage(page: Page, person: Person): Promise<void> {
  await page.getByLabel('Email').fill(person.email)
  await page.getByLabel('Password', { exact: true }).fill(person.password)
  await page.getByRole('button', { name: 'Sign In' }).click()
  if (person.secret) {
    const code = page.getByLabel('Code from your authenticator app')
    // The next code, not the present one, which signing in through the API may
    // have used up. The server allows for a clock that is ahead.
    await code.fill(totp(person.secret, 1))
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  }
  await expect(page).not.toHaveURL(/\/login/)
}

/** Type an e-mailed code into its eight boxes. */
export async function enterCode(page: Page, code: string): Promise<void> {
  const boxes = page.locator('main input[inputmode="numeric"]')
  await expect(boxes).toHaveCount(code.length)
  for (const [i, digit] of [...code].entries()) await boxes.nth(i).fill(digit)
}

/** Sign out from the header, which is behind the menu button on a phone. */
export async function signOutOnPage(page: Page): Promise<void> {
  const menu = page.getByRole('button', { name: 'Menu' })
  const signOut = page.getByRole('button', { name: 'Sign out' })
  await expect(menu.or(signOut).first()).toBeVisible()
  if (await menu.isVisible()) await menu.click()
  await signOut.click()
}
