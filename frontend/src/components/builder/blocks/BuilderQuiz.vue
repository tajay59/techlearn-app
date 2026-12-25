<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div
    class="flex h-full flex-col overflow-hidden rounded-brand border border-b-border bg-b-card font-sans"
    :class="preview ? '' : 'rounded-t-none border-t-0'"
  >
    <div
      class="flex shrink-0 items-baseline gap-3 border-b border-b-border px-4 py-2.5 text-[13px]"
    >
      <span class="font-semibold text-b-ink">{{ (block.props as any).title || 'Quiz' }}</span>
      <span class="ml-auto text-b-muted">
        {{ ((block.props as any).questions as any[])?.length ?? 0 }} question{{
          ((block.props as any).questions as any[])?.length === 1 ? '' : 's'
        }}
      </span>
      <span class="text-b-muted">Pass: {{ (block.props as any).pass_score ?? 70 }}%</span>
    </div>
    <div class="flex-1 space-y-3 overflow-hidden px-4 py-3 text-[13.5px] leading-5">
      <div v-for="(q, i) in (((block.props as any).questions as any[]) ?? []).slice(0, 3)" :key="i">
        <p class="font-medium text-b-ink">{{ i + 1 }}. {{ q.question_text }}</p>
        <div class="mt-1 space-y-1 pl-4 text-b-muted">
          <p v-for="(opt, oi) in (q.options ?? []).slice(0, 3)" :key="oi" class="truncate">
            <span
              class="mr-1.5 inline-block size-3 rounded-full border border-b-subtle align-[-1px]"
            />{{ opt.text }}
          </p>
        </div>
      </div>
      <p v-if="!((block.props as any).questions as any[])?.length" class="text-b-muted">
        No questions configured yet
      </p>
    </div>
  </div>
</template>
