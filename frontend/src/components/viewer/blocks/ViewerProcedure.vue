<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { ProcedureStep } from '@/types/blocks'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { blockProgressUrl } from '@/utils/blockId'

const props = defineProps<{ block: AnyBlock; tutorialId: string }>()

const p = computed(() => props.block.props as Record<string, any>)
const auth = useAuthStore()

const steps = computed<ProcedureStep[]>(() => p.value.steps ?? [])

// ── Progress ───────────────────────────────────────────────────────────────────

const checked = ref<Set<string>>(new Set())

const checkedCount = computed(() => checked.value.size)
const total        = computed(() => steps.value.length)
const isComplete   = computed(() => total.value > 0 && checkedCount.value === total.value)
const progressPct  = computed(() => total.value > 0 ? (checkedCount.value / total.value) * 100 : 0)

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
  const url = blockProgressUrl(props.tutorialId, 'procedure', props.block.id)  // Security model TH-65
  if (!url) return
  try {
    const res = await api.get<{ checked: string[] }>(url)
    checked.value = new Set(res.data.checked ?? [])
  } catch { /* not yet saved */ }
}

async function saveProgress(stepId: string, isChecked: boolean) {
  if (!auth.isAuthenticated || !props.tutorialId || p.value.persist_progress === false) return
  const url = blockProgressUrl(props.tutorialId, 'procedure', props.block.id)  // Security model TH-65
  if (!url) return
  try {
    await api.post(
      url,
      { step_id: stepId, checked: isChecked }
    )
  } catch { /* non-fatal */ }
}

onMounted(loadProgress)

// ── Helpers ────────────────────────────────────────────────────────────────────

type CalloutAlertType = 'info' | 'success' | 'warning' | 'error'
const CALLOUT_TYPE_MAP: Record<string, { type: CalloutAlertType; icon: string }> = {
  info:    { type: 'info',    icon: 'info'             },
  tip:     { type: 'success', icon: 'lightbulb'        },
  warning: { type: 'warning', icon: 'warning'          },
  danger:  { type: 'error',   icon: 'error'            },
}

function calloutConfig(ct: string): { type: CalloutAlertType; icon: string } {
  return CALLOUT_TYPE_MAP[ct] ?? { type: 'info', icon: 'info' }
}

function dotSize(step: ProcedureStep, idx: number) {
  if (isLocked(step, idx)) return p.value.step_size ?? 'default'
  return p.value.step_size ?? 'default'
}
</script>

<template>
  <div class="w-full select-none">

    <!-- Empty state -->
    <div v-if="!steps.length" class="rounded-2xl border border-dashed border-gray-200 py-10 text-center text-gray-600">
      <AppIcon icon="checklist" class="text-4xl block mb-2 text-gray-300" />
      <span class="text-sm">No steps configured</span>
    </div>

    <template v-else>

      <!-- Header -->
      <div v-if="p.title" class="mb-4">
        <h3 class="text-base font-semibold text-gray-800">{{ p.title }}</h3>
      </div>

      <!-- Progress bar -->
      <div v-if="p.show_progress !== false && p.allow_check_off !== false" class="mb-5">
        <div class="flex items-center justify-between text-[11px] text-gray-600 mb-1.5">
          <span>{{ checkedCount }} / {{ total }} steps complete</span>
          <span>{{ Math.round(progressPct) }}%</span>
        </div>
        <VProgressLinear
          :model-value="progressPct"
          color="success"
          bg-color="grey-lighten-3"
          rounded
          height="6"
        />
      </div>

      <!-- Completion banner -->
      <VAlert
        v-if="isComplete && p.allow_check_off !== false"
        type="success"
        variant="tonal"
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
        :line-color="p.connector === false ? 'transparent' : (p.connector_color || 'grey-lighten-2')"
      >
        <VTimelineItem
          v-for="(step, idx) in steps"
          :key="step.id"
          :dot-color="
            isLocked(step, idx)
              ? 'grey-lighten-1'
              : checked.has(step.id)
                ? 'success'
                : (p.step_color || 'primary')
          "
          :size="dotSize(step, idx)"
          fill-dot
        >
          <!-- Dot content: lock icon, checkmark, or number -->
          <template #icon>
            <AppIcon icon="lock" size="14" class="text-white" v-if="isLocked(step, idx)" />
            <AppIcon icon="check" size="14" class="text-white" v-else-if="checked.has(step.id)" />
            <span v-else class="text-white font-bold" style="font-size: 12px; line-height: 1;">{{ p.numbered !== false ? idx + 1 : '•' }}</span>
          </template>

          <!-- Step card -->
          <div
            class="w-full rounded-2xl border transition-all duration-200 mb-2"
            :class="[
              isLocked(step, idx) ? 'border-gray-100 bg-gray-50 opacity-60' : 'border-gray-200 bg-white',
              checked.has(step.id) ? 'border-green-100 bg-green-50/30' : '',
            ]"
          >
            <!-- Card header -->
            <div class="flex items-start justify-between gap-3 px-4 pt-3 pb-2">
              <h4
                class="text-sm font-semibold leading-snug"
                :class="checked.has(step.id) ? 'line-through text-gray-500' : 'text-gray-800'"
              >{{ step.title || 'Untitled step' }}</h4>

              <!-- Checkbox -->
              <VCheckbox
                v-if="p.allow_check_off !== false"
                :model-value="checked.has(step.id)"
                :disabled="isLocked(step, idx)"
                :aria-label="`Step ${idx + 1} done: ${step.title || 'Untitled step'}`"
                color="success"
                density="compact"
                hide-details
                class="shrink-0 mt-0.5"
                @update:model-value="() => toggleStep(step, idx)"
              />
            </div>

            <!-- Body text -->
            <p
              v-if="step.body"
              class="px-4 pb-3 text-sm text-gray-600 leading-relaxed whitespace-pre-wrap max-w-(--reading-measure) text-pretty"
            >{{ step.body }}</p>

            <!-- Callout -->
            <div v-if="step.callout_type && step.callout_type !== 'none' && step.callout_text" class="px-4 pb-3">
              <VAlert
                :type="calloutConfig(step.callout_type).type"
                variant="tonal"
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
                class="w-full rounded-xl object-cover border border-gray-100"
                style="max-height: 320px;"
              />
              <p v-if="step.image_caption" class="text-[11px] text-gray-600 text-center mt-1.5 italic">
                {{ step.image_caption }}
              </p>
            </div>
          </div>

        </VTimelineItem>
      </VTimeline>

    </template>
  </div>
</template>

<style scoped>
/* Vuetify starts the step body at its content width; stretch it so every
   card spans the column whatever the length of its text. */
.procedure-timeline :deep(.v-timeline-item__body) { justify-self: stretch; }
/* Vuetify shares spare width with the empty column on the other side of the
   line, which would push the steps to the right. The steps take it all. */
.procedure-timeline.v-timeline--vertical.v-timeline--density-default {
  grid-template-columns: min-content min-content 1fr;
}
</style>
