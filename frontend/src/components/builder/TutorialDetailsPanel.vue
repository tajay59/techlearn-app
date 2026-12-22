<script setup lang="ts">
// A tutorial's details: title, address, track, difficulty, tags and
// description (PRD BLD-1, test finding TPF-1). They aren't part of the page
// tree or its versions: saving here changes the tutorial at once. The rules
// are the server's (services/tutorial-svc/utils/details.py); this panel only
// explains them. Colours are hex values because the app builds Vuetify without
// its colour classes (theme.utilities in main.ts).
import { computed, reactive, ref, watch } from 'vue'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { useTutorialStore, type TutorialUpdate } from '@/stores/tutorial'
import { slugify } from '@/utils/slugify'
import type { Track, Tutorial, TutorialDifficulty } from '@/types/tutorial'

const open = defineModel<boolean>({ required: true })

const auth = useAuthStore()
const tutorialStore = useTutorialStore()
const tutorial = computed(() => tutorialStore.current)

const DIFFICULTIES: { title: string; value: TutorialDifficulty }[] = [
  { title: 'Beginner', value: 'beginner' },
  { title: 'Intermediate', value: 'intermediate' },
  { title: 'Advanced', value: 'advanced' },
]
const MAX_TAGS = 10

const form = reactive({
  title: '',
  slug: '',
  category: null as string | null,
  difficulty: null as TutorialDifficulty | null,
  tags: [] as string[],
  description: '',
})
type Field = keyof typeof form
const errors = ref<Partial<Record<Field, string>>>({})
const problem = ref('')
const loading = ref(false)
const saving = ref(false)
const saved = ref(false)

const tracks = ref<Track[]>([])
const tracksFailed = ref(false)

const isPublished = computed(() => tutorial.value?.status === 'published')
const addressFixed = computed(() => {
  const t = tutorial.value
  return !!t && (t.status === 'published' || !!t.published_at || !!t.published_version_id)
})
const readOnly = computed(
  () => tutorial.value?.status !== 'draft' && !auth.hasRole('editor', 'admin'),
)

const trackItems = computed(() => {
  const items = tracks.value.map(t => ({ title: t.name, value: t.name }))
  // Older tutorials have a track typed as free text: show it, don't drop it.
  const current = tutorial.value?.category
  if (current && !items.some(i => i.value.toLowerCase() === current.toLowerCase())) {
    items.push({
      title: tracks.value.length ? `${current} (not in the track list)` : current,
      value: current,
    })
  }
  return items
})

/** The fields that differ from the stored tutorial, as the server takes them. */
const changes = computed<TutorialUpdate>(() => {
  const t = tutorial.value
  if (!t) return {}
  const body: TutorialUpdate = {}
  if (form.title.trim() !== t.title) body.title = form.title.trim()
  if (!addressFixed.value && form.slug.trim() !== t.slug) body.slug = form.slug.trim()
  if ((form.category ?? '') !== (t.category ?? '')) body.category = form.category ?? ''
  if (form.difficulty !== (t.metadata?.difficulty ?? null))
    body.metadata = { difficulty: form.difficulty }
  if (JSON.stringify(form.tags) !== JSON.stringify(t.tags ?? [])) body.tags = [...form.tags]
  if (form.description.trim() !== (t.description ?? '')) body.description = form.description.trim()
  return body
})
const dirty = computed(
  () => !readOnly.value && !loading.value && Object.keys(changes.value).length > 0,
)

function fill() {
  const t = tutorial.value
  form.title = t?.title ?? ''
  form.slug = t?.slug ?? ''
  form.category = t?.category || null
  form.difficulty = t?.metadata?.difficulty ?? null
  form.tags = [...(t?.tags ?? [])]
  form.description = t?.description ?? ''
  errors.value = {}
  problem.value = ''
}

async function loadTracks() {
  tracksFailed.value = false
  try {
    tracks.value = (await api.get<Track[]>('/tracks')).data
  } catch {
    tracksFailed.value = true
  }
}

// The status decides what the panel allows and warns about, and a reviewer or
// admin may have changed it since the builder opened: load it again.
async function refresh() {
  const id = tutorial.value?.id
  if (!id) return
  loading.value = true
  try {
    const { data } = await api.get<Tutorial>(`/tutorials/${id}`)
    if (tutorialStore.current?.id === id) tutorialStore.current = data
    fill()
  } catch {
    problem.value = 'The latest details could not be loaded. Close this and try again.'
  } finally {
    loading.value = false
  }
}

watch(open, isOpen => {
  if (!isOpen) return
  fill()
  refresh()
  loadTracks()
})

// Typing in a field clears the message under it.
for (const field of Object.keys(form) as Field[]) {
  watch(
    () => form[field],
    () => {
      delete errors.value[field]
    },
  )
}

