// The sites simulation blocks may frame (Security model SD-7), fetched once and
// shared: the builder warns as the author types, and the admin settings page
// edits the list.
import { ref } from 'vue'
import api from '@/composables/useApi'

export interface SimulationSites {
  sites: string[]
  is_default: boolean
}

const sites = ref<string[] | null>(null)
const isDefault = ref(false)
let loading: Promise<void> | null = null

function apply(data: SimulationSites) {
  sites.value = data.sites
  isDefault.value = data.is_default
}

export function useSimulationSites() {
  if (!sites.value && !loading) {
    loading = api
      .get<SimulationSites>('/tutorials/simulation-sites')
      .then(res => apply(res.data))
      .catch(() => {
        /* no warning without the list; the save check still applies */
      })
      .finally(() => {
        loading = null
      })
  }
  async function save(next: string[]) {
    const res = await api.put<SimulationSites>('/tutorials/simulation-sites', { sites: next })
    apply(res.data)
  }
  return { sites, isDefault, save }
}
