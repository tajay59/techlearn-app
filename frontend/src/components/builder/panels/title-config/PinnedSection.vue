<script setup lang="ts">
import { computed } from 'vue'
import { useEditorPrefsStore } from '@/stores/editorPrefs'

const props = defineProps<{
  blockType: string
  section: string
  label: string
  /** Material Symbols icon name shown in the header. */
  icon?: string
  /** When no pref is stored yet, use this as the initial collapse state. Default: false (expanded). */
  defaultCollapsed?: boolean
  /** Dot-path of the field to pin (e.g. "typography.color"). Omit to hide the pin button. */
  fieldPath?: string
}>()

const prefs = useEditorPrefsStore()

const collapsed = computed(() =>
  prefs.isCollapsed(props.blockType, props.section, props.defaultCollapsed ?? false),
)
const pinned = computed(() =>
  props.fieldPath ? prefs.isPinned(props.blockType, props.fieldPath) : false,
)

function toggleCollapse() {
  prefs.toggleSection(props.blockType, props.section)
}

function togglePin() {
  if (props.fieldPath) prefs.togglePin(props.blockType, props.fieldPath)
}
</script>

<template>
  <div class="border-t border-gray-100">
    <!-- Section header -->
    <div class="flex items-center group">
      <button
        class="flex-1 flex items-center justify-between px-4 py-2.5 hover:bg-gray-50 transition-colors text-left"
        @click="toggleCollapse"
      >
        <div class="flex items-center gap-2.5">
          <AppIcon :icon="icon" class="text-gray-400 !text-[16px]" v-if="icon" />
          <span class="text-[12px] font-semibold text-gray-700">{{ label }}</span>
          <slot name="badge" />
        </div>
        <AppIcon
          icon="chevron_right"
          class="text-gray-300 !text-[14px] transition-transform"
          :class="{ 'rotate-90': !collapsed }"
        />
      </button>

      <!-- Pin button — only visible on hover or when active -->
      <button
        v-if="fieldPath"
        :title="pinned ? 'Unpin section' : 'Pin section to top'"
        class="px-2 py-2.5 transition-colors opacity-0 group-hover:opacity-100"
        :class="pinned ? 'text-blue-500 !opacity-100' : 'text-gray-300 hover:text-gray-500'"
        @click.stop="togglePin"
      >
        <AppIcon :icon="pinned ? 'push_pin' : 'push_pin'" class="text-[15px]" />
      </button>
    </div>

    <!-- Section content -->
    <div v-if="!collapsed" class="px-4 pb-4 space-y-4">
      <slot />
    </div>
  </div>
</template>
