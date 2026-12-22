<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div class="flex flex-col items-center justify-center h-full gap-1 p-3">
    <p class="text-xs text-gray-500 font-medium mb-1">
      {{ (block.props as any).label || 'Gauge' }}
    </p>
    <svg viewBox="0 0 120 70" class="w-32" overflow="visible">
      <path
        d="M 10 65 A 50 50 0 0 1 110 65"
        fill="none"
        stroke="#e5e7eb"
        stroke-width="10"
        stroke-linecap="round"
      />
      <path
        d="M 10 65 A 50 50 0 0 1 60 15"
        fill="none"
        stroke="#3b82f6"
        stroke-width="10"
        stroke-linecap="round"
        opacity="0.5"
      />
      <line
        x1="60"
        y1="65"
        x2="60"
        y2="20"
        stroke="#374151"
        stroke-width="2"
        stroke-linecap="round"
      />
      <circle cx="60" cy="65" r="4" fill="#374151" />
    </svg>
    <div class="flex items-center justify-between w-32 text-[10px] text-gray-400 -mt-1">
      <span>{{ (block.props as any).min ?? 0 }}</span>
      <span>{{ (block.props as any).unit || '' }}</span>
      <span>{{ (block.props as any).max ?? 100 }}</span>
    </div>
    <p v-if="(block.props as any).topic" class="text-[10px] font-mono text-gray-300 mt-1">
      {{ (block.props as any).topic }}
    </p>
  </div>
</template>
