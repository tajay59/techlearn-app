<script setup lang="ts">
import { computed } from 'vue'
import { useTheme } from 'vuetify'
import type { AnyBlock } from '@/types/tutorial'
import { useThemeColour } from '@/composables/useThemeColour'
import { LIGHT_TEXT, readableOn, textOn } from '@/utils/cssColour'

const props = defineProps<{ block: AnyBlock }>()

const p = computed(() => props.block.props as Record<string, any>)
const colour = useThemeColour()
const theme = useTheme()

/** The page the timeline sits on, and the card a coloured title sits on. */
const PAGE = 'var(--b-surface)'
function card(): string {
  const surface = theme.current.value.colors.surface
  return typeof surface === 'string' ? surface : 'var(--b-card)'
}

/** A filled title strip in the event's colour, with light or ink text, whichever reads. */
function filled(name: string | undefined) {
  const bg = colour(name) ?? ''
  return { backgroundColor: bg, color: textOn(bg, card()) }
}
/** Text in the event's colour, or ink where that colour wouldn't read on the page. */
function tinted(name: string | undefined) {
  return name ? { color: readableOn(colour(name), PAGE) } : undefined
}
/** The icon on a filled dot: light on Vuetify's dark default dot, else whichever reads. */
function onDot(name: string | undefined) {
  return { color: name ? textOn(colour(name), PAGE) : LIGHT_TEXT }
}
const events = computed(() => p.value.events ?? [])
const cardStyle = computed(() => p.value.card_style ?? 'plain')
</script>

<template>
  <div>
    <div
      v-if="!events.length"
      class="rounded-2xl border border-dashed border-b-border py-8 text-center text-b-muted"
    >
      <AppIcon icon="timeline" class="text-3xl block mb-1 text-b-faint" />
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
      :line-color="p.line_color ? colour(p.line_color, 'var(--b-border-2)') : undefined"
    >
      <VTimelineItem
        v-for="event in events"
        :key="event.id"
        :dot-color="event.dot_color ? colour(event.dot_color) : undefined"
        :size="event.dot_size || 'small'"
        :fill-dot="event.fill_dot || false"
        :icon="event.icon || undefined"
        :hide-dot="event.hide_dot || false"
      >
        <!-- Opposite slot (date / label) -->
        <template v-if="event.opposite" #opposite>
          <span :style="tinted(event.dot_color)">
            {{ event.opposite }}
          </span>
        </template>

        <!-- Icon slot for fill-dot with icon -->
        <template v-if="event.fill_dot && event.icon" #icon>
          <AppIcon :icon="event.icon" class="text-[16px]" :style="onDot(event.dot_color)" />
        </template>

        <!-- ── plain ──────────────────────────────────────────────── -->
        <template v-if="cardStyle === 'plain'">
          <div class="d-flex" v-if="!event.opposite && event.title">
            <div>
              <strong v-if="event.title">{{ event.title }}</strong>
              <div v-if="event.body" class="text-body-2 text-medium-emphasis mt-1">
                {{ event.body }}
              </div>
            </div>
          </div>
          <div v-else>
            <strong v-if="event.title" :style="tinted(event.dot_color)">
              {{ event.title }}
            </strong>
            <div v-if="event.body" class="text-body-2 text-medium-emphasis mt-1">
              {{ event.body }}
            </div>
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
          :color="colour(event.dot_color)"
          :style="{ color: textOn(colour(event.dot_color), card()) }"
          :icon="event.icon ? `$${event.icon}` : undefined"
          :model-value="true"
          density="compact"
        >
          <strong v-if="event.title" class="d-block mb-1">{{ event.title }}</strong>
          <span v-if="event.body" class="text-body-2">{{ event.body }}</span>
        </VAlert>

        <!-- ── colored-card ───────────────────────────────────────── -->
        <VCard v-else-if="cardStyle === 'colored-card'">
          <VCardTitle :style="filled(event.dot_color)" class="d-flex align-center gap-3">
            <AppIcon :icon="event.icon" class="text-[20px]" v-if="event.icon" />
            <span class="font-weight-light">{{ event.title }}</span>
          </VCardTitle>
          <VCardText v-if="event.body" class="pt-3 text-body-2">{{ event.body }}</VCardText>
        </VCard>
      </VTimelineItem>
    </VTimeline>
  </div>
</template>
