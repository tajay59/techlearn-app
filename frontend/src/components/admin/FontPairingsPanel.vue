<script setup lang="ts">
// Which fonts go well together: what the builder's font picker suggests.
import { computed, onMounted, ref } from 'vue'
import DataTable from '@/components/admin/DataTable.vue'
import { useToast } from '@/composables/useToast'
import { useFontPairingStore } from '@/stores/fontPairing'
import { apiErrorMessage } from '@/utils/apiError'
import { FONT_OPTIONS, droppedFont, fontName, loadAllFonts } from '@/utils/tutorialFonts'

const toast = useToast()
function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3000 })
}

const pairingStore = useFontPairingStore()
const newPairing = ref({ font_a: '', font_b: '', score: 80 })
const addingPairing = ref(false)
const editScoreMap = ref<Record<string, number>>({})
const deleteConfirm = ref<string | null>(null)
const pairingSaving = ref<Record<string, boolean>>({})

const sortedPairs = computed(() => [...pairingStore.pairs].sort((a, b) => b.score - a.score))

async function addPairing() {
  if (!newPairing.value.font_a || !newPairing.value.font_b) return
  addingPairing.value = true
  try {
    await pairingStore.createPair(
      newPairing.value.font_a,
      newPairing.value.font_b,
      newPairing.value.score,
    )
    newPairing.value = { font_a: '', font_b: '', score: 80 }
    showToast('Pairing added', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Failed to add pairing', 'err')
  } finally {
    addingPairing.value = false
  }
}

async function saveScore(id: string) {
  const score = editScoreMap.value[id]
  if (score === undefined) return
  pairingSaving.value[id] = true
  try {
    await pairingStore.updatePairScore(id, score)
    delete editScoreMap.value[id]
    showToast('Score updated', 'ok')
  } catch {
    showToast('Failed to update score', 'err')
  } finally {
    delete pairingSaving.value[id]
  }
}

async function deletePairing(id: string) {
  try {
    await pairingStore.deletePair(id)
    deleteConfirm.value = null
    showToast('Pairing removed', 'ok')
  } catch {
    showToast('Failed to delete', 'err')
  }
}

const columns = [
  { key: 'a', label: 'Font A', class: 'sm:w-1/3' },
  { key: 'b', label: 'Font B', class: 'sm:w-1/3' },
  { key: 'score', label: 'Score' },
  { key: 'actions', label: 'Actions', quiet: true, class: 'sm:text-right' },
]

onMounted(() => {
  loadAllFonts()
  pairingStore.fetchPairs()
})
</script>

<template>
  <div class="max-w-4xl space-y-9">
    <section aria-labelledby="add-pair">
      <h2 id="add-pair" class="display mb-3 text-[17px] font-semibold">Add Font Pairing</h2>
      <form class="flex flex-wrap items-end gap-3" @submit.prevent="addPairing">
        <div class="min-w-[180px] flex-1">
          <label class="field-label" for="pair-a">Font A</label>
          <select
            id="pair-a"
            v-model="newPairing.font_a"
            class="field"
            :style="newPairing.font_a ? { fontFamily: newPairing.font_a } : {}"
          >
            <option value="">Select font…</option>
            <option
              v-for="f in FONT_OPTIONS.filter(f => f.value)"
              :key="f.value"
              :value="f.label"
              :style="{ fontFamily: f.value }"
            >
              {{ f.label }}
            </option>
          </select>
        </div>
        <div class="min-w-[180px] flex-1">
          <label class="field-label" for="pair-b">Font B</label>
          <select
            id="pair-b"
            v-model="newPairing.font_b"
            class="field"
            :style="newPairing.font_b ? { fontFamily: newPairing.font_b } : {}"
          >
            <option value="">Select font…</option>
            <option
              v-for="f in FONT_OPTIONS.filter(f => f.value)"
              :key="f.value"
              :value="f.label"
              :style="{ fontFamily: f.value }"
            >
              {{ f.label }}
            </option>
          </select>
        </div>
        <div class="w-28">
          <label class="field-label" for="pair-score">Score (0–100)</label>
          <input
            id="pair-score"
            v-model.number="newPairing.score"
            type="number"
            min="0"
            max="100"
            class="field"
          />
        </div>
        <button
          type="submit"
          class="btn btn-primary !min-h-10"
          :disabled="!newPairing.font_a || !newPairing.font_b || addingPairing"
        >
          {{ addingPairing ? 'Adding…' : 'Add' }}
        </button>
      </form>
    </section>

    <section aria-labelledby="all-pairs">
      <h2 id="all-pairs" class="display mb-3 text-[17px] font-semibold">
        All Pairings <span class="count ml-1">{{ sortedPairs.length }}</span>
      </h2>
      <DataTable
        label="All Pairings"
        :columns="columns"
        :rows="sortedPairs"
        row-key="id"
        :loading="!pairingStore.loaded"
      >
        <template #empty>No pairings yet — add one above.</template>
        <template #cell-a="{ row }">
          <span class="text-[15px]" :style="{ fontFamily: row.font_a }">{{
            fontName(row.font_a)
          }}</span>
          <span v-if="droppedFont(row.font_a)" class="ml-1.5 text-[13px] text-st-warning">
            (no longer offered)
          </span>
        </template>
        <template #cell-b="{ row }">
          <span class="text-[15px]" :style="{ fontFamily: row.font_b }">{{
            fontName(row.font_b)
          }}</span>
          <span v-if="droppedFont(row.font_b)" class="ml-1.5 text-[13px] text-st-warning">
            (no longer offered)
          </span>
        </template>
        <template #cell-score="{ row }">
          <form
            v-if="editScoreMap[row.id] !== undefined"
            class="flex items-center gap-1"
            @submit.prevent="saveScore(row.id)"
          >
            <input
              v-model.number="editScoreMap[row.id]"
              type="number"
              min="0"
              max="100"
              aria-label="Score"
              class="field field-sm !w-18 font-mono"
            />
            <button type="submit" class="btn btn-sm" :disabled="!!pairingSaving[row.id]">
              {{ pairingSaving[row.id] ? '…' : 'Save' }}
            </button>
            <button type="button" class="btn btn-sm btn-quiet" @click="delete editScoreMap[row.id]">
              Cancel
            </button>
          </form>
          <button
            v-else
            type="button"
            class="btn btn-sm font-mono"
            :title="`Change the score of ${fontName(row.font_a)} and ${fontName(row.font_b)}`"
            @click="editScoreMap[row.id] = row.score"
          >
            {{ row.score }}
          </button>
        </template>
        <template #cell-actions="{ row }">
          <span v-if="deleteConfirm === row.id" class="inline-flex items-center gap-1">
            <span class="mr-1 text-[13px] text-b-muted">Sure?</span>
            <button type="button" class="btn btn-sm btn-danger" @click="deletePairing(row.id)">
              Yes
            </button>
            <button type="button" class="btn btn-sm btn-quiet" @click="deleteConfirm = null">
              No
            </button>
          </span>
          <button
            v-else
            type="button"
            class="btn-icon hover:!text-st-danger max-sm:-ml-2"
            :aria-label="`Delete the pairing of ${fontName(row.font_a)} and ${fontName(row.font_b)}`"
            @click="deleteConfirm = row.id"
          >
            <AppIcon icon="delete-outline" size="17" />
          </button>
        </template>
      </DataTable>
    </section>
  </div>
</template>
