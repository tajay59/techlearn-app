import { execFile } from 'node:child_process'
import { promisify } from 'node:util'

const run = promisify(execFile)

/**
 * Make a key in the stack's Redis run out now: what waiting for it would do.
 * The server's clock can't be moved from here, and nobody waits 15 minutes for
 * a test. The pattern is the key's prefix and the person, never a bare `*`.
 */
export async function expireNow(pattern: string): Promise<void> {
  // Signed in as the user for people; the password stays inside the container.
  const cli = 'REDISCLI_AUTH=$REDIS_PASSWORD_ADMIN exec redis-cli "$@"'
  const redis = (...args: string[]) =>
    run('docker', ['compose', 'exec', '-T', 'redis', 'sh', '-c', cli, 'sh', ...args], {
      cwd: new URL('../..', import.meta.url),
    })
  const { stdout } = await redis('--scan', '--pattern', pattern)
  const keys = stdout.split(/\r?\n/).filter(Boolean)
  if (!keys.length) throw new Error(`Redis has no key like ${pattern}`)
  await redis('del', ...keys)
}
