import { expect, it } from 'vitest'
import { textStyle } from './textStyle'

it('goes from the phone’s value to the tablet’s to the computer’s', () => {
  const config = { typography: { fontSize: { desktop: '40px', tablet: '30px' } } }
  const size = (at: 'desktop' | 'tablet' | 'mobile') => textStyle(config, at).fontSize
  expect([size('desktop'), size('tablet'), size('mobile')]).toEqual(['40px', '30px', '30px'])
})

it('uses the sizes, the corners and the opacity the panel sets, in per cent', () => {
  expect(
    textStyle(
      {
        layout: { maxWidth: { desktop: '20rem' }, minHeight: '4rem', overflow: 'hidden' },
        appearance: { opacity: 50, borderTopLeftRadius: '8px' },
      },
      'mobile',
    ),
  ).toEqual({
    maxWidth: '20rem',
    minHeight: '4rem',
    overflow: 'hidden',
    opacity: '0.5',
    borderTopLeftRadius: '8px',
  })
  expect(textStyle({ appearance: { opacity: 0 } }, 'desktop')).toEqual({ opacity: '0' })
})

it('never lays a text over the page', () => {
  expect(textStyle({ layout: { position: 'fixed', zIndex: 9999 } }, 'desktop')).toEqual({})
  expect(textStyle(undefined, 'desktop')).toEqual({})
})
