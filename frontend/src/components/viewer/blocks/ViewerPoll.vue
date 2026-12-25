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
      <div class="overflow-hidden rounded-brand border border-b-border bg-b-card">
        <!-- Header -->
        <div
          class="flex items-center gap-2 border-b border-b-border bg-b-surface px-4 py-2.5 sm:px-5"
        >
          <AppIcon icon="ballot" size="18" class="text-b-muted" />
          <span class="text-[14px] font-semibold text-b-ink">Poll</span>
          <span v-if="multiple" class="ml-auto font-mono text-[12px] text-b-muted"
            >Multiple choice</span
          >
        </div>

        <div class="px-4 py-5 sm:px-5">
          <!-- Empty state -->
          <div v-if="!question && !opts.length" class="py-4 text-center text-[13px] text-b-muted">
            No poll configured
          </div>

          <template v-else>
            <p
              v-if="question"
              class="mb-3 max-w-(--reading-measure) text-[16px] font-semibold leading-snug text-b-ink"
            >
              {{ question }}
            </p>

            <!-- Options: once voted, each row holds its share as a bar -->
            <div class="space-y-2">
              <button
                v-for="(opt, i) in opts"
                :key="i"
                type="button"
                class="relative flex min-h-11 w-full items-center gap-3 overflow-hidden rounded-brand border px-3.5 py-2 text-left text-[15px] text-b-ink transition-colors"
                :class="[
                  submitted ? 'cursor-default' : 'cursor-pointer hover:bg-b-surface',
                  selected.has(i)
                    ? submitted
                      ? 'border-brand'
                      : 'border-brand bg-brand/8'
                    : submitted
                      ? 'border-b-border'
                      : 'border-b-border2',
                ]"
                :aria-pressed="selected.has(i)"
                :disabled="submitted"
                @click="toggle(i)"
              >
                <span
                  v-if="submitted && showResultsAfter"
                  class="absolute inset-y-0 left-0"
                  :class="selected.has(i) ? 'bg-brand/14' : 'bg-b-surface2'"
                  :style="{ width: `${pct(i)}%` }"
                />
                <span
                  class="relative grid size-4.5 shrink-0 place-items-center border"
                  :class="[
                    multiple ? 'rounded-chip' : 'rounded-full',
                    selected.has(i) ? 'border-brand bg-brand text-brand-on' : 'border-b-subtle',
                  ]"
                >
                  <AppIcon v-if="selected.has(i)" icon="check" size="14" />
                </span>
                <span class="relative min-w-0 flex-1">{{ opt }}</span>
                <span
                  v-if="submitted && showResultsAfter"
                  class="relative shrink-0 font-mono text-[13px] tabular-nums text-b-ink2"
                  >{{ pct(i) }}%</span
                >
              </button>

              <p v-if="!opts.length" class="text-[14px] text-b-muted">No options configured.</p>
            </div>

            <!-- Footer -->
            <div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
              <p v-if="submitted && !showResultsAfter" class="text-[14px] text-b-ink2">
                Thanks for voting!
              </p>
              <button
                v-if="!submitted"
                type="button"
                class="btn btn-primary min-h-10"
                :disabled="!hasSelection"
                @click="submit"
              >
                Vote
              </button>
              <button v-else type="button" class="link text-[13px]" @click="reset">
                Vote again
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>
