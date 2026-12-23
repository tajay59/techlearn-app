import { randomInt } from 'node:crypto'
import type { BrowserContext } from '@playwright/test'

/** Where the stack is. The defaults are docker-compose.test.yml's ports. */
export const BASE_URL = (process.env.BASE_URL ?? 'https://localhost:8443').replace(/\/$/, '')
export const MAIL_URL = (process.env.MAIL_URL ?? 'http://127.0.0.1:8025').replace(/\/$/, '')
/** A stack on this PC or the CI runner, whose certificate is its own. */
export const local = /^(localhost|127\.0\.0\.1)$/.test(new URL(BASE_URL).hostname)
export const BROKER_URL = process.env.BROKER_URL ?? 'mqtt://127.0.0.1:1884'

/**
 * An address of its own for each visitor. The limits per address stay on in the
 * tests, and nginx takes the address from this header as it does from the edge
 * in production; without it every test would count as one busy person.
 * 198.18.0.0/15 is set aside for testing (RFC 2544).
 */
export function clientAddress(): string {
  return `198.${randomInt(18, 20)}.${randomInt(256)}.${randomInt(1, 255)}`
}

/** WebKit needs another way here and there; each place says why. */
export const inWebKit = (context: BrowserContext): boolean =>
  context.browser()?.browserType().name() === 'webkit'

/** Letters and digits for names that must be new: two runs may share a stack. */
export function unique(): string {
  return Date.now().toString(36) + randomInt(36 ** 4).toString(36)
}
