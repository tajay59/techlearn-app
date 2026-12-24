<template>
  <v-dialog
    :model-value="modelValue"
    max-width="860"
    scrollable
    @update:model-value="emit('update:modelValue', $event)"
  >
    <v-card class="fpe-card">
      <!-- Header -->
      <v-card-title class="fpe-header">
        <AppIcon icon="font_download" class="fpe-icon" />
        <span class="fpe-title">Font Pairing Explorer</span>
        <v-spacer />
        <v-btn icon density="compact" variant="text" @click="emit('update:modelValue', false)">
          <AppIcon icon="close" size="18" />
        </v-btn>
      </v-card-title>

      <v-divider />

      <!-- Fonts aren't versioned; the server applies the rule (utils/details.py) -->
      <VAlert
        v-if="readOnly"
        type="info"
        color="#1d4ed8"
        variant="tonal"
        density="compact"
        class="mx-5 my-3 flex-none"
      >
        This tutorial has been submitted, so only editors and admins can change its fonts.
      </VAlert>
      <VAlert
        v-else-if="tutorialStore.current?.status === 'published'"
        type="warning"
        color="#b45309"
        variant="tonal"
        density="compact"
        class="mx-5 my-3 flex-none"
      >
        This tutorial is published. Readers see new fonts as soon as you apply them.
      </VAlert>

      <!-- Controls -->
      <div class="fpe-controls">
        <v-autocomplete
          v-model="selectedFont"
          :items="FONT_OPTIONS.filter(f => f.value)"
          item-title="label"
          item-value="value"
          placeholder="Select a font…"
          density="compact"
          variant="solo-inverted"
          hide-details
          class="fpe-select border-b"
          flat
        >
          <template #item="{ props, item }">
            <v-list-item v-bind="props" :style="{ fontFamily: item.value }" />
          </template>
          <template #selection="{ item }">
            <span :style="{ fontFamily: item.value }">{{ item.label }}</span>
          </template>
        </v-autocomplete>

        <div class="fpe-filter-wrap">
          <label class="fpe-filter-label">Min score</label>
          <input
            v-model.number="minScore"
            type="range"
            min="0"
            max="100"
            step="5"
            class="fpe-slider"
          />
          <span class="fpe-score-val">{{ minScore }}+</span>
        </div>
      </div>

      <v-divider />

      <!-- Applied indicator -->
      <div v-if="applied" class="fpe-applied-banner">
        <AppIcon icon="check_circle" size="14" />
        Applied — <strong>{{ fontName(applied.heading) || 'none' }}</strong> (heading) +
        <strong>{{ fontName(applied.body) || 'none' }}</strong> (body)
      </div>
      <div
        v-if="appliedDropped"
        class="flex items-start gap-1.5 px-5 py-2 bg-st-warning-tint text-st-warning text-xs"
      >
        <AppIcon icon="warning_outline" size="16" class="flex-none" />
        <span>
          {{ appliedDropped }} no longer offered, so readers see a standard font instead. Apply
          another pair to replace {{ applied && appliedDropped.includes(' and ') ? 'them' : 'it' }}.
        </span>
      </div>

      <!-- Results (scrollable) -->
      <v-card-text class="fpe-body">
        <template v-if="!selectedFont">
          <div class="fpe-empty">
            <AppIcon icon="match_case" class="fpe-empty-icon" />
            <p class="fpe-empty-text">Select a font to see its pairings</p>
          </div>
        </template>

        <template v-else-if="results.length === 0">
          <div class="fpe-empty">
            <AppIcon icon="search_off" class="fpe-empty-icon" />
            <template v-if="pairingStore.lookup(selectedFontName).length">
              <p class="fpe-empty-text">No pairings found above score {{ minScore }}</p>
              <button class="fpe-clear-btn" @click="minScore = 0">Clear filter</button>
            </template>
            <p v-else class="fpe-empty-text">
              No pairings for {{ selectedFontName }} yet. An admin can add them under Settings, Font
              Pairings.
            </p>
          </div>
        </template>

        <div v-else class="fpe-grid">
          <FontPairCard
            v-for="(r, i) in results"
            :key="r.font + i"
            :selected-font="selectedFont"
            :paired-font="fontCssMap.get(r.font) ?? r.font"
            :score="r.score"
            :flipped="flippedSet.has(r.font)"
            :selected="false"
            @apply="onApply"
            @flip="toggleFlip(r.font)"
          />
        </div>
      </v-card-text>
    </v-card>
  </v-dialog>

  <VSnackbar v-model="snackbar.show" :color="snackbar.color" :timeout="3000" location="bottom end">
    {{ snackbar.text }}
  </VSnackbar>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useFontPairingStore } from '@/stores/fontPairing'
