<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

const props = defineProps<{ block: AnyBlock }>()

const p = computed(() => props.block.props as Record<string, any>)
const events = computed(() => p.value.events ?? [])
const cardStyle = computed(() => p.value.card_style ?? 'plain')
</script>

<template>
  <div>
    <div v-if="!events.length" class="rounded-2xl border border-dashed border-gray-200 py-8 text-center text-gray-600">
      <AppIcon icon="timeline" class="text-3xl block mb-1 text-gray-300" />
      <span class="text-xs">No timeline events configured</span>
    </div>

    <VTimeline
      v-else
      :direction="p.direction || 'vertical'"
      :side="p.side || undefined"
      :align="p.align || undefined"
      :density="p.density || undefined"
      :truncate-line="p.truncate_line || undefined"
      :line-inset="p.line_inset || undefined"
      :line-color="p.line_color || undefined"
    >
      <VTimelineItem
        v-for="event in events"
        :key="event.id"
        :dot-color="event.dot_color || undefined"
        :size="event.dot_size || 'small'"
        :fill-dot="event.fill_dot || false"
        :icon="event.icon || undefined"
        :hide-dot="event.hide_dot || false"
      >
        <!-- Opposite slot (date / label) -->
        <template v-if="event.opposite" #opposite>
          <span :style="event.dot_color ? `color: rgb(var(--v-theme-${event.dot_color}))` : ''">
            {{ event.opposite }}
          </span>
        </template>

        <!-- Icon slot for fill-dot with icon -->
        <template v-if="event.fill_dot && event.icon" #icon>
          <AppIcon :icon="event.icon" class="text-[16px] text-white" />
        </template>

        <!-- ── plain ──────────────────────────────────────────────── -->
        <template v-if="cardStyle === 'plain'">
          <div class="d-flex" v-if="!event.opposite && event.title">
            <div>
              <strong v-if="event.title">{{ event.title }}</strong>
              <div v-if="event.body" class="text-body-2 text-medium-emphasis mt-1">{{ event.body }}</div>
            </div>
          </div>
          <div v-else>
            <strong v-if="event.title" :style="event.dot_color ? `color: rgb(var(--v-theme-${event.dot_color}))` : ''">
              {{ event.title }}
            </strong>
            <div v-if="event.body" class="text-body-2 text-medium-emphasis mt-1">{{ event.body }}</div>
          </div>
        </template>

        <!-- ── card ──────────────────────────────────────────────── -->
        <VCard v-else-if="cardStyle === 'card'" density="compact" border flat>
          <VCardTitle v-if="event.title" class="text-subtitle-1">{{ event.title }}</VCardTitle>
          <VCardText v-if="event.body" class="text-body-2">{{ event.body }}</VCardText>
        </VCard>

        <!-- ── alert ──────────────────────────────────────────────── -->
        <VAlert
          v-else-if="cardStyle === 'alert'"
          :color="event.dot_color || 'primary'"
          :icon="event.icon ? `$${event.icon}` : undefined"
          :model-value="true"
          density="compact"
        >
          <strong v-if="event.title" class="d-block mb-1">{{ event.title }}</strong>
          <span v-if="event.body" class="text-body-2">{{ event.body }}</span>
        </VAlert>

        <!-- ── colored-card ───────────────────────────────────────── -->
        <VCard v-else-if="cardStyle === 'colored-card'">
          <VCardTitle
            :class="event.dot_color ? `bg-${event.dot_color}` : 'bg-primary'"
            class="d-flex align-center gap-3"
          >
            <AppIcon :icon="event.icon" class="text-[20px]" v-if="event.icon" />
            <span class="font-weight-light">{{ event.title }}</span>
          </VCardTitle>
          <VCardText v-if="event.body" class="pt-3 text-body-2">{{ event.body }}</VCardText>
        </VCard>

      </VTimelineItem>
    </VTimeline>
  </div>
</template>
