import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { openQuestion } from '@/composables/useConfirm'
import { useAuthStore } from '@/stores/auth'
import EditPage from './[id].vue'

const ID = '0123456789abcdef01234567'
vi.mock('vue-router', async original => ({
  ...(await original<object>()),
  useRoute: () => ({ params: { id: ID }, query: {} }),
  useRouter: () => ({ replace: vi.fn() }),
  onBeforeRouteLeave: vi.fn(),
}))

const series = (version: number, title: string) => ({
  id: ID,
  slug: 'circuits',
  author_id: 'u1',
  author_gone: false,
  status: 'draft',
  workflow: {},
  version_number: version,
  version_id: `v${version}`,
  content: {
    title,
    summary: '',
    what_you_build: '',
    difficulty: null,
    track_id: null,
    cover_asset_id: null,
  },
  items: [],
})
const editedMeanwhile = {
  response: {
    status: 409,
    data: { type: 'https://example.org/problems/edited-meanwhile', status: 409, detail: 'Newer' },
  },
}

let page: VueWrapper
let server: () => Promise<unknown>
const put = () => vi.mocked(api.put)

beforeEach(async () => {
  setActivePinia(createPinia())
  useAuthStore().$patch({ user: { id: 'u1', role: 'author' } } as never)
  server = async () => ({ data: series(1, 'Circuits') })
  vi.spyOn(api, 'put').mockResolvedValue({ data: { version_id: 'v2', version_number: 2 } })
  vi.spyOn(api, 'get').mockImplementation(((url: string) =>
    url === '/tracks' ? Promise.resolve({ data: [] }) : server()) as never)
  page = shallowMount(EditPage)
  await flushPromises()
})
afterEach(() => page.unmount())

const title = () => page.find<HTMLInputElement>('form input')
const button = (text: string) => page.findAll('button').find(b => b.text().includes(text))
async function save() {
  await page.find('form').trigger('submit')
  await flushPromises()
}
const base = () => (put().mock.lastCall![1] as { base_version_number: number }).base_version_number

it('keeps what was typed while a save was under way', async () => {
  let arrive!: (answer: object) => void
  put().mockReturnValueOnce(new Promise(done => (arrive = done)) as never)
  await title().setValue('Circuits 1')
  await page.find('form').trigger('submit')
  await title().setValue('Circuits 1 and 2')
  server = async () => ({ data: series(2, 'Circuits 1') })
  arrive({ data: { version_id: 'v2', version_number: 2 } })
  await flushPromises()
  expect(title().element.value).toBe('Circuits 1 and 2')
  expect(page.text()).toContain('Saved as version 2.')
  expect(page.text()).not.toContain('No unsaved changes.')
})

it('reports a save as done even if the page cannot be read again', async () => {
  await title().setValue('Circuits 1')
  server = () => Promise.reject(new Error('offline'))
  await save()
  expect(page.text()).toContain('Saved as version 2.')
  expect(page.text()).toContain('No unsaved changes.')
  await title().setValue('Circuits 2')
  await save()
  expect(base()).toBe(2)
})

it('does not save over a version that came right after its own', async () => {
  await title().setValue('Mine')
  server = async () => ({ data: series(3, 'Theirs') })
  await save()
  await title().setValue('Mine again')
  await save()
  expect(base()).toBe(2)
})

it('keeps the text when someone else saved, and offers both ways on', async () => {
  await title().setValue('Mine')
  put().mockRejectedValueOnce(editedMeanwhile)
  server = async () => ({ data: series(5, 'Theirs') })
  await save()
  expect(title().element.value).toBe('Mine')
  expect(page.find('[role=alert]').text()).toContain('version 5')

  // A failure of another kind leaves the choice there
  put().mockRejectedValueOnce(new Error('offline'))
  await button('Save mine on top')!.trigger('click')
  await flushPromises()
  await button('Save mine on top')!.trigger('click')
  await flushPromises()
  expect(base()).toBe(5)
  expect(button('Save mine on top')).toBeUndefined()
})

it('asks before the newer version replaces the text', async () => {
  await title().setValue('Mine')
  put().mockRejectedValueOnce(editedMeanwhile)
  server = async () => ({ data: series(5, 'Theirs') })
  await save()
  await button('Load version 5')!.trigger('click')
  openQuestion.value!.answer(false)
  await flushPromises()
  expect(title().element.value).toBe('Mine')
  await button('Load version 5')!.trigger('click')
  openQuestion.value!.answer(true)
  await flushPromises()
  expect(title().element.value).toBe('Theirs')
})

it('the author can take it back, and hears when the form is newer than what is reviewed', async () => {
  page.unmount()
  const inReview = { ...series(2, 'Circuits'), status: 'in_review' }
  server = async () => ({ data: { ...inReview, workflow: { review_version_id: 'v2' } } })
  page = shallowMount(EditPage)
  await flushPromises()
  expect(page.text()).not.toContain('saved after the version')
  page.unmount()

  server = async () => ({ data: { ...inReview, workflow: { review_version_id: 'v1' } } })
  page = shallowMount(EditPage)
  await flushPromises()
  expect(page.text()).toContain('saved after the version under review')
  vi.spyOn(api, 'post').mockResolvedValue({ data: { status: 'draft' } })
  await button('Take it back')!.trigger('click')
  await flushPromises()
  expect(api.post).toHaveBeenCalledWith(`/series/${ID}/withdraw`, undefined)
})
