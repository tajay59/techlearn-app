import { expect, it } from 'vitest'
import { countCaptions, toWebVtt } from './captions'

const VTT = 'WEBVTT\n\n00:01.000 --> 00:03.500 line:0\nConnect the red wire\n'

it('keeps a WebVTT file, whatever its line ends', () => {
  expect(toWebVtt(`\uFEFF${VTT.replace(/\n/g, '\r\n')}`)).toBe(VTT)
  expect(countCaptions(VTT)).toBe(1)
})

it('turns a SubRip file into WebVTT', () => {
  const srt =
    '1\n00:00:01,000 --> 00:00:03,500\nConnect the red wire, first\n\n2\n01:00:04,000 --> 01:00:05,000\nThen the black one\n'
  const vtt = toWebVtt(srt)
  expect(vtt).toBe(
    'WEBVTT\n\n1\n00:00:01.000 --> 00:00:03.500\nConnect the red wire, first\n\n2\n01:00:04.000 --> 01:00:05.000\nThen the black one\n',
  )
  expect(countCaptions(vtt!)).toBe(2)
})

it.each(['', 'WEBVTT\n', 'Just some notes\n00:01 --> later'])('refuses %j', text => {
  expect(toWebVtt(text)).toBeNull()
  expect(countCaptions(undefined)).toBe(0)
})