import { useTutorialStore } from '@/stores/tutorial'
import { useBuilderStore } from '@/stores/builder'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage } from '@/utils/apiError'
import { FONT_OPTIONS, droppedFont, fontName } from '@/utils/tutorialFonts'
import FontPairCard from './FontPairCard.vue'

defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{
  (e: 'update:modelValue', val: boolean): void
}>()

const pairingStore = useFontPairingStore()
const tutorialStore = useTutorialStore()
const builder = useBuilderStore()
const auth = useAuthStore()
const readOnly = computed(
  () => tutorialStore.current?.status !== 'draft' && !auth.hasRole('editor', 'admin'),
)
const snackbar = ref({ show: false, text: '', color: 'success' as 'success' | 'error' })
function showToast(text: string, color: 'success' | 'error') {
  snackbar.value = { show: true, text, color }
}

const selectedFont = ref('')
const minScore = ref(70)
const flippedSet = ref(new Set<string>())

const applied = computed(() => {
  const theme = tutorialStore.current?.theme
  if (!theme?.heading_font && !theme?.body_font) return null
  return { heading: theme.heading_font ?? '', body: theme.body_font ?? '' }
})

const appliedDropped = computed(() => {
  const names = [applied.value?.heading, applied.value?.body].flatMap(f => droppedFont(f) ?? [])
  const unique = [...new Set(names)]
  return unique.length ? `${unique.join(' and ')} ${unique.length > 1 ? 'are' : 'is'}` : ''
})

// FONT_OPTIONS values are CSS stacks ("Inter, sans-serif") but the pairing map
// is keyed by plain font name ("Inter"). These two maps bridge that gap.
const selectedFontName = computed(
  () => FONT_OPTIONS.find(f => f.value === selectedFont.value)?.label ?? '',
)
const fontCssMap = computed(() => {
  const m = new Map<string, string>()
  for (const f of FONT_OPTIONS) {
    if (f.value) m.set(f.label, f.value)
  }
  return m
})

const results = computed(() => pairingStore.lookup(selectedFontName.value, minScore.value))

function toggleFlip(font: string) {
  if (flippedSet.value.has(font)) {
    flippedSet.value.delete(font)
  } else {
    flippedSet.value.add(font)
  }
  flippedSet.value = new Set(flippedSet.value)
}

async function onApply(heading: string, body: string) {
  const id = builder.tutorialId
  if (!id) return
  try {
    await tutorialStore.updateTheme(id, { heading_font: heading, body_font: body })
    showToast('Fonts applied', 'success')
  } catch (err) {
    showToast(apiErrorMessage(err) ?? 'Failed to apply fonts', 'error')
  }
}
</script>

<style scoped>
.fpe-card {
  display: flex;
  flex-direction: column;
  max-height: 90vh;
}

.fpe-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 20px !important;
}
.fpe-icon {
  font-size: 18px;
  color: #6366f1;
}
.fpe-title {
  font-size: 15px;
  font-weight: 700;
  color: #111827;
}

.fpe-controls {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 20px;
  flex-shrink: 0;
}
.fpe-select {
  flex: 1;
}
.fpe-filter-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.fpe-filter-label {
  font-size: 12px;
  color: #6b7280;
  white-space: nowrap;
}
.fpe-slider {
  width: 100px;
  accent-color: #6366f1;
}
.fpe-score-val {
  font-size: 12px;
  font-weight: 600;
  color: #374151;
  min-width: 30px;
}

.fpe-applied-banner {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 20px;
  background: #f0fdf4;
  border-bottom: 1px solid #bbf7d0;
  font-size: 12px;
  color: #166534;
  flex-shrink: 0;
}

.fpe-body {
  padding: 16px 20px !important;
}

.fpe-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  text-align: center;
}
.fpe-empty-icon {
  font-size: 2.25rem;
  color: #e5e7eb;
}
.fpe-empty-text {
  font-size: 0.875rem;
  color: #9ca3af;
  margin-top: 8px;
}
.fpe-clear-btn {
  font-size: 0.75rem;
  color: #6366f1;
  margin-top: 4px;
  text-decoration: underline;
  background: none;
  border: none;
  cursor: pointer;
}

.fpe-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}
</style>
