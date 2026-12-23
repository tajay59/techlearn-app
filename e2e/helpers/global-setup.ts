import { mkdir, writeFile } from 'node:fs/promises'
import { seedPerson, signIn } from './accounts.ts'
import { BASE_URL } from './env.ts'

export const ADMIN_FILE = new URL('../.auth/admin.json', import.meta.url)

/**
 * Sign in once as the seed's admin, for the workers to make their own admins
 * with. Each worker signing in as the same person would wait 30 seconds for the
 * others: a code works once per account.
 */
export default async function globalSetup() {
  // The tests of the live site sign in nowhere. Playwright doesn't say here which
  // projects run, so ask the command line.
  const chosen = process.argv.flatMap((a, i, all) =>
    a.startsWith('--project=') ? a.slice(10) : a === '--project' ? all[i + 1] : [],
  )
  if (chosen.length && chosen.every(name => name === 'prod')) return
  await mkdir(new URL('.', ADMIN_FILE), { recursive: true })
  try {
    const { token } = await signIn(seedPerson('admin'))
    await writeFile(ADMIN_FILE, JSON.stringify({ token, at: Date.now() }))
  } catch (error) {
    throw new Error(
      `No test stack with the seed at ${BASE_URL} (see e2e/README.md): ${(error as Error).message}`,
    )
  }
}
