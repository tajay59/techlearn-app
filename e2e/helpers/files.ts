import { randomBytes } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { unique } from './env.ts'

/** A file for an upload that isn't on the disk. */
export interface UploadFile {
  name: string
  mimeType: string
  buffer: Buffer
}

const TYPES: Record<string, string> = {
  jpg: 'image/jpeg',
  png: 'image/png',
  mp4: 'video/mp4',
  pdf: 'application/pdf',
}

/** One of the seed's files (tests/seed/files). */
export const seedFile = (name: string): string =>
  fileURLToPath(new URL(`../../tests/seed/files/${name}`, import.meta.url))

/**
 * A copy of a seed file that the stack hasn't seen, with a name of its own.
 * TechLearn stores the same bytes once: the second upload of a clip is ready at
 * once, without the conversion a test may be about. `atLeast` makes it larger.
 */
export async function freshFile(
  name: string,
  { atLeast = 0, called = unique() }: { atLeast?: number; called?: string } = {},
): Promise<UploadFile> {
  const seed = await readFile(seedFile(name))
  const type = name.split('.').pop()!
  const extra = randomBytes(Math.max(16, atLeast - seed.length))
  // What follows the end of a picture or a PDF is skipped. In an MP4 it must be
  // a box of its own, of the type that says "nothing in here".
  const box = Buffer.alloc(8)
  box.writeUInt32BE(extra.length + 8)
  box.write('free', 4, 'latin1')
  const buffer = Buffer.concat(type === 'mp4' ? [seed, box, extra] : [seed, extra])
  return { name: `${called}.${type}`, mimeType: TYPES[type], buffer }
}

/** The seed's large photo as a phone held upright writes it: the picture lies
 *  on its side, and a note in the file (EXIF) says to turn it. */
export async function uprightPhoto(): Promise<UploadFile> {
  const { buffer, ...file } = await freshFile('large-photo.jpg')
  // One entry: orientation (0x0112), a short, once: 6, "turn it a quarter right".
  const note = Buffer.from(
    'ffe1' +
      '0022' +
      '457869660000' +
      '4d4d002a00000008' +
      '0001' +
      '0112000300000001' +
      '00060000' +
      '00000000',
    'hex',
  )
  return { ...file, buffer: Buffer.concat([buffer.subarray(0, 2), note, buffer.subarray(2)]) }
}
