<script setup lang="ts">
import { ref, computed } from 'vue'

const props = defineProps<{
  question?: string
  options?: string[]
  multiple?: boolean
  showResultsAfter?: boolean
  bgOverride?: string
  wrapperPadding?: string
  wrapperPaddingTop?: string
  wrapperPaddingRight?: string
  wrapperPaddingBottom?: string
  wrapperPaddingLeft?: string
  wrapperMargin?: string
  wrapperMarginTop?: string
  wrapperMarginRight?: string
  wrapperMarginBottom?: string
  wrapperMarginLeft?: string
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  borderRadius?: string
}>()

// ── Vote state ─────────────────────────────────────────────────────────────────

const selected = ref<Set<number>>(new Set())
const submitted = ref(false)

function toggle(i: number) {
  if (submitted.value) return
  if (props.multiple) {
    if (selected.value.has(i)) selected.value.delete(i)
    else selected.value.add(i)
  } else {
    selected.value = new Set([i])
  }
}

function submit() {
  if (!selected.value.size) return
  submitted.value = true
}

function reset() {
  selected.value = new Set()
  submitted.value = false
}

const hasSelection = computed(() => selected.value.size > 0)
const opts = computed(() => props.options ?? [])

// Results: selected options count as 1 vote each; unselected as 0
// Shown as a percentage of total votes cast (= number of selected options)
function pct(i: number): number {
  if (!submitted.value || !props.showResultsAfter) return 0
  const total = selected.value.size
  return selected.value.has(i) ? Math.round(100 / total) : 0
}

// ── Wrapper styles ─────────────────────────────────────────────────────────────

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop) s.marginTop = props.wrapperMarginTop
  if (props.wrapperMarginRight) s.marginRight = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft) s.marginLeft = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.bgOverride) s.backgroundColor = props.bgOverride
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop) s.paddingTop = props.wrapperPaddingTop
  if (props.wrapperPaddingRight) s.paddingRight = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft) s.paddingLeft = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <div class="rounded-2xl border border-gray-200 overflow-hidden">
        <!-- Header -->
        <div class="px-5 py-3.5 border-b border-gray-100 flex items-center gap-2 bg-gray-50">
          <AppIcon icon="ballot" class="text-[18px] text-gray-400" />
          <span class="text-xs font-semibold text-gray-500 uppercase tracking-wide">Poll</span>
          <span v-if="multiple" class="ml-auto text-[11px] text-gray-600">Multiple choice</span>
        </div>

        <!-- Body -->
        <div class="px-5 py-4 space-y-4">
          <!-- Empty state -->
          <div v-if="!question && !opts.length" class="text-center py-6 text-gray-600">
            <AppIcon icon="ballot" class="text-3xl block mb-1 text-gray-300" />
            <span class="text-xs">No poll configured</span>
          </div>

          <template v-else>
            <!-- Question -->
            <p v-if="question" class="font-medium text-gray-900 text-sm leading-snug">
              {{ question }}
            </p>

            <!-- Options -->
            <div class="space-y-2">
              <button
                v-for="(opt, i) in opts"
                :key="i"
                class="w-full text-left rounded-xl border transition-all overflow-hidden"
                :class="[
                  submitted ? 'cursor-default' : 'cursor-pointer',
                  selected.has(i) && !submitted ? 'border-blue-400 bg-blue-50' : '',
                  submitted && selected.has(i) ? 'border-blue-400' : '',
                  !selected.has(i) || submitted ? 'border-gray-200' : '',
                ]"
                :disabled="submitted"
                @click="toggle(i)"
              >
                <!-- Results bar (shown after submit + showResultsAfter) -->
                <div
                  v-if="submitted && showResultsAfter"
                  class="relative px-4 py-2.5 flex items-center gap-3"
                >
                  <div
                    class="absolute inset-0 transition-all duration-500 rounded-xl"
                    :class="selected.has(i) ? 'bg-blue-100' : 'bg-gray-50'"
                    :style="{ width: `${pct(i)}%` }"
                  />
                  <span
                    class="relative w-4 h-4 rounded shrink-0 flex items-center justify-center text-[10px] border-2"
                    :class="
                      selected.has(i)
                        ? 'border-blue-500 bg-blue-500 text-white'
                        : 'border-gray-300 bg-white'
                    "
                  >
                    <AppIcon icon="check" class="text-[11px]" v-if="selected.has(i)" />
                  </span>
                  <span class="relative text-sm text-gray-700 flex-1">{{ opt }}</span>
                  <span
                    class="relative text-xs font-medium"
                    :class="selected.has(i) ? 'text-blue-600' : 'text-gray-600'"
                  >
                    {{ pct(i) }}%
                  </span>
                </div>

                <!-- Voting UI (before submit) -->
                <div v-else class="px-4 py-2.5 flex items-center gap-3">
                  <span
                    class="w-4 h-4 shrink-0 flex items-center justify-center text-[10px] border-2 transition-colors"
                    :class="[
                      multiple ? 'rounded' : 'rounded-full',
                      selected.has(i)
                        ? 'border-blue-500 bg-blue-500 text-white'
                        : 'border-gray-300',
                    ]"
                  >
                    <AppIcon icon="check" class="text-[11px]" v-if="selected.has(i)" />
                  </span>
                  <span class="text-sm text-gray-700">{{ opt }}</span>
                </div>
              </button>

              <p v-if="!opts.length" class="text-sm text-gray-600 italic px-1">
                No options configured.
              </p>
            </div>

            <!-- Footer -->
            <div class="pt-1">
              <!-- Voted + no results -->
              <p
                v-if="submitted && !showResultsAfter"
                class="text-sm text-gray-500 text-center py-1"
              >
                Thanks for voting!
              </p>

              <!-- Vote button -->
              <div v-if="!submitted" class="flex items-center gap-3">
                <button
                  class="flex-1 py-2 rounded-xl text-sm font-medium transition-colors"
                  :class="
                    hasSelection
                      ? 'bg-gray-900 text-white hover:bg-gray-700'
                      : 'bg-gray-100 text-gray-400 cursor-not-allowed'
                  "
                  :disabled="!hasSelection"
                  @click="submit"
                >
                  Vote
                </button>
              </div>

              <!-- Vote again -->
              <button
                v-if="submitted"
                class="text-xs text-gray-600 hover:text-gray-800 underline transition-colors"
                @click="reset"
              >
                Vote again
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>
