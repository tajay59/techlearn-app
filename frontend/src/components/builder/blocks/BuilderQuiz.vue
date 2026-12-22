<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div
    class="flex flex-col h-full rounded-xl border border-gray-200 overflow-hidden"
    :class="preview ? '' : 'rounded-t-none border-t-0'"
  >
    <div class="px-4 py-2.5 border-b border-gray-100 bg-gray-50 flex items-center gap-2 shrink-0">
      <AppIcon icon="quiz" class="text-[16px] text-gray-500" />
      <span class="text-xs font-semibold text-gray-700">{{
        (block.props as any).title || 'Quiz'
      }}</span>
      <span class="ml-auto text-[10px] text-gray-400">
        {{ ((block.props as any).questions as any[])?.length ?? 0 }} question{{
          ((block.props as any).questions as any[])?.length === 1 ? '' : 's'
        }}
      </span>
      <span class="text-[10px] px-1.5 py-0.5 rounded bg-blue-100 text-blue-600"
        >Pass: {{ (block.props as any).pass_score ?? 70 }}%</span
      >
    </div>
    <div class="flex-1 overflow-hidden px-4 py-3 space-y-2">
      <div
        v-for="(q, i) in (((block.props as any).questions as any[]) ?? []).slice(0, 3)"
        :key="i"
        class="text-xs text-gray-600"
      >
        <p class="font-medium">{{ i + 1 }}. {{ q.question_text }}</p>
        <div class="mt-1 space-y-0.5 pl-3">
          <p
            v-for="(opt, oi) in (q.options ?? []).slice(0, 3)"
            :key="oi"
            class="text-gray-400 truncate"
          >
            <span
              class="inline-block w-3 h-3 rounded-full border border-gray-300 mr-1 align-middle"
            />{{ opt.text }}
          </p>
        </div>
      </div>
      <p
        v-if="!((block.props as any).questions as any[])?.length"
        class="text-xs text-gray-400 italic"
      >
        No questions configured yet
      </p>
    </div>
  </div>
</template>
