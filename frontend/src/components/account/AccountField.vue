<script setup lang="ts">
// One field of an account page: its label, its error under it, and for a
// password a button that shows what was typed. Other attributes go to the input.
import { computed, ref, useId } from 'vue'

defineOptions({ inheritAttrs: false })
const props = withDefaults(
  defineProps<{
    label: string
    id?: string
    error?: string
    type?: 'text' | 'email' | 'password'
  }>(),
  { id: undefined, error: '', type: 'text' },
)
const model = defineModel<string>()
defineSlots<{ aside?(): unknown }>()

const own = useId()
const fieldId = computed(() => props.id ?? own)
const shown = ref(false)

defineExpose({ focus: () => document.getElementById(fieldId.value)?.focus() })
</script>

<template>
  <div>
    <div class="mb-1.5 flex items-baseline justify-between gap-3">
      <label :for="fieldId" class="text-[13px] font-medium text-b-ink2">{{ label }}</label>
      <slot name="aside" />
    </div>
    <VTextField
      v-bind="$attrs"
      :id="fieldId"
      v-model="model"
      :type="type === 'password' && shown ? 'text' : type"
      :error="!!error"
      :aria-invalid="!!error"
      :aria-describedby="error ? `${fieldId}-error` : undefined"
      hide-details
    >
      <template v-if="type === 'password'" #append-inner>
        <button
          type="button"
          class="-mr-2 grid size-9 place-items-center rounded-chip text-b-muted transition-colors hover:text-b-ink"
          aria-label="Show password"
          :aria-pressed="shown"
          @click="shown = !shown"
        >
          <AppIcon :icon="shown ? 'visibility_off' : 'visibility'" size="20" />
        </button>
      </template>
    </VTextField>
    <small
      v-if="error"
      :id="`${fieldId}-error`"
      class="mt-1.5 flex items-start gap-1.5 text-[13px] leading-[1.45] text-st-danger"
    >
      <AppIcon icon="error" size="16" class="mt-px" />{{ error }}
    </small>
  </div>
</template>
