import type { PollProps } from '@/types/blocks'

export interface PollOption {
  id: string
  text: string
}
export type ResultsVisibility = 'everyone' | 'voters' | 'nobody'

/** tutorial-svc refuses a page with more (MAX_OPTIONS in utils/polls.py), and
 *  counts only the first ones of a poll saved before that. */
export const MAX_POLL_OPTIONS = 50

const isOption = (value: unknown): value is PollOption =>
  typeof value === 'object' && value !== null && 'id' in value

/**
 * A poll's options with their IDs, which votes are counted by.
 *
 * They are stored as texts, which is what the previous release reads, with the
 * IDs beside them in `choices`. An option without one gets `o1`, `o2` … by its
 * place. tutorial-svc applies the same rules (utils/polls.py);
 * tests/contracts/poll-options.json holds both to them.
 */
export function pollOptions(props: PollProps): PollOption[] {
  const first = (list: unknown): unknown[] =>
    Array.isArray(list) ? list.slice(0, MAX_POLL_OPTIONS) : []
  const options = first(props.options)
  const free = first(props.choices).filter(isOption)
  const taken = new Set(free.map(choice => String(choice.id)))
  return options.map((option, index) => {
    if (isOption(option)) return { id: String(option.id), text: String(option.text ?? '') }
    const text = String(option ?? '')
    const match = free.findIndex(choice => choice.text === option)
    if (match >= 0) return { id: String(free.splice(match, 1)[0].id), text }
    let place = index + 1
    while (taken.has(`o${place}`)) place++
    taken.add(`o${place}`)
    return { id: `o${place}`, text }
  })
}

/** The props that store these options, for this release and the previous one. */
export function storedOptions(options: PollOption[]): Pick<PollProps, 'options' | 'choices'> {
  return { options: options.map(o => o.text), choices: options.map(o => ({ ...o })) }
}

/** An ID that no option of this poll had before: a removed one's votes must not
 *  come back with a new option. */
export const newOptionId = (): string => crypto.randomUUID().slice(0, 13)

/** Who sees the results. Older polls only said whether voters do. */
export function resultsVisibility(props: PollProps): ResultsVisibility {
  const chosen = props.results_visibility
  if (chosen === 'everyone' || chosen === 'voters' || chosen === 'nobody') return chosen
  return props.show_results_after === false ? 'nobody' : 'voters'
}
