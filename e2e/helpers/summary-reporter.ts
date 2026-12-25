import { appendFileSync, readFileSync } from 'node:fs'
import type {
  FullConfig,
  FullResult,
  Reporter,
  Suite,
  TestCase,
  TestResult,
} from '@playwright/test/reporter'

const A11Y_NOTE = 'accessibility' // helpers/a11y.ts

/**
 * After the run: the flaky tests (Test Strategy section 8.3) and the entries of
 * a11y-known.json that no longer occur, which must be deleted so that the list
 * only shrinks (section 4.5). In CI both go in the job's summary.
 */
export default class SummaryReporter implements Reporter {
  private suite!: Suite
  private filtered = false
  private seen = new Map<string, Set<string>>()

  onBegin(_config: FullConfig, suite: Suite) {
    this.suite = suite
    // A run of a few tests doesn't show that a fault is gone from a page.
    this.filtered = process.argv
      .slice(2)
      .filter(a => a !== '--grep-invert=@main') // what a pull request leaves out
      .some(a => /^(-g|--grep|--last-failed|--shard)/.test(a) || /\.spec|:\d+$/.test(a))
    // Nor does a run without the phone, where some faults are.
    const projects = suite.suites.map(s => s.project()?.name)
    this.filtered ||= !['chromium', 'phone'].every(name => projects.includes(name))
  }

  onTestEnd(_test: TestCase, result: TestResult) {
    for (const note of result.annotations.filter(a => a.type === A11Y_NOTE)) {
      const { page, rules } = JSON.parse(note.description!)
      const all = this.seen.get(page) ?? new Set()
      rules.forEach((r: string) => all.add(r))
      this.seen.set(page, all)
    }
  }

  async onEnd(result: FullResult): Promise<{ status?: FullResult['status'] } | undefined> {
    const lines: string[] = []
    const flaky = this.suite.allTests().filter(t => t.outcome() === 'flaky')
    if (flaky.length) {
      lines.push('### Flaky: passed only on a retry', '')
      for (const t of flaky) lines.push(`- ${t.titlePath().filter(Boolean).join(' › ')}`)
      lines.push('', 'Open a `flaky` issue for each (Test Strategy section 8.3).', '')
    }

    let stale: { page: string; rule: string }[] = []
    if (!this.filtered && result.status === 'passed') {
      const known = JSON.parse(readFileSync(new URL('../a11y-known.json', import.meta.url), 'utf8'))
      // Only for pages this run visited: another project may visit the rest.
      stale = known.filter(
        (k: { page: string; rule: string }) =>
          this.seen.has(k.page) && !this.seen.get(k.page)!.has(k.rule),
      )
    }
    if (stale.length) {
      lines.push('### Fixed: delete these from e2e/a11y-known.json', '')
      for (const k of stale) lines.push(`- ${k.page}: ${k.rule}`)
      lines.push('')
    }

    if (lines.length) {
      const text = lines.join('\n')
      console.log(`\n${text}`)
      if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, text)
    }
    return stale.length ? { status: 'failed' } : undefined
  }
}
