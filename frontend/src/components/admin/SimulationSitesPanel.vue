<script setup lang="ts">
// The sites simulation blocks may frame. A tutorial that frames any other site won't save. Each entry also allows its subdomains.
import { computed, ref, watch } from 'vue'
import { useSimulationSites } from '@/composables/useSimulationSites'
import { useToast } from '@/composables/useToast'
import { apiErrorMessage } from '@/utils/apiError'

const toast = useToast()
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
    toast.add({ severity: 'success', summary: 'Simulation sites saved', life: 3000 })
  } catch (err) {
    toast.add({ severity: 'error', summary: apiErrorMessage(err) ?? 'Failed to save', life: 3000 })
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section aria-labelledby="sim-sites" class="max-w-3xl">
    <div class="mb-5 flex flex-wrap items-start justify-between gap-4">
      <div>
        <h2 id="sim-sites" class="display text-[17px] font-semibold">Simulation Sites</h2>
        <p class="mt-1 max-w-[62ch] text-[13.5px] leading-5 text-b-muted">
          Simulation blocks show pages only from these sites, and their subdomains. A tutorial that
          uses any other site won't save.
        </p>
      </div>
      <button type="button" class="btn btn-primary" :disabled="!dirty || saving" @click="saveSites">
        {{ saving ? 'Saving…' : 'Save sites' }}
      </button>
    </div>
    <div class="space-y-4">
      <p v-if="isDefault" class="text-[13.5px] text-b-ink2">
        These are the suggested sites. They apply until you save the list.
      </p>
      <p v-if="!sites" class="text-[13.5px] text-b-muted">Loading…</p>
      <ul
        v-else-if="draft.length"
        class="panel divide-y divide-b-border"
        aria-label="Allowed simulation sites"
      >
        <li v-for="site in draft" :key="site" class="flex items-center gap-2 py-1.5 pl-4 pr-2">
          <span class="flex-1 font-mono text-[13px] break-all">{{ site }}</span>
          <button
            type="button"
            class="btn-icon hover:!text-st-danger"
            :aria-label="`Remove ${site}`"
            @click="remove(site)"
          >
            <AppIcon icon="close" size="17" />
          </button>
        </li>
      </ul>
      <p v-else class="panel px-4 py-8 text-center text-[13.5px] text-b-muted">
        No sites: no simulation can be saved.
      </p>
      <form class="max-w-md" @submit.prevent="add">
        <label for="new-sim-site" class="field-label">Add a site</label>
        <div class="flex gap-2">
          <input
            id="new-sim-site"
            v-model="newSite"
            type="text"
            placeholder="falstad.com"
            autocomplete="off"
            :aria-invalid="addError ? 'true' : undefined"
            aria-describedby="new-sim-site-error"
            class="field font-mono"
          />
          <button type="submit" class="btn !min-h-10">Add</button>
        </div>
        <p id="new-sim-site-error" class="mt-1.5 text-[12.5px] text-st-danger" role="alert">
          {{ addError }}
        </p>
      </form>
    </div>
  </section>
</template>
