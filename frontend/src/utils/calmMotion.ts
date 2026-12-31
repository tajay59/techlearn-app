/** Whether the reader asked their device for less motion. A block then shows
 *  its end state at once: nothing slides, drifts, pulses or starts by itself. */
export const calmMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches
