<template>
  <div class="fpc" :class="{ 'fpc--selected': selected }">
    <!-- Top bar -->
    <div class="fpc-top">
      <span class="fpc-score" :class="scoreTier">{{ score }}</span>
      <span class="fpc-score-label">pairing score</span>
      <button class="fpc-flip" title="Swap heading / body" @click.stop="emit('flip')">
        <svg viewBox="0 0 16 16" fill="none" width="13" height="13">
          <path
            d="M3 5h10M10 2l3 3-3 3M13 11H3M6 8l-3 3 3 3"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        Swap
      </button>
    </div>

    <!-- Heading section -->
    <div class="fpc-section fpc-section--h">
      <div class="fpc-role">
        <span class="fpc-role-pill fpc-role-pill--h">H</span>
        <span class="fpc-font-name">{{ headingName }}</span>
      </div>
      <div class="fpc-sample fpc-sample--h" :style="{ fontFamily: headingFont }">
        The quick brown fox
      </div>
    </div>

    <!-- Body section -->
    <div class="fpc-section fpc-section--b">
      <div class="fpc-role">
        <span class="fpc-role-pill fpc-role-pill--b">B</span>
        <span class="fpc-font-name">{{ bodyName }}</span>
      </div>
      <div class="fpc-sample fpc-sample--b" :style="{ fontFamily: bodyFont }">
        Jumped over the lazy dog. The five boxing wizards jump quickly.
      </div>
    </div>

    <!-- Apply -->
    <button class="fpc-apply" @click.stop="emit('apply', headingFont, bodyFont)">
      Apply to tutorial
    </button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  selectedFont: string
  pairedFont: string
  score: number
  flipped: boolean
  selected: boolean
}>()

const emit = defineEmits<{
  (e: 'apply', heading: string, body: string): void
  (e: 'flip'): void
}>()

const headingFont = computed(() => (props.flipped ? props.pairedFont : props.selectedFont))
const bodyFont = computed(() => (props.flipped ? props.selectedFont : props.pairedFont))

const headingName = computed(() => headingFont.value.split(',')[0].replace(/'/g, '').trim())
const bodyName = computed(() => bodyFont.value.split(',')[0].replace(/'/g, '').trim())

const scoreTier = computed(() => {
  if (props.score >= 90) return 'score--green'
  if (props.score >= 80) return 'score--blue'
  if (props.score >= 70) return 'score--orange'
  return 'score--grey'
})
</script>

<style scoped>
.fpc {
  display: flex;
  flex-direction: column;
  gap: 0;
  border: 1.5px solid #e5e7eb;
  border-radius: var(--brand-radius);
  background: #fff;
  overflow: hidden;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;
}
.fpc:hover {
  border-color: #a5b4fc;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.1);
}
.fpc--selected {
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.12);
}

/* Top bar */
.fpc-top {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 12px 8px;
  border-bottom: 1px solid #f3f4f6;
}
.fpc-score {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.03em;
  padding: 2px 8px;
  border-radius: 20px;
}
.score--green {
  background: #dcfce7;
  color: #15803d;
}
.score--blue {
  background: #dbeafe;
  color: #1d4ed8;
}
.score--orange {
  background: #ffedd5;
  color: #c2410c;
}
.score--grey {
  background: #f3f4f6;
  color: #6b7280;
}

.fpc-score-label {
  font-size: 10px;
  color: #9ca3af;
  flex: 1;
}
.fpc-flip {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 500;
  color: #6b7280;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: var(--brand-radius);
  padding: 3px 8px;
  cursor: pointer;
  transition:
    background 0.12s,
    color 0.12s;
}
.fpc-flip:hover {
  background: #f3f4f6;
  color: #374151;
}

/* Font sections */
.fpc-section {
  padding: 12px 14px;
  border-left: 3px solid transparent;
}
.fpc-section--h {
  border-color: #6366f1;
  background: #fafafe;
  border-bottom: 1px solid #f3f4f6;
}
.fpc-section--b {
  border-color: #0ea5e9;
  background: #f9fdff;
}

.fpc-role {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 7px;
}
.fpc-role-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: var(--brand-radius);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.02em;
  flex-shrink: 0;
}
.fpc-role-pill--h {
  background: #ede9fe;
  color: #6d28d9;
}
.fpc-role-pill--b {
  background: #e0f2fe;
  color: #0369a1;
}

.fpc-font-name {
  font-size: 11px;
  font-weight: 600;
  color: #374151;
  letter-spacing: 0.01em;
}

.fpc-sample {
  line-height: 1.3;
  color: #111827;
}
.fpc-sample--h {
  font-size: 18px;
  font-weight: 700;
}
.fpc-sample--b {
  font-size: 12px;
  font-weight: 400;
  color: #4b5563;
  line-height: 1.5;
}

/* Apply */
.fpc-apply {
  margin: 10px 14px 12px;
  padding: 7px 0;
  border: none;
  border-radius: var(--brand-radius);
  background: #6366f1;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}
.fpc-apply:hover {
  background: #4f46e5;
}
</style>
