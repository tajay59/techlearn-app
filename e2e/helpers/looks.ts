import { expect, type Locator } from '@playwright/test'

type Look = Record<string, string>

/** These computed styles of the text's element and of every box around it. */
export const looks = (text: Locator, properties: string[]): Promise<Look[]> =>
  text.evaluate((element, names) => {
    const boxes: Record<string, string>[] = []
    for (let e: Element | null = element; e; e = e.parentElement) {
      const style = getComputedStyle(e)
      boxes.push(Object.fromEntries(names.map(p => [p, style.getPropertyValue(p)])))
    }
    return boxes
  }, properties)

/**
 * The text, or a box around it, has all of these computed styles at once:
 * what a person sees around the words, whichever element of the page draws it.
 */
export async function expectLook(text: Locator, want: Look): Promise<void> {
  await expect.poll(() => looks(text, Object.keys(want))).toContainEqual(want)
}
