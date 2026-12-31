<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useSwipe } from '@vueuse/core'
import type { AnyBlock } from '@/types/tutorial'
import { useThemeColour } from '@/composables/useThemeColour'
import type { FlashCard } from '@/types/blocks'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { blockProgressUrl } from '@/utils/blockId'

const props = defineProps<{ block: AnyBlock; tutorialId: string }>()

const p = computed(() => props.block.props as Record<string, any>)
const colour = useThemeColour()
const auth = useAuthStore()

// ── Deck ───────────────────────────────────────────────────────────────────────

function shuffled(arr: FlashCard[]): FlashCard[] {
  const a = [...arr]
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  return a
}

const allCards = computed<FlashCard[]>(() => {
  const raw = p.value.cards ?? []
  return p.value.shuffle ? shuffled(raw) : raw
})

const known = ref<Set<string>>(new Set())
const learning = ref<Set<string>>(new Set())
const reviewOnly = ref(false)

const deck = computed<FlashCard[]>(() =>
  reviewOnly.value ? allCards.value.filter(c => !known.value.has(c.id)) : allCards.value,
)

// ── Navigation ─────────────────────────────────────────────────────────────────

const currentIdx = ref(0)
const isFlipped = ref(false)
const showHint = ref(false)
const cardRef = ref<HTMLElement | null>(null)

const currentCard = computed(() => deck.value[currentIdx.value] ?? null)
const isComplete = computed(
  () => known.value.size === allCards.value.length && allCards.value.length > 0,
)

function show(index: number) {
  const n = deck.value.length
  currentIdx.value = n ? (index + n) % n : 0
  isFlipped.value = false
  showHint.value = false
}
const go = (delta: number) => show(currentIdx.value + delta)

function flip() {
  if (!currentCard.value) return
  isFlipped.value = !isFlipped.value
  showHint.value = false
}

// Swipe
const { direction, isSwiping } = useSwipe(cardRef, { threshold: 50 })
watch([isSwiping, direction], ([swiping]) => {
  if (!swiping) return
  if (direction.value === 'left') go(1)
  if (direction.value === 'right') go(-1)
})

// Keyboard: only while this deck has focus (click it or Tab to it), so Space
// still scrolls the page and other decks on it don't move. Keys pressed on
// the deck's own buttons do what the button does.
function onKey(e: KeyboardEvent) {
  const el = e.target as HTMLElement
  if (el.closest('input, textarea, select, button, a, [contenteditable="true"]')) return
  if (e.key === 'ArrowRight') go(1)
  if (e.key === 'ArrowLeft') go(-1)
  if (e.key === ' ') {
    e.preventDefault()
    flip()
  }
}
onMounted(() => loadProgress())

// ── Self-assessment ────────────────────────────────────────────────────────────

function markKnown(card: FlashCard) {
  known.value.add(card.id)
  learning.value.delete(card.id)
  saveProgress({ card_id: card.id, known: true })
  // "Review only" has just dropped this card, so the next one is in its place
  show(reviewOnly.value ? currentIdx.value : currentIdx.value + 1)
}

function markLearning(card: FlashCard) {
  learning.value.add(card.id)
  known.value.delete(card.id)
  saveProgress({ card_id: card.id, known: false })
  go(1)
}

/** From the first card, with none known. "Review again" does the same and shows
 *  only the cards not known yet. */
function reset(review = false) {
  known.value = new Set()
  learning.value = new Set()
  reviewOnly.value = review
  currentIdx.value = 0
  isFlipped.value = false
  saveProgress({ known: [], learning: [] })
}

// ── Backend progress ───────────────────────────────────────────────────────────

async function loadProgress() {
  if (!auth.isAuthenticated || !props.tutorialId) return
  const url = blockProgressUrl(props.tutorialId, 'flashcards', props.block.id) // Security model TH-65
  if (!url) return
  try {
    const res = await api.get<{ known: string[]; learning: string[] }>(url)
    // The author may have removed cards since.
    const cards = new Set(allCards.value.map(c => c.id))
    known.value = new Set((res.data.known ?? []).filter(id => cards.has(id)))
    learning.value = new Set((res.data.learning ?? []).filter(id => cards.has(id)))
  } catch {
    /* not yet saved — silently ignore */
  }
}

