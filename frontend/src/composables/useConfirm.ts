// Asks before something that can't be undone (design brief 5.4). The question is
// shown by ConfirmHost.vue, in the app shell.
//
//   const confirm = useConfirm()
//   if (await confirm({ title: 'Delete it?', message: '…', accept: 'Delete' })) …

import { shallowRef } from 'vue'

export interface ConfirmQuestion {
  title: string
  message: string
  /** The button that goes ahead: a verb. */
  accept: string
  cancel?: string
  /** Going ahead destroys something: the button is red, and Cancel has the focus. */
  danger?: boolean
}

export interface OpenQuestion extends ConfirmQuestion {
  answer: (yes: boolean) => void
}

/** The question on the screen, if there is one. */
export const openQuestion = shallowRef<OpenQuestion | null>(null)

/** Whether some page may ask, so that the app shell loads the host. */
export const confirmUsed = shallowRef(false)

/** Asks, and resolves to true only if the person pressed the accept button. */
function ask(question: ConfirmQuestion): Promise<boolean> {
  openQuestion.value?.answer(false) // a second question answers the first with no
  return new Promise(resolve => {
    const open: OpenQuestion = {
      ...question,
      answer: yes => {
        if (openQuestion.value === open) openQuestion.value = null
        resolve(yes)
      },
    }
    openQuestion.value = open
  })
}

export function useConfirm() {
  confirmUsed.value = true
  return ask
}
