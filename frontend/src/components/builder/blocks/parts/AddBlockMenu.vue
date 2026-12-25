<script setup lang="ts">
// "Add block" inside a tab or an accordion item, with the list of block types.
defineProps<{ types: { type: string; label: string; icon: string }[] }>()
const open = defineModel<boolean>({ required: true })
const emit = defineEmits<{ add: [type: string] }>()
</script>

<template>
  <VMenu v-model="open" :close-on-content-click="false" location="bottom start">
    <template #activator="{ props: menuProps }">
      <button v-bind="menuProps" type="button" class="add-row font-sans">
        <AppIcon icon="add" size="16" />Add block
      </button>
    </template>
    <VCard class="p-3 !text-b-ink" width="340">
      <p class="px-1 pb-2 text-[13px] font-semibold">Choose block type</p>
      <div class="grid grid-cols-3 gap-1">
        <button
          v-for="bt in types"
          :key="bt.type"
          type="button"
          class="flex cursor-pointer flex-col items-center gap-1 rounded-brand px-1 py-2 text-center text-[12px] leading-tight text-b-ink2 hover:bg-b-surface2 hover:text-b-ink"
          @click="emit('add', bt.type)"
        >
          <AppIcon :icon="bt.icon" size="20" class="text-b-muted" />
          {{ bt.label }}
        </button>
      </div>
    </VCard>
  </VMenu>
</template>
