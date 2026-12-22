<script setup lang="ts">
// The sites simulation blocks may frame (Security model SD-7). A tutorial that
// frames any other site won't save. Each entry also allows its subdomains.
import { computed, ref, watch } from 'vue'
import { useSimulationSites } from '@/composables/useSimulationSites'

const emit = defineEmits<{ toast: [msg: string, type: 'ok' | 'err'] }>()
const { sites, isDefault, save } = useSimulationSites()

const draft = ref<string[]>([])
watch(
  sites,
  v => {
    if (v) draft.value = [...v]
  },
  { immediate: true },
)

const dirty = computed(() => JSON.stringify(draft.value) !== JSON.stringify(sites.value ?? []))
const newSite = ref('')
const addError = ref('')
const saving = ref(false)

// The same shape the server accepts: a host name, no scheme, path or port.
const HOST =
  /^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]$/

function add() {
  let site = newSite.value.trim().toLowerCase().replace(/\.$/, '')
  // A pasted address keeps only its host.
  if (/^https?:\/\//.test(site)) {
    try {
      site = new URL(site).hostname.replace(/\.$/, '')
    } catch {
      /* checked below */
    }
  }
  if (!HOST.test(site)) {
    addError.value = 'Give a site name such as falstad.com.'
    return
  }
  addError.value = ''
  if (!draft.value.includes(site)) draft.value = [...draft.value, site].sort()
  newSite.value = ''
}

function remove(site: string) {
  draft.value = draft.value.filter(s => s !== site)
}

async function saveSites() {
  saving.value = true
  try {
    await save(draft.value)
    emit('toast', 'Simulation sites saved', 'ok')
  } catch (err: any) {
    const detail = err?.response?.data?.detail
    emit('toast', typeof detail === 'string' ? detail : 'Failed to save', 'err')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
    <div class="px-6 py-4 border-b border-gray-100 flex items-center justify-between gap-4">
      <div>
        <h2 class="text-sm font-semibold text-gray-900">Simulation Sites</h2>
        <p class="text-xs text-gray-500 mt-0.5">
          Simulation blocks show pages only from these sites, and their subdomains. A tutorial that
          uses any other site won't save.
        </p>
      </div>
      <button
        :disabled="!dirty || saving"
        class="shrink-0 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
        :class="
          !dirty || saving
            ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
            : 'bg-gray-900 text-white hover:bg-gray-700'
        "
        @click="saveSites"
      >
        {{ saving ? 'Saving…' : 'Save sites' }}
      </button>
    </div>
    <div class="p-6 space-y-4">
      <p v-if="isDefault" class="text-xs text-gray-600">
        These are the suggested sites. They apply until you save the list.
      </p>
      <p v-if="!sites" class="text-xs text-gray-500">Loading…</p>
      <ul
        v-else-if="draft.length"
        class="flex flex-wrap gap-2"
        aria-label="Allowed simulation sites"
      >
        <li
          v-for="site in draft"
          :key="site"
          class="flex items-center gap-1 pl-3 pr-1 py-1 rounded-full border border-gray-200 text-sm text-gray-800"
        >
          {{ site }}
          <button
            type="button"
            class="w-6 h-6 rounded-full text-gray-500 hover:bg-gray-100 hover:text-gray-900"
            :aria-label="`Remove ${site}`"
            @click="remove(site)"
          >
            ×
          </button>
        </li>
      </ul>
      <p v-else class="text-xs text-gray-600">No sites: no simulation can be saved.</p>
      <form class="flex flex-col gap-1.5 max-w-md" @submit.prevent="add">
        <label for="new-sim-site" class="text-xs font-medium text-gray-600">Add a site</label>
        <div class="flex gap-2">
          <input
            id="new-sim-site"
            v-model="newSite"
            type="text"
            placeholder="falstad.com"
            autocomplete="off"
            :aria-invalid="addError ? 'true' : undefined"
            aria-describedby="new-sim-site-error"
            class="flex-1 px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
          />
          <button
            type="submit"
            class="px-4 py-2 rounded-lg text-sm font-medium border border-gray-300 hover:bg-gray-50"
          >
            Add
          </button>
        </div>
        <p id="new-sim-site-error" class="text-xs text-red-600" role="alert">{{ addError }}</p>
      </form>
    </div>
  </section>
</template>
