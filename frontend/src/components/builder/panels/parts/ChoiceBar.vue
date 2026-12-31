<script setup lang="ts" generic="T extends string | null">
// One of a few choices, joined in one bar (or a grid, with `columns`).
export interface Choice<V> {
  value: V
  label: string
  icon?: string
  /** A colour that goes with the choice */
  dot?: string
}

const props = defineProps<{
  label: string
  options: readonly Choice<T>[]
  /** The icons alone; the label is then the button's name */
  iconsOnly?: boolean
  columns?: number
  /** Choosing the chosen one again clears it */
  optional?: boolean
}>()
const chosen = defineModel<T | undefined>()

function choose(value: T) {
  if (value !== chosen.value) chosen.value = value
  else if (props.optional) chosen.value = undefined
}
</script>

<template>
  <div
    class="insp-toggle"
    role="group"
    :aria-label="label"
    :style="
      columns
        ? { display: 'grid', gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }
        : undefined
    "
  >
    <button
      v-for="o in options"
      :key="String(o.value)"
      type="button"
      :aria-pressed="chosen === o.value"
      :aria-label="iconsOnly ? o.label : undefined"
      :title="iconsOnly ? o.label : undefined"
      @click="choose(o.value)"
    >
      <span v-if="o.dot" class="size-2 shrink-0 rounded-full" :style="{ background: o.dot }" />
      <AppIcon v-if="o.icon" :icon="o.icon" size="18" />
      <template v-if="!iconsOnly">{{ o.label }}</template>
    </button>
  </div>
</template>
