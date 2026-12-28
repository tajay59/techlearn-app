import { afterEach, expect, it } from 'vitest'
import { confirmUsed, openQuestion, useConfirm } from './useConfirm'

const question = { title: 'Delete it?', message: 'It is gone for good.', accept: 'Delete' }
afterEach(() => openQuestion.value?.answer(false))

it('answers with what the person pressed', async () => {
  const confirm = useConfirm()
  expect(confirmUsed.value).toBe(true)
  for (const said of [true, false]) {
    const answer = confirm(question)
    expect(openQuestion.value).toMatchObject(question)
    openQuestion.value!.answer(said)
    expect(await answer).toBe(said)
    expect(openQuestion.value).toBeNull()
  }
})

it('takes a second question as a no to the first', async () => {
  const confirm = useConfirm()
  const first = confirm(question)
  const second = confirm({ ...question, title: 'Delete the other?' })
  expect(await first).toBe(false)
  expect(openQuestion.value?.title).toBe('Delete the other?')
  openQuestion.value!.answer(true)
  expect(await second).toBe(true)
})
