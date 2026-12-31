import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import type { AnyBlock } from '@/types/tutorial'
import ViewerFlashcardDeck from './ViewerFlashcardDeck.vue'

const cards = ['one', 'two', 'three'].map(n => ({
  id: n,
  front: `Question ${n}`,
  back: `Answer ${n}`,
}))
const mountDeck = () =>
  mount(ViewerFlashcardDeck, {
    props: {
      block: { id: 'b', type: 'flashcard_deck', props: { cards } } as unknown as AnyBlock,
      tutorialId: '',
    },
    global: {
      plugins: [createVuetify()],
      stubs: {
        AppIcon: true,
        VBtn: { template: '<button><slot /></button>' },
        VChip: { template: '<span><slot /></span>' },
        VProgressLinear: true,
      },
    },
  })

let deck: ReturnType<typeof mountDeck>
beforeEach(() => {
  setActivePinia(createPinia())
  deck = mountDeck()
})

const press = (text: string) =>
  deck
    .findAll('button')
    .find(b => b.text().includes(text))!
    .trigger('click')
/** What can be read and reached: not the face that is turned away. */
const face = () => {
  const open = deck.findAll('.card-face').filter(f => f.attributes('inert') === undefined)
  expect(open).toHaveLength(1)
  return open[0].text()
}

it('keeps the answer from everyone until the card is turned', async () => {
  expect(face()).toContain('Question one')
  await press('Reveal answer')
  expect(face()).toContain('Answer one')
  const turned = deck.find('.card').element
  await press('Still learning')
  expect(face()).toContain('Question two')
  expect(deck.find('.card').element).not.toBe(turned) // nothing turns back
})

it('goes on with a question after the last card, and skips none in a review', async () => {
  const known = async () => {
    await press('Reveal answer')
    await press('Got it')
  }
  await deck.find('[aria-label="Previous card"]').trigger('click')
  expect(face()).toContain('Question three')
  await known()
  expect(face()).toContain('Question one')

  await press('Review only')
  await known()
  expect(face()).toContain('Question two')
  await known()
  expect(deck.text()).toContain('Start over')
})
