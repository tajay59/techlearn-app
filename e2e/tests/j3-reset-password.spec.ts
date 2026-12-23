// J-3: reset a password with an e-mailed code; the lockout after repeated
// failures. The cases are in docs/testing/cases/accounts.md.
import { request } from '@playwright/test'
import { expectAccessible } from '../helpers/a11y.ts'
import { createPerson, enterCode, signIn, signInOnPage, type Person } from '../helpers/accounts.ts'
import { Api } from '../helpers/api.ts'
import { BASE_URL, clientAddress, unique } from '../helpers/env.ts'
import { codeIn, mailsTo, mailTo } from '../helpers/mail.ts'
import { expireNow } from '../helpers/stack.ts'
import { expect, test, type Page } from '../helpers/test.ts'

const RESET = 'Your TechLearn password reset code'
const NEW_PASSWORD = 'Another-Passw0rd!'

async function askForCode(page: Page, email: string) {
  await page.goto('/forgot-password')
  await page.getByLabel('Email').fill(email)
  await page.getByRole('button', { name: 'Send reset code' }).click()
  await expect(page.getByText('Check your email')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Enter reset code' })).toBeVisible()
}

async function sendCode(page: Page, code: string) {
  await enterCode(page, code)
  await page.getByRole('button', { name: 'Verify code' }).click()
}

const anotherCode = (code: string) => code.replace(/./, d => String((Number(d) + 1) % 10))

/** The password from before still works, and this is what the person has now. */
const stillWorks = (person: Person) => expect(signIn(person)).resolves.toBeTruthy()

test('TC-ACC-13 Reset a password with an e-mailed code', async ({ page, admin }) => {
  const student = await createPerson(admin, 'student')
  await page.goto('/login')
  await page.getByRole('link', { name: 'Forgot password?' }).click()
  await expect(page.getByRole('heading', { name: 'Forgot password?' })).toBeVisible()
  await expectAccessible(page, 'forgot password')
  await askForCode(page, student.email)
  await expectAccessible(page, 'reset password: code')

  await sendCode(page, codeIn(await mailTo(student.email, RESET)))
  await expect(page.getByRole('heading', { name: 'Set new password' })).toBeVisible()
  await expectAccessible(page, 'reset password: new password')
  await page.getByLabel('New password').fill(NEW_PASSWORD)
  await page.getByLabel('Confirm password').fill(NEW_PASSWORD)
  await page.getByRole('button', { name: 'Update password' }).click()
  await expect(page.getByRole('heading', { name: 'Password updated!' })).toBeVisible()
  await expectAccessible(page, 'reset password: done')

  await page.getByRole('link', { name: 'Go to sign in' }).click()
  await page.getByLabel('Email').fill(student.email)
  await page.getByLabel('Password', { exact: true }).fill(student.password)
  await page.getByRole('button', { name: 'Sign In' }).click()
  await expect(page.getByText('Invalid email or password')).toBeVisible()
  await signInOnPage(page, { ...student, password: NEW_PASSWORD })
  await expect(page).toHaveURL('/')
})

test('TC-ACC-14 Reset for an address with no account', async ({ page, admin }) => {
  const nobody = `nobody-${unique()}@example.com`
  await askForCode(page, nobody)
  // Someone who does have an account asks afterwards; once their e-mail is
  // here, one to the first address would be too.
  const student = await createPerson(admin, 'student')
  await askForCode(page, student.email)
  await mailTo(student.email, RESET)
  expect(await mailsTo(nobody)).toEqual([])
})

test('TC-ACC-15 Wrong and expired reset codes', async ({ page, admin }) => {
  const student = await createPerson(admin, 'student')
  const refused = () => expect(page.getByText('Invalid or expired code')).toBeVisible()

  await askForCode(page, student.email)
  const first = codeIn(await mailTo(student.email, RESET))
  await sendCode(page, anotherCode(first))
  await refused()

  await askForCode(page, student.email)
  const second = codeIn(await mailTo(student.email, RESET, { count: 2 }))
  await expireNow(`pwd_otp:${student.email}`)
  await sendCode(page, second)
  await refused()

  await askForCode(page, student.email)
  const third = codeIn(await mailTo(student.email, RESET, { count: 3 }))
  // From several addresses, or the limit per address would stop them first.
  for (let n = 1; n <= 10; n++) {
    const api = await Api.as()
    await expect(
      api.post('/auth/verify-otp', { email: student.email, otp: anotherCode(third) }),
    ).rejects.toThrow(/ 4\d\d /)
    await api.close()
  }
  await sendCode(page, third)
  await expect(page.getByText('Too many attempts. Request a new code.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Set new password' })).toHaveCount(0)
  await stillWorks(student)
})

test('TC-ACC-16 The Reset page opened directly', async ({ page }) => {
  await page.goto('/reset-password')
  await expect(page).toHaveURL('/forgot-password')
  await expect(page.getByRole('heading', { name: 'Forgot password?' })).toBeVisible()
})

test('TC-ACC-17 Repeated failures lock the account for 15 minutes, from that address only', async ({
  admin,
  openAs,
}) => {
  test.slow() // it waits for the next minute
  const student = await createPerson(admin, 'student')
  const address = clientAddress()
  const http = await request.newContext({
    baseURL: BASE_URL,
    ignoreHTTPSErrors: true,
    extraHTTPHeaders: { 'X-Forwarded-For': address },
  })
  const attempt = (password: string) =>
    http.post('/api/v1/auth/login', { form: { username: student.email, password } })
  for (let n = 1; n <= 10; n++) {
    // The limit of 5 a minute per address starts again, as if a minute had passed.
    if (n % 5 === 1 && n > 1) await expireNow(`login_rl:${address}`)
    expect((await attempt('Wrong-Passw0rd!')).status(), `wrong password ${n}`).toBe(401)
  }
  await expireNow(`login_rl:${address}`)
  let locked = await attempt(student.password)
  const kind = async () => (await locked.json()).type.split('/').pop()
  if ((await kind()) === 'rate-limited') {
    // The gateway's own limit, 10 a minute. Only time lifts it: as long as it says.
    const seconds = Number(locked.headers()['retry-after'])
    await new Promise(done => setTimeout(done, (seconds + 1) * 1000))
    locked = await attempt(student.password)
  }
  expect(locked.status()).toBe(429)
  expect(await kind()).toBe('account-locked')
  expect(await locked.text()).toContain('Account locked due to too many failed attempts')
  expect(Number(locked.headers()['retry-after'])).toBeGreaterThan(0)

  const sameAddress = await openAs(undefined, { extraHTTPHeaders: { 'X-Forwarded-For': address } })
  await sameAddress.goto('/login')
  await sameAddress.getByLabel('Email').fill(student.email)
  await sameAddress.getByLabel('Password', { exact: true }).fill(student.password)
  await sameAddress.getByRole('button', { name: 'Sign In' }).click()
  await expect(sameAddress.getByText('Invalid email or password')).toBeVisible()

  const elsewhere = await openAs()
  await elsewhere.goto('/login')
  await signInOnPage(elsewhere, student)
  await expect(elsewhere).toHaveURL('/')

  await expireNow(`login_fail:${student.id}:*`)
  await expireNow(`login_rl:${address}`)
  await signInOnPage(sameAddress, student)
  await expect(sameAddress).toHaveURL('/')
  await http.dispose()
})
