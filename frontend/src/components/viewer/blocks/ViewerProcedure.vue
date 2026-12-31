<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { ProcedureStep } from '@/types/blocks'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { blockProgressUrl } from '@/utils/blockId'
import { useThemeColour } from '@/composables/useThemeColour'
import { textOn } from '@/utils/cssColour'

const props = defineProps<{ block: AnyBlock; tutorialId: string }>()

const p = computed(() => props.block.props as Record<string, any>)
const auth = useAuthStore()
const colour = useThemeColour()

const steps = computed<ProcedureStep[]>(() => p.value.steps ?? [])

// ── Progress ───────────────────────────────────────────────────────────────────

const checked = ref<Set<string>>(new Set())

const checkedCount = computed(() => checked.value.size)
const total = computed(() => steps.value.length)
const isComplete = computed(() => total.value > 0 && checkedCount.value === total.value)
const progressPct = computed(() => (total.value > 0 ? (checkedCount.value / total.value) * 100 : 0))

function isLocked(_step: ProcedureStep, idx: number): boolean {
  if (!p.value.require_in_order) return false
  if (idx === 0) return false
  return !checked.value.has(steps.value[idx - 1].id)
}

async function toggleStep(step: ProcedureStep, idx: number) {
  if (isLocked(step, idx)) return
  if (checked.value.has(step.id)) {
    checked.value.delete(step.id)
    await saveProgress(step.id, false)
  } else {
    checked.value.add(step.id)
    await saveProgress(step.id, true)
  }
}

async function loadProgress() {
  if (!auth.isAuthenticated || !props.tutorialId || p.value.persist_progress === false) return
  const url = blockProgressUrl(props.tutorialId, 'procedure', props.block.id) // Security model TH-65
  if (!url) return
  try {
    const res = await api.get<{ checked: string[] }>(url)
    // The author may have removed steps since.
    const ids = new Set(steps.value.map(s => s.id))
    checked.value = new Set((res.data.checked ?? []).filter(id => ids.has(id)))
  } catch {
    /* not yet saved */
  }
}

const unsaved = ref(false)

async function saveProgress(stepId: string, isChecked: boolean) {
  if (!auth.isAuthenticated || !props.tutorialId || p.value.persist_progress === false) return
  const url = blockProgressUrl(props.tutorialId, 'procedure', props.block.id) // Security model TH-65
  if (!url) return
  try {
    await api.post(url, { step_id: stepId, checked: isChecked })
    unsaved.value = false
  } catch {
    unsaved.value = true
  }
}

onMounted(loadProgress)

// ── Helpers ────────────────────────────────────────────────────────────────────

// Each callout takes its status colour for the text and icon and the same
// status's tint behind them (design brief 3.2, DC-16), so the text passes AA.
type CalloutAlertType = 'info' | 'success' | 'warning' | 'error'
type CalloutConfig = { type: CalloutAlertType; icon: string; tint: string }
const CALLOUT_TYPE_MAP: Record<string, CalloutConfig> = {
  info: { type: 'info', icon: 'info', tint: 'var(--st-info-tint)' },
  tip: { type: 'success', icon: 'lightbulb', tint: 'var(--st-success-tint)' },
  warning: { type: 'warning', icon: 'warning', tint: 'var(--st-warning-tint)' },
  danger: { type: 'error', icon: 'error', tint: 'var(--st-danger-tint)' },
}

function calloutConfig(ct: string): CalloutConfig {
  return CALLOUT_TYPE_MAP[ct] ?? CALLOUT_TYPE_MAP.info
}

/** A step's dot: muted while locked, green when done, else the block's step colour. */
function dotColour(step: ProcedureStep, idx: number) {
  if (isLocked(step, idx)) return 'var(--b-muted)'
  return checked.value.has(step.id) ? colour('success') : colour(p.value.step_color)
}

/** The number, tick or lock on a dot: light or ink, whichever reads on its colour. */
function onDot(step: ProcedureStep, idx: number) {
  return { color: textOn(dotColour(step, idx), 'var(--b-surface)') }
}

function dotSize(step: ProcedureStep, idx: number) {
  if (isLocked(step, idx)) return p.value.step_size ?? 'default'
  return p.value.step_size ?? 'default'
}
</script>

