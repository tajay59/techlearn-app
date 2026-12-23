// J-2: sign up with an e-mailed code, sign in, stay signed in, sign out.
// The cases are in docs/testing/cases/accounts.md.
import { expectAccessible } from '../helpers/a11y.ts'
import {
  createPerson,
  enterCode,
  PASSWORD,
  seedPerson,
  signIn,
  signInOnPage,
  signOutOnPage,
  type Session,
} from '../helpers/accounts.ts'
import { Api } from '../helpers/api.ts'
import { unique } from '../helpers/env.ts'
import { codeIn, mailsTo, mailTo } from '../helpers/mail.ts'
import { expect, test, type Page } from '../helpers/test.ts'

const VERIFY = 'Verify your TechLearn email'

interface Details {
  username: string
  email: string
  password: string
  confirm: string
}

function newDetails(): Details {
  const id = unique()
  return {
    username: `e2e_new_${id}`,
    email: `e2e-new-${id}@example.com`,
    password: PASSWORD,
    confirm: PASSWORD,
  }
}

async function fillIn(page: Page, details: Details) {
  await page.getByLabel('Username').fill(details.username)
  await page.getByLabel('Email').fill(details.email)
  await page.getByLabel('Password', { exact: true }).fill(details.password)
  await page.getByLabel('Confirm password').fill(details.confirm)
}

/** As far as "Verify your email". */
async function startSignUp(page: Page, details = newDetails()): Promise<Details> {
  await page.goto('/register')
  await fillIn(page, details)
  await page.getByLabel('I am 16 or older').check()
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByRole('heading', { name: 'Verify your email' })).toBeVisible()
  return details
}

const signedOut = (page: Page) => expect(page).toHaveURL(/\/login/)

test('TC-ACC-01 Sign up with an e-mail code and become a learner @phone', async ({
  page,
  context,
  isMobile,
}) => {
  const details = newDetails()
  await page.goto('/register')
  await expect(page.getByRole('heading', { name: 'Create your account' })).toBeVisible()
  await expectAccessible(page, 'sign up')
  await fillIn(page, details)

  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByText('You must be 16 or older to create an account')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Create your account' })).toBeVisible()
  expect(await mailsTo(details.email)).toEqual([])

  for (const [name, path] of [
    ['Terms of Use', '/terms'],
    ['Privacy Policy', '/privacy'],
  ]) {
    const opened = context.waitForEvent('page')
    await page.getByRole('link', { name }).click()
    const tab = await opened
    await expect(tab).toHaveURL(path)
    await expect(tab.getByRole('heading', { level: 1 })).toBeVisible()
    await expectAccessible(tab, path.slice(1))
    await tab.close()
  }
  await expect(page.getByLabel('Username')).toHaveValue(details.username)
  await expect(page.getByLabel('Password', { exact: true })).toHaveValue(details.password)

  await page.getByLabel('I am 16 or older').check()
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByRole('heading', { name: 'Verify your email' })).toBeVisible()
  await expect(page.getByText(/Code expires in 0(5:00|4:5\d)/)).toBeVisible()
  await expectAccessible(page, 'sign up: code')
  await enterCode(page, codeIn(await mailTo(details.email, VERIFY)))

  await expect(page.getByRole('heading', { name: 'Account created!' })).toBeVisible()
  await expectAccessible(page, 'sign up: done')
  await page.getByRole('link', { name: 'Go to dashboard' }).click()
  await expect(page).toHaveURL('/')
  if (isMobile) await page.getByRole('button', { name: 'Menu' }).click()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()

  const { token } = await signIn({ ...details, fullName: '', role: 'student' })
  const api = await Api.as(token)
  expect(await api.get('/auth/me')).toMatchObject({ email: details.email, role: 'student' })
  await api.close()

  test.fail(true, 'TPF-10: only people an admin adds get the welcome e-mail')
  await mailTo(details.email, 'Welcome to TechLearn', { timeout: 5_000 })
})

test('TC-ACC-02 A wrong code is refused, and repeated wrong codes stop', async ({ page }) => {
  const { email } = await startSignUp(page)
  const right = codeIn(await mailTo(email, VERIFY))
  const wrong = right.replace(/./, d => String((Number(d) + 1) % 10))

  await enterCode(page, wrong)
  await expect(page.getByText('Verification failed')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Verify your email' })).toBeVisible()
  // The other nine from other addresses, or the limit per address would stop
  // them first.
  for (let n = 2; n <= 10; n++) {
    const api = await Api.as()
    await expect(api.post('/auth/register/verify', { email, otp: wrong })).rejects.toThrow(
      / 4\d\d /,
    )
    await api.close()
  }
  await enterCode(page, right)
  await expect(page.getByText('Too many attempts. Request a new code.')).toBeVisible()
  await expect(
    signIn({ email, password: PASSWORD, username: '', fullName: '', role: 'student' }),
  ).rejects.toThrow(/401/)
})

test('TC-ACC-04 Resend a code', async ({ page }) => {
  const { email } = await startSignUp(page)
  await mailTo(email, VERIFY)
  await page.getByRole('button', { name: 'Resend code' }).click()
  await expect(page.getByText('Code resent')).toBeVisible()
  await expect(page.getByRole('button', { name: /^Resend in \d+s$/ })).toBeDisabled()
  const newest = await mailTo(email, VERIFY, { count: 2 })
  await enterCode(page, codeIn(newest))
  await expect(page.getByRole('heading', { name: 'Account created!' })).toBeVisible()
})

test('TC-ACC-05 An address or username already in use', async ({ page, admin }) => {
  // Someone of this test's own: the note to the owner comes once in 15 minutes.
  const owner = await createPerson(admin, 'student')
  await startSignUp(page, { ...newDetails(), email: owner.email })
  const note = await mailTo(owner.email, 'You already have a TechLearn account')
  expect(note.html).toContain('/login')
  expect(note.html).toContain('/forgot-password')
  expect((await mailsTo(owner.email)).map(m => m.subject)).not.toContain(VERIFY)

  const details = { ...newDetails(), username: seedPerson('student').username }
  await page.goto('/register')
  await fillIn(page, details)
  await page.getByLabel('I am 16 or older').check()
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByText('That username is taken. Choose another.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Create your account' })).toBeVisible()
  expect(await mailsTo(details.email)).toEqual([])
})

