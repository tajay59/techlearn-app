<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div class="flex h-full flex-col items-center justify-center gap-1 p-4 font-sans">
    <p class="text-[13px] font-medium text-b-ink2">{{ (block.props as any).label || 'Gauge' }}</p>
    <!-- The same 240° arc as the reader's gauge, half full -->
    <svg viewBox="0 0 120 92" class="w-32" fill="none" stroke-width="9" aria-hidden="true">
      <path d="M 18.4 84 A 48 48 0 1 1 101.6 84" stroke="var(--b-border)" />
      <path d="M 18.4 84 A 48 48 0 0 1 60 12" stroke="var(--brand-primary)" opacity="0.5" />
    </svg>
    <div class="flex w-32 items-center justify-between font-mono text-[12px] text-b-muted">
      <span>{{ (block.props as any).min ?? 0 }}</span>
      <span>{{ (block.props as any).unit || '' }}</span>
      <span>{{ (block.props as any).max ?? 100 }}</span>
    </div>
    <p v-if="(block.props as any).topic" class="mt-1 font-mono text-[12px] text-b-muted">
      {{ (block.props as any).topic }}
    </p>
  </div>
</template>