<template>
  <div class="w-full select-none">
    <!-- Empty state -->
    <div
      v-if="!steps.length"
      class="rounded-brand border border-dashed border-b-border py-10 text-center text-b-muted"
    >
      <AppIcon icon="checklist" class="text-4xl block mb-2 text-b-faint" />
      <span class="text-sm">No steps configured</span>
    </div>

    <template v-else>
      <!-- Header -->
      <div v-if="p.title" class="mb-4">
        <h3 class="display text-[20px] font-semibold leading-[1.3] text-b-ink">{{ p.title }}</h3>
      </div>

      <!-- Progress bar -->
      <div v-if="p.show_progress !== false && p.allow_check_off !== false" class="mb-5">
        <div
          class="flex items-center justify-between mb-1.5 font-mono text-[12px] tabular-nums text-b-muted"
        >
          <span>{{ checkedCount }} / {{ total }} steps complete</span>
          <span>{{ Math.round(progressPct) }}%</span>
        </div>
        <VProgressLinear
          aria-label="Steps complete"
          :model-value="progressPct"
          :color="colour('success')"
          bg-color="var(--b-surface-2)"
          :bg-opacity="1"
          rounded
          height="4"
        />
      </div>

      <!-- Completion banner -->
      <VAlert
        v-if="isComplete && p.allow_check_off !== false"
        type="success"
        :color="colour('success')"
        style="background-color: var(--st-success-tint)"
        variant="text"
        rounded="xl"
        class="mb-5"
        :icon="false"
      >
        <div class="flex items-center gap-2">
          <AppIcon icon="task_alt" class="text-[20px]" />
          <span class="font-medium">All steps complete!</span>
        </div>
      </VAlert>

      <!-- Timeline -->
      <VTimeline
        class="procedure-timeline"
        :density="p.density ?? 'default'"
        side="end"
        truncate-line="both"
        :line-color="
          p.connector === false
            ? colour('transparent')
            : colour(p.connector_color, 'var(--b-border-2)')
        "
      >
        <VTimelineItem
          v-for="(step, idx) in steps"
          :key="step.id"
          :dot-color="dotColour(step, idx)"
          :size="dotSize(step, idx)"
          fill-dot
        >
          <!-- Dot content: lock icon, checkmark, or number -->
          <template #icon>
            <AppIcon icon="lock" size="14" :style="onDot(step, idx)" v-if="isLocked(step, idx)" />
            <AppIcon
              icon="check"
              size="14"
              :style="onDot(step, idx)"
              v-else-if="checked.has(step.id)"
            />
            <span
              v-else
              class="font-bold"
              :style="[onDot(step, idx), { fontSize: '12px', lineHeight: 1 }]"
              >{{ p.numbered !== false ? idx + 1 : '•' }}</span
            >
          </template>

          <!-- Step card -->
          <div
            class="w-full rounded-brand border transition-colors duration-200 mb-2"
            :class="[
              isLocked(step, idx)
                ? 'border-b-border bg-b-surface opacity-60'
                : 'border-b-border bg-b-card',
              checked.has(step.id) ? 'border-st-success/25 bg-st-success-tint/40' : '',
            ]"
          >
            <!-- Card header -->
            <div class="flex items-start justify-between gap-3 px-4 pt-3 pb-2">
              <h4
                class="text-[15px] font-semibold leading-snug"
                :class="checked.has(step.id) ? 'line-through text-b-muted' : 'text-b-ink'"
              >
                {{ step.title || 'Untitled step' }}
              </h4>

              <!-- Checkbox -->
              <VCheckbox
                v-if="p.allow_check_off !== false"
                :model-value="checked.has(step.id)"
                :disabled="isLocked(step, idx)"
                :aria-label="`Step ${idx + 1} done: ${step.title || 'Untitled step'}`"
                :color="colour('success')"
                density="compact"
                hide-details
                class="shrink-0 mt-0.5"
                @update:model-value="() => toggleStep(step, idx)"
              />
            </div>

            <!-- Body text -->
            <p
              v-if="step.body"
              class="px-4 pb-3 text-[15px] text-b-ink2 leading-relaxed whitespace-pre-wrap max-w-(--reading-measure) text-pretty"
            >
              {{ step.body }}
            </p>

            <!-- Callout -->
            <div
              v-if="step.callout_type && step.callout_type !== 'none' && step.callout_text"
              class="px-4 pb-3"
            >
              <VAlert
                :type="calloutConfig(step.callout_type).type"
                :color="colour(calloutConfig(step.callout_type).type)"
                :style="{ backgroundColor: calloutConfig(step.callout_type).tint }"
                variant="text"
                density="compact"
                rounded="lg"
                class="text-sm"
              >
                <template #prepend>
                  <AppIcon :icon="calloutConfig(step.callout_type).icon" class="text-[18px]" />
                </template>
                {{ step.callout_text }}
              </VAlert>
            </div>

            <!-- Image -->
            <div v-if="step.image_asset_id" class="px-4 pb-4">
              <img
                :src="`/media/${step.image_asset_id}`"
                :alt="step.image_caption || step.title"
                class="w-full rounded-brand object-cover border border-b-border"
                style="max-height: 320px"
              />
              <p v-if="step.image_caption" class="mt-2 text-center text-[13px] text-b-muted">
                {{ step.image_caption }}
              </p>
            </div>
          </div>
        </VTimelineItem>
      </VTimeline>
      <!-- The step is marked here, but not on the reader's account -->
      <p v-if="unsaved" role="status" class="mt-3 text-sm text-b-muted">
        Your last change wasn't saved. It is only on this page.
      </p>
    </template>
  </div>
</template>

<style scoped>
/* Vuetify starts the step body at its content width; stretch it so every
   card spans the column whatever the length of its text. */
.procedure-timeline :deep(.v-timeline-item__body) {
  justify-self: stretch;
}
/* Vuetify shares spare width with the empty column on the other side of the
   line, which would push the steps to the right. The steps take it all. */
.procedure-timeline.v-timeline--vertical.v-timeline--density-default {
  grid-template-columns: min-content min-content 1fr;
}
</style>
