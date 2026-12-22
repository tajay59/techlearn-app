// The title and description that browsers, search engines and link previews show.
// index.html holds the same defaults for readers that don't run scripts.

const TITLE = 'TechLearn · tutorials for electronics, IoT and software'
const DESCRIPTION =
  'Interactive tutorials for electronics, IoT and software engineering, with live data, code to run and the parts to follow along.'

export function setPageMeta(title: string = TITLE, description: string = DESCRIPTION): void {
  document.title = title
  const set = (selector: string, text: string) =>
    document.head.querySelector(selector)?.setAttribute('content', text)
  set('meta[name="description"]', description)
  set('meta[property="og:title"]', title)
  set('meta[property="og:description"]', description)
}
