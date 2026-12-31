// Block IDs in request addresses (Security model TH-65).
//
// A block's ID is author data. Put in an address as it is, an ID with "../" in
// it sent the request, with the token of whoever was reading, to another API
// address: a tick in a procedure could approve a tutorial. Encoding alone
// would leave it to every proxy on the way not to decode "%2F", so an ID that
// isn't plain is not sent at all. tutorial-svc refuses the rest on save and on
// restore (models/block_props.py, the same pattern); this guards pages stored
// earlier.
const BLOCK_ID = /^[A-Za-z0-9_-]{1,64}$/

/**
 * Where a block keeps the reader's progress; undefined if the block's ID could
 * change the address, and then nothing is loaded or saved.
 */
export function blockProgressUrl(
  tutorialId: string,
  kind: 'flashcards' | 'procedure',
  blockId: unknown,
): string | undefined {
  if (typeof blockId !== 'string' || !BLOCK_ID.test(blockId)) return undefined
  return `/progress/${encodeURIComponent(tutorialId)}/${kind}/${blockId}/progress`
}

/** Where a poll's votes are; undefined as above. */
export function pollUrl(tutorialId: string, blockId: unknown): string | undefined {
  if (typeof blockId !== 'string' || !BLOCK_ID.test(blockId)) return undefined
  return `/tutorials/${encodeURIComponent(tutorialId)}/polls/${blockId}`
}
