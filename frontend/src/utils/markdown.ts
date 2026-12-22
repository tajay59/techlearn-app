// Markdown that authors write, turned into HTML for v-html (Security model
// TH-13).
//
// marked and DOMPurify are bundled with the app, not loaded from a CDN, so
// sanitising can't be skipped because a script failed to load. And it fails
// closed: if DOMPurify can't work in this browser, or anything throws, the
// text is shown escaped, never as unsanitised HTML.
import { Marked } from 'marked'
import DOMPurify from 'dompurify'

// Besides script, which DOMPurify always removes: no <style> or style
// attributes, which could restyle or hide the whole page, and no form
// controls, which could fake a sign-in form posting elsewhere.
const SANITIZE = {
  FORBID_TAGS: ['style', 'form', 'input', 'button', 'textarea', 'select', 'option'],
  FORBID_ATTR: ['style'],
}

// A task list's checkboxes as characters, since form controls are removed.
const marked = new Marked({
  renderer: {
    checkbox({ checked }) {
      return checked ? '\u2611 ' : '\u2610 '
    },
  },
})

const ESCAPES: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
}

/** Text as HTML that shows it literally. */
export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, c => ESCAPES[c] ?? c)
}

function render(
  source: string,
  toHtml: (s: string) => string,
  plain: (s: string) => string,
): string {
  // DOMPurify.sanitize returns its input unchanged where it isn't supported.
  if (!DOMPurify.isSupported) return plain(source)
  try {
    return DOMPurify.sanitize(toHtml(source), SANITIZE)
  } catch {
    return plain(source)
  }
}

/** Block Markdown (paragraphs, lists, headings), sanitised. */
export function renderMarkdown(text: unknown): string {
  const source = typeof text === 'string' ? text : ''
  if (!source) return ''
  return render(
    source,
    s => marked.parse(s, { async: false }),
    s => escapeHtml(s).replace(/\n/g, '<br>'),
  )
}

/** Inline Markdown (bold, links, code) for table cells, sanitised. */
export function renderInlineMarkdown(text: unknown): string {
  const source = typeof text === 'string' ? text : typeof text === 'number' ? String(text) : ''
  if (!source) return ''
  return render(source, s => marked.parseInline(s, { async: false }), escapeHtml)
}
