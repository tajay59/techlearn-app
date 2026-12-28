import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { expect } from '@playwright/test'

const run = promisify(execFile)

/** `docker compose` for the stack under test: COMPOSE_PROJECT_NAME says which. */
const compose = (...args: string[]) =>
  run('docker', ['compose', ...args], { cwd: new URL('../..', import.meta.url) })

/**
 * Make a key in the stack's Redis run out now: what waiting for it would do.
 * The server's clock can't be moved from here, and nobody waits 15 minutes for
 * a test. The pattern is the key's prefix and the person, never a bare `*`.
 */
export async function expireNow(pattern: string): Promise<void> {
  // Signed in as the user for people; the password stays inside the container.
  const cli = 'REDISCLI_AUTH=$REDIS_PASSWORD_ADMIN exec redis-cli "$@"'
  const redis = (...args: string[]) =>
    compose('exec', '-T', 'redis', 'sh', '-c', cli, 'sh', ...args)
  const { stdout } = await redis('--scan', '--pattern', pattern)
  const keys = stdout.split(/\r?\n/).filter(Boolean)
  if (!keys.length) throw new Error(`Redis has no key like ${pattern}`)
  await redis('del', ...keys)
}

/** Stop one part of the stack, as if it had crashed or its server were gone. */
export async function stopPart(part: string): Promise<void> {
  await compose('stop', '-t', '5', part)
}

/** Start these parts again, and wait until each says it is well. A part that
 *  runs already stays as it is. */
export async function startParts(...parts: string[]): Promise<void> {
  // Not `up`: that would make a container anew if anything about it changed.
  await compose('start', ...parts)
  const unwell = async () => {
    const { stdout } = await compose('ps', '-a', '--format', '{{.Service}} {{.State}} {{.Health}}')
    return stdout
      .split(/\r?\n/)
      .map(line => line.split(' '))
      .filter(([part, state, health]) => {
        const well = state === 'running' && (!health || health === 'healthy')
        return parts.includes(part) && !well
      })
      .map(([part]) => part)
  }
  await expect.poll(unwell, { timeout: 120_000, intervals: [1_000] }).toEqual([])
}
