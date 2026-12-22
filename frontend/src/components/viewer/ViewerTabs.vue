<script setup lang="ts">
import { ref } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

const props = defineProps<{ block: AnyBlock }>()

const p = props.block.props as Record<string, any>
const labels: string[] = p.tab_labels ?? []
const activeTab = ref(0)
</script>

<template>
  <div class="rounded-2xl border border-gray-200 overflow-hidden">
    <!-- Tab bar -->
    <div class="flex border-b border-gray-200 bg-gray-50">
      <button
        v-for="(label, i) in labels"
        :key="i"
        class="px-5 py-3 text-sm font-medium transition-colors border-b-2 -mb-px"
        :class="
          activeTab === i
            ? 'border-blue-500 text-blue-700 bg-white'
            : 'border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-100'
        "
        @click="activeTab = i"
      >
        {{ label }}
      </button>
    </div>

    <!-- Tab content -->
    <div class="p-5 text-sm text-gray-700 leading-relaxed">
      <template v-for="(label, i) in labels" :key="i">
        <div v-show="activeTab === i">
          {{ (p.children_map ?? {})[label] ?? 'No content yet.' }}
        </div>
      </template>
    </div>
  </div>
</template>
