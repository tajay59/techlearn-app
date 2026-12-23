import { createHmac } from 'node:crypto'

const STEP = 30

/** The code an authenticator app shows (RFC 6238), `ahead` steps from now. */
export function totp(secret: Buffer, ahead = 0): string {
  const counter = Buffer.alloc(8)
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 1000 / STEP) + ahead))
  const digest = createHmac('sha1', secret).update(counter).digest()
  const at = digest[digest.length - 1] & 15
  const number = digest.readUInt32BE(at) & 0x7fffffff
  return String(number % 1_000_000).padStart(6, '0')
}

/** The key as the set-up page shows it. */
export function fromBase32(text: string): Buffer {
  const letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
  let bits = ''
  for (const c of text.toUpperCase().replace(/[^A-Z2-7]/g, ''))
    bits += letters.indexOf(c).toString(2).padStart(5, '0')
  const bytes = bits.match(/.{8}/g) ?? []
  return Buffer.from(bytes.map(b => parseInt(b, 2)))
}

/** Until the next code: a code works once per account. */
export function untilNextCode(): Promise<void> {
  const ms = STEP * 1000 - (Date.now() % (STEP * 1000)) + 500
  return new Promise(done => setTimeout(done, ms))
}
