<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/composables/useApi'
import { useToast } from '@/composables/useToast'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import BannersPanel from '@/components/admin/BannersPanel.vue'
import FontPairingsPanel from '@/components/admin/FontPairingsPanel.vue'
import SimulationSitesPanel from '@/components/admin/SimulationSitesPanel.vue'

const TABS = [
  { key: 'site', label: 'Site' },
  { key: 'banners', label: 'Featured Banners' },
  { key: 'font-pairings', label: 'Font Pairings' },
  { key: 'simulation-sites', label: 'Simulation Sites' },
] as const
const activeTab = ref<(typeof TABS)[number]['key']>('site')

const siteSettings = ref({
  site_name: '',
  site_description: '',
  open_registration: true,
  video_max_upload_mb: 500,
})

const bannersPanel = ref<InstanceType<typeof BannersPanel> | null>(null)
const bannersDirty = computed(() => !!bannersPanel.value?.dirty)
const bannersBusy = computed(() => !!(bannersPanel.value?.saving || bannersPanel.value?.uploading))

const loading = ref(true)
const saving = ref(false)
const toast = useToast()

function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3000 })
}

onMounted(async () => {
  try {
    const { data } = await api.get('/settings')
    const { site_name, site_description, open_registration, video_max_upload_mb } = data
    if (site_name !== undefined) siteSettings.value.site_name = site_name
    if (site_description !== undefined) siteSettings.value.site_description = site_description
    if (open_registration !== undefined) siteSettings.value.open_registration = open_registration
    if (video_max_upload_mb !== undefined)
      siteSettings.value.video_max_upload_mb = video_max_upload_mb
  } catch {
    /* ignore */
  } finally {
    loading.value = false
  }
})

async function save() {
  saving.value = true
  try {
    await api.put('/settings', siteSettings.value)
    showToast('Settings saved', 'ok')
  } catch {
    showToast('Failed to save', 'err')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <AdminLayout title="Platform Settings">
    <template #actions>
      <button
        v-if="activeTab === 'banners' && bannersDirty"
        type="button"
        class="btn btn-primary"
        :disabled="bannersBusy"
        @click="bannersPanel?.save()"
      >
        {{
          bannersPanel?.uploading ? 'Uploading…' : bannersPanel?.saving ? 'Saving…' : 'Save banners'
        }}
      </button>
      <button
        v-if="activeTab === 'site'"
        type="submit"
        form="site"
        class="btn btn-primary"
        :disabled="saving || loading"
      >
        {{ saving ? 'Saving…' : 'Save changes' }}
      </button>
    </template>

    <div class="mb-6 flex gap-6 overflow-x-auto border-b border-b-border">
      <button
        v-for="tab in TABS"
        :key="tab.key"
        type="button"
        class="tab"
        :aria-pressed="activeTab === tab.key"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
        <span
          v-if="tab.key === 'banners' && bannersDirty"
          class="size-2 rounded-full bg-st-warning"
          role="img"
          aria-label="Unsaved changes"
          title="Unsaved changes"
        />
      </button>
    </div>

    <template v-if="activeTab === 'site'">
      <div v-if="loading" role="status" aria-label="Loading" class="max-w-3xl space-y-4">
        <div v-for="n in 4" :key="n" class="skeleton h-10" />
      </div>
      <form v-else id="site" class="max-w-3xl space-y-6" @submit.prevent="save">
        <h2 class="display text-[17px] font-semibold">Site Settings</h2>
        <div class="grid gap-5 sm:grid-cols-2">
          <div>
            <label class="field-label" for="site-name">Site Name</label>
            <input id="site-name" v-model="siteSettings.site_name" type="text" class="field" />
          </div>
          <div>
            <label class="field-label" for="site-video">Video Upload Limit (MB)</label>
            <input
              id="site-video"
              v-model.number="siteSettings.video_max_upload_mb"
              type="number"
              min="1"
              max="2000"
              required
              class="field"
              aria-describedby="site-video-note"
            />
            <p id="site-video-note" class="mt-1.5 text-[12.5px] text-b-muted">
              At most 2000. Counts for new uploads.
            </p>
          </div>
          <div class="sm:col-span-2">
            <label class="field-label" for="site-description">Site Description</label>
            <textarea
              id="site-description"
              v-model="siteSettings.site_description"
              rows="2"
              class="field resize-none"
            />
          </div>
        </div>
        <label class="flex cursor-pointer items-center gap-2.5 text-[14px]">
          <input
            v-model="siteSettings.open_registration"
            type="checkbox"
            class="size-[18px] accent-brand"
          />
          <span
            ><span class="font-medium">Open registration</span>
            <span class="text-b-muted"> (anyone can sign up)</span></span
          >
        </label>
        <p class="border-t border-b-border pt-5 text-[14px] text-b-muted">
          The brand colour, corners and site font are on the
          <RouterLink to="/admin/theme" class="link">Theme page</RouterLink>.
        </p>
      </form>
    </template>

    <!-- Kept while another tab is open: it has the unsaved changes -->
    <BannersPanel v-show="activeTab === 'banners'" ref="bannersPanel" />
    <FontPairingsPanel v-if="activeTab === 'font-pairings'" />
    <SimulationSitesPanel v-if="activeTab === 'simulation-sites'" />
  </AdminLayout>
</template>