function showRefusal(err: any) {
  const detail = err?.response?.data?.detail
  if (Array.isArray(detail)) {
    for (const item of detail) {
      // loc is ["body", "slug"], or ["body", "metadata", "difficulty"].
      const field = (item.loc ?? []).find(
        (part: unknown) => typeof part === 'string' && part in form,
      ) as Field | undefined
      const text = String(item.msg ?? '').replace(/^Value error, /, '')
      if (field) errors.value[field] ??= text
      else problem.value ||= text
    }
  } else if (typeof detail === 'string') {
    problem.value = detail
  }
  if (!problem.value && !Object.keys(errors.value).length) {
    problem.value = 'The details were not saved. Try again.'
  }
}

async function save() {
  const id = tutorial.value?.id
  if (!id || !dirty.value || saving.value) return
  errors.value = {}
  problem.value = ''
  if (!form.title.trim()) {
    errors.value.title = 'Enter a title'
    return
  }
  saving.value = true
  try {
    await tutorialStore.update(id, changes.value)
    saved.value = true
    open.value = false
  } catch (err) {
    showRefusal(err)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <!-- persistent: a click outside or Escape doesn't throw away changes -->
  <VDialog
    v-model="open"
    max-width="640"
    scrollable
    :persistent="dirty || saving"
    aria-labelledby="tutorial-details-title"
  >
    <VCard rounded="lg" :loading="loading">
      <VCardTitle id="tutorial-details-title" class="pt-5 px-6">Tutorial details</VCardTitle>

      <VCardText class="px-6 pt-2 pb-4">
        <VAlert
          v-if="readOnly"
          type="info"
          color="#1d4ed8"
          variant="tonal"
          density="compact"
          class="mb-5"
        >
          This tutorial has been submitted, so only editors and admins can change its details. You
          can change them again if it goes back to draft.
        </VAlert>
        <VAlert
          v-else-if="isPublished"
          type="warning"
          color="#b45309"
          variant="tonal"
          density="compact"
          class="mb-5"
        >
          This tutorial is published. Readers see these changes as soon as you save.
        </VAlert>
        <VAlert
          v-if="problem"
          type="error"
          color="#b91c1c"
          variant="tonal"
          density="compact"
          class="mb-5"
          >{{ problem }}</VAlert
        >

        <div class="flex flex-col gap-4">
          <VTextField
            v-model="form.title"
            label="Title"
            variant="outlined"
            density="comfortable"
            maxlength="200"
            :readonly="readOnly || loading"
            :error-messages="errors.title"
          />

          <VTextField
            v-model="form.slug"
            label="Web address"
            prefix="/tutorial/"
            variant="outlined"
            density="comfortable"
            maxlength="100"
            :readonly="readOnly || addressFixed || loading"
            :error-messages="errors.slug"
            persistent-hint
            :hint="
              addressFixed
                ? 'Fixed: the tutorial has been published, and other pages link to this address.'
                : 'Small letters, digits and hyphens. It can\'t change after the tutorial is first published.'
            "
          >
            <template v-if="!readOnly && !addressFixed" #append-inner>
              <VBtn
                size="small"
                variant="text"
                :disabled="!slugify(form.title)"
                @click="form.slug = slugify(form.title)"
                >Use title</VBtn
              >
            </template>
          </VTextField>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <VSelect
              v-model="form.category"
              :items="trackItems"
              label="Track"
              variant="outlined"
              density="comfortable"
              :clearable="!readOnly"
              :readonly="readOnly || loading"
              :error-messages="
                errors.category ?? (tracksFailed ? 'The tracks could not be loaded' : undefined)
              "
            />
            <VSelect
              v-model="form.difficulty"
              :items="DIFFICULTIES"
              label="Difficulty"
              variant="outlined"
              density="comfortable"
              :clearable="!readOnly"
              :readonly="readOnly || loading"
              :error-messages="errors.difficulty"
            />
          </div>

          <VCombobox
            v-model="form.tags"
            label="Tags"
            variant="outlined"
            density="comfortable"
            multiple
            chips
            :closable-chips="!readOnly"
            :delimiters="[',']"
            :readonly="readOnly || loading"
            hide-no-data
            menu-icon=""
            :error-messages="errors.tags"
            persistent-hint
            :hint="`Press Enter after each tag. At most ${MAX_TAGS}.`"
          />

          <VTextarea
            v-model="form.description"
            label="Description"
            variant="outlined"
            density="comfortable"
            rows="3"
            auto-grow
            maxlength="2000"
            counter="2000"
            :readonly="readOnly || loading"
            :error-messages="errors.description"
          />
        </div>
      </VCardText>

      <VCardActions class="px-6 pb-5">
        <VSpacer />
        <VBtn variant="text" :disabled="saving" @click="open = false">{{
          dirty ? 'Discard changes' : 'Close'
        }}</VBtn>
        <VBtn
          v-if="!readOnly"
          color="#111827"
          variant="flat"
          :disabled="!dirty"
          :loading="saving"
          @click="save"
        >
          {{ isPublished ? 'Save and update live page' : 'Save details' }}
        </VBtn>
      </VCardActions>
    </VCard>
  </VDialog>

  <VSnackbar v-model="saved" color="#15803d" :timeout="3000">Details saved</VSnackbar>
</template>