test('TC-ACC-06 Password and username rules', async ({ page }) => {
  const sent: string[] = []
  page.on('request', r => {
    if (r.url().includes('/register/pre')) sent.push(r.url())
  })
  const good = newDetails()
  await page.goto('/register')
  await page.getByLabel('I am 16 or older').check()
  const tries: [Partial<Details>, string][] = [
    [{ password: 'Short-7', confirm: 'Short-7' }, 'At least 8 characters'],
    [{ password: 'lower-case-only', confirm: 'lower-case-only' }, 'At least one uppercase letter'],
    [{ password: 'NoSpecial123', confirm: 'NoSpecial123' }, 'At least one special character'],
    [{ confirm: `${PASSWORD}x` }, 'Passwords do not match'],
    [{ username: 'two words' }, 'Letters, numbers and underscores only'],
    [{ username: 'a' }, 'At least 2 characters'],
  ]
  for (const [change, message] of tries) {
    await fillIn(page, { ...good, ...change })
    await page.getByRole('button', { name: 'Continue' }).click()
    await expect(page.locator('form small').filter({ hasText: message })).toBeVisible()
  }
  await expectAccessible(page, 'sign up')
  await expect(page.getByRole('heading', { name: 'Create your account' })).toBeVisible()
  expect(sent).toEqual([])
})

test('TC-ACC-08 Log in and return to the page asked for @phone', async ({ page, admin }) => {
  const student = await createPerson(admin, 'student')
  await page.goto('/profile')
  await expect(page).toHaveURL('/login?redirect=/profile')
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible()
  await expectAccessible(page, 'sign in')
  await signInOnPage(page, student)
  await expect(page).toHaveURL('/profile')
  await expect(page.getByRole('heading', { name: 'My Learning' })).toBeVisible()
  await expectAccessible(page, 'profile')

  await page.goto('/')
  await signOutOnPage(page)
  await signedOut(page)
  await page.goto('/login')
  await signInOnPage(page, student)
  await expect(page).toHaveURL('/')
})

test('TC-ACC-09 Stay signed in across visits @phone', async ({ page, admin, openAs }) => {
  const student = await createPerson(admin, 'student')
  await page.goto('/login?redirect=/profile')
  await signInOnPage(page, student)
  const mine = (p: Page) => expect(p.getByRole('heading', { name: 'My Learning' })).toBeVisible()
  await mine(page)
  await page.reload()
  await mine(page)
  await expect(page).toHaveURL('/profile')

  const { cookies } = await page.context().storageState()
  await page.context().close()
  const later = await openAs({ token: '', cookies })
  await later.goto('/profile')
  await mine(later)
  await expect(later).toHaveURL('/profile')
})

test('TC-ACC-10 Sign out @phone', async ({ page, admin }) => {
  const student = await createPerson(admin, 'student')
  await page.goto('/login')
  await signInOnPage(page, student)
  await expect(page).toHaveURL('/')
  const before: Session['cookies'] = (await page.context().storageState()).cookies
  expect(before.map(c => c.name)).toContain('refresh_token')

  await signOutOnPage(page)
  await signedOut(page)
  await page.goBack()
  await page.reload()
  await page.goto('/profile')
  await signedOut(page)

  const api = await Api.as()
  const old = await api.http.post('/api/v1/auth/refresh', {
    headers: { Cookie: before.map(c => `${c.name}=${c.value}`).join('; ') },
  })
  expect(old.status(), 'the old cookie starts a session').toBe(401)
  await api.close()
})

test('TC-ACC-11 Wrong password', async ({ page, admin }) => {
  const student = await createPerson(admin, 'student')
  await page.goto('/login')
  for (const email of [student.email, `nobody-${unique()}@example.com`]) {
    await page.getByLabel('Email').fill(email)
    await page.getByLabel('Password', { exact: true }).fill('Wrong-Passw0rd!')
    const answer = page.waitForResponse('**/api/v1/auth/login')
    await page.getByRole('button', { name: 'Sign In' }).click()
    expect((await answer).status()).toBe(401)
    const toast = page.getByText('Invalid email or password')
    await expect(toast).toBeVisible()
    await expect(toast).toBeHidden() // so that the second one is seen by itself
  }
  await signedOut(page)
})

test('TC-ACC-12 A session that can’t be renewed', async ({ page, admin }) => {
  const student = await createPerson(admin, 'student')
  await page.clock.install()
  await page.goto('/login?redirect=/profile')
  await signInOnPage(page, student)
  await expect(page.getByRole('heading', { name: 'My Learning' })).toBeVisible()

  await admin.put(`/users/${student.id}`, { is_active: false })
  await page.clock.fastForward('16:00') // the access token lasts 15 minutes
  await page.goto('/profile')
  await expect(page.getByRole('heading', { name: 'My Learning' })).toBeHidden()

  test.fail(true, 'FLOW-14: the app signs out without a word')
  await expect(page.getByText(/session (has )?ended|signed out/i)).toBeVisible()
})