const unsaved = ref(false)

/** One card, or the whole deck. */
async function saveProgress(
  change: { card_id: string; known: boolean } | { known: string[]; learning: string[] },
) {
  if (!auth.isAuthenticated || !props.tutorialId) return
  const url = blockProgressUrl(props.tutorialId, 'flashcards', props.block.id) // Security model TH-65
  if (!url) return
  try {
    await ('card_id' in change ? api.post(url, change) : api.put(url, change))
    unsaved.value = false
  } catch {
    unsaved.value = true
  }
}
</script>

<template>
  <div
    class="w-full select-none rounded-brand"
    tabindex="0"
    aria-roledescription="flashcard deck"
    @keydown="onKey"
  >
    <!-- Empty state -->
    <div
      v-if="!allCards.length"
      class="rounded-brand border border-dashed border-b-border py-10 text-center text-b-muted"
    >
      <AppIcon icon="style" class="text-4xl block mb-2 text-b-faint" />
      <span class="text-sm">No cards configured</span>
    </div>

    <template v-else>
      <!-- Header -->
      <div class="flex items-center justify-between mb-3 px-1">
        <div class="flex items-center gap-2">
          <AppIcon icon="style" size="18" class="text-b-muted" />
          <span class="display text-[17px] font-semibold text-b-ink">{{
            p.title || 'Flashcards'
          }}</span>
        </div>
        <div class="flex items-center gap-2">
          <!-- Review mode toggle (shown after first card known) -->
          <button
            v-if="known.size > 0 && !isComplete"
            type="button"
            class="btn btn-sm"
            :aria-pressed="reviewOnly"
            @click="
              () => {
                reviewOnly = !reviewOnly
                currentIdx = 0
                isFlipped = false
              }
            "
          >
            {{ reviewOnly ? 'All cards' : 'Review only' }}
          </button>
          <span class="font-mono text-[12px] tabular-nums text-b-muted"
            >{{ currentIdx + 1 }} / {{ deck.length }}</span
          >
        </div>
      </div>

      <!-- Progress bar -->
      <div v-if="p.show_progress !== false" class="mb-4 px-1">
        <div
          class="mb-1.5 flex items-center justify-between font-mono text-[12px] tabular-nums text-b-muted"
        >
          <span>{{ known.size }} / {{ allCards.length }} known</span>
          <span>{{ Math.round((known.size / allCards.length) * 100) }}%</span>
        </div>
        <VProgressLinear
          aria-label="Cards known"
          :model-value="(known.size / allCards.length) * 100"
          :color="colour('success')"
          bg-color="var(--b-surface-2)"
          :bg-opacity="1"
          rounded
          height="4"
        />
      </div>

      <!-- Completion screen -->
      <div
        v-if="isComplete"
        class="rounded-brand border border-b-border bg-st-success-tint px-5 py-8 text-center"
      >
        <AppIcon icon="check_circle" size="32" class="mx-auto mb-3 block text-st-success" />
        <p class="display mb-1 text-[20px] font-semibold text-b-ink">All done!</p>
        <p class="mb-5 text-[14px] text-b-ink2">
          You've marked all {{ allCards.length }} cards as known.
        </p>
        <div class="flex flex-wrap justify-center gap-3">
          <VBtn variant="tonal" :color="colour('success')" @click="reset()">Start over</VBtn>
          <VBtn variant="outlined" :color="colour('warning')" @click="reset(true)">
            Review again
          </VBtn>
        </div>
      </div>

      <template v-else-if="currentCard">
        <!-- Card scene (3D flip) -->
        <!-- The faces share one place, so the card is as tall as the longer one.
             A new card is a new element: turning the old one back would show
             the next answer on its way. -->
        <div ref="cardRef" class="card-scene mb-4 w-full">
          <div
            :key="currentCard.id"
            class="card w-full cursor-pointer"
            :class="{ flipped: isFlipped }"
            @click="flip"
          >
            <!-- Front -->
            <div
              class="card-face rounded-brand border border-b-border2 bg-b-card flex flex-col items-center justify-center p-6 text-center"
              :inert="isFlipped || undefined"
            >
              <!-- Tag -->
              <VChip
                v-if="p.show_tags !== false && currentCard.tag"
                size="x-small"
                :color="colour('primary')"
                variant="tonal"
                class="mb-3"
                >{{ currentCard.tag }}</VChip
              >

              <p class="display max-w-[36ch] text-[20px] font-semibold leading-snug text-b-ink">
                {{ currentCard.front }}
              </p>

              <!-- Hint -->
              <div class="mt-4">
                <button
                  v-if="currentCard.hint && !showHint"
                  type="button"
                  class="link text-[13px]"
                  @click.stop="showHint = true"
                >
                  Show hint
                </button>
                <p v-if="showHint" class="mt-1 text-[14px] text-b-ink2">
                  {{ currentCard.hint }}
                </p>
              </div>

              <p class="mt-6 text-[13px] text-b-muted">Click to reveal answer</p>
            </div>

            <!-- Back -->
            <div
              class="card-face card-back rounded-brand border border-brand bg-b-card flex flex-col items-center justify-center p-6 text-center"
              :inert="!isFlipped || undefined"
            >
              <VChip
                v-if="p.show_tags !== false && currentCard.tag"
                size="x-small"
                :color="colour('primary')"
                variant="tonal"
                class="mb-3"
                >{{ currentCard.tag }}</VChip
              >

              <p class="max-w-[46ch] text-[17px] leading-relaxed text-b-ink">
                {{ currentCard.back }}
              </p>
            </div>
          </div>
        </div>

        <!-- Self-assessment (shown after flip) -->
        <div v-if="isFlipped" class="flex gap-3 mb-4">
          <VBtn
            :color="colour('warning')"
            variant="tonal"
            class="flex-1"
            @click="markLearning(currentCard)"
          >
            <AppIcon icon="replay" class="text-[16px] mr-1" />
            Still learning
          </VBtn>
          <VBtn
            :color="colour('success')"
            variant="tonal"
            class="flex-1"
            @click="markKnown(currentCard)"
          >
            <AppIcon icon="check_circle" class="text-[16px] mr-1" />
            Got it
          </VBtn>
        </div>

        <!-- Navigation -->
        <div class="flex items-center justify-between gap-3">
          <VBtn
            variant="outlined"
            size="small"
            aria-label="Previous card"
            :disabled="deck.length <= 1"
            @click="go(-1)"
          >
            <AppIcon icon="arrow_back" class="text-[16px]" />
          </VBtn>

          <button type="button" class="btn flex-1" @click="flip">
            {{ isFlipped ? 'Hide answer' : 'Reveal answer' }}
          </button>

          <VBtn
            variant="outlined"
            size="small"
            aria-label="Next card"
            :disabled="deck.length <= 1"
            @click="go(1)"
          >
            <AppIcon icon="arrow_forward" class="text-[16px]" />
          </VBtn>
        </div>

        <!-- Known indicator for current card -->
        <div
          v-if="known.has(currentCard.id) || learning.has(currentCard.id)"
          class="mt-2 text-center"
        >
          <VChip
            :color="colour(known.has(currentCard.id) ? 'success' : 'warning')"
            variant="tonal"
            size="x-small"
          >
            {{ known.has(currentCard.id) ? '✓ Known' : '↺ Still learning' }}
          </VChip>
        </div>
      </template>
      <!-- The card is marked here, but not on the reader's account -->
      <p v-if="unsaved" role="status" class="mt-3 text-center text-[14px] text-b-muted">
        Your last change wasn't saved. It is only on this page.
      </p>
    </template>
  </div>
</template>

<style scoped>
.card-scene {
  perspective: 1000px;
}
.card {
  display: grid;
  min-height: 220px;
  transform-style: preserve-3d;
  transition: transform 0.5s;
}
.card-face {
  grid-area: 1 / 1;
  min-width: 0;
  overflow-wrap: anywhere;
  backface-visibility: hidden;
}
.card.flipped,
.card-back {
  transform: rotateY(180deg);
}
@media (prefers-reduced-motion: reduce) {
  .card {
    transition: none;
  }
}
</style>
