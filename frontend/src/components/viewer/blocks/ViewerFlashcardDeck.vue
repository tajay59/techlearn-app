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

function go(delta: number) {
  if (!deck.value.length) return
  currentIdx.value = (currentIdx.value + delta + deck.value.length) % deck.value.length
  isFlipped.value = false
  showHint.value = false
}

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
  if (currentIdx.value >= deck.value.length - 1) currentIdx.value = 0
  else go(1)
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
    class="w-full select-none rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
    tabindex="0"
    aria-roledescription="flashcard deck"
    @keydown="onKey"
  >
    <!-- Empty state -->
    <div
      v-if="!allCards.length"
      class="rounded-2xl border border-dashed border-gray-200 py-10 text-center text-gray-600"
    >
      <AppIcon icon="style" class="text-4xl block mb-2 text-gray-300" />
      <span class="text-sm">No cards configured</span>
    </div>

    <template v-else>
      <!-- Header -->
      <div class="flex items-center justify-between mb-3 px-1">
        <div class="flex items-center gap-2">
          <AppIcon icon="style" class="text-[18px] text-gray-400" />
          <span class="text-sm font-semibold text-gray-700">{{ p.title || 'Flashcards' }}</span>
        </div>
        <div class="flex items-center gap-2">
          <!-- Review mode toggle (shown after first card known) -->
          <button
            v-if="known.size > 0 && !isComplete"
            class="text-[11px] px-2 py-0.5 rounded-full border transition-colors"
            :class="
              reviewOnly
                ? 'border-orange-400 bg-orange-50 text-orange-600'
                : 'border-gray-200 text-gray-600 hover:border-gray-300'
            "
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
          <span class="text-xs text-gray-600 tabular-nums"
            >{{ currentIdx + 1 }} / {{ deck.length }}</span
          >
        </div>
      </div>

      <!-- Progress bar -->
      <div v-if="p.show_progress !== false" class="mb-4 px-1">
        <div class="flex items-center justify-between text-[11px] text-gray-600 mb-1">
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
          height="6"
        />
      </div>

      <!-- Completion screen -->
      <div
        v-if="isComplete"
        class="rounded-2xl border border-green-200 bg-green-50 p-8 text-center"
      >
        <AppIcon icon="celebration" class="text-5xl text-green-400 block mb-3" />
        <p class="text-lg font-semibold text-green-800 mb-1">All done!</p>
        <p class="text-sm text-green-600 mb-5">
          You've marked all {{ allCards.length }} cards as known.
        </p>
        <div class="flex gap-3 justify-center">
          <VBtn variant="tonal" :color="colour('success')" @click="reset()">Start over</VBtn>
          <VBtn variant="outlined" :color="colour('warning')" @click="reset(true)">
            Review again
          </VBtn>
        </div>
      </div>

      <template v-else-if="currentCard">
        <!-- Card scene (3D flip) -->
        <div class="card-scene w-full mb-4" style="perspective: 1000px; min-height: 220px">
          <div
            ref="cardRef"
            class="card w-full cursor-pointer"
            :class="{ flipped: isFlipped }"
            style="
              transform-style: preserve-3d;
              transition: transform 0.5s;
              position: relative;
              min-height: 220px;
            "
            @click="flip"
          >
            <!-- Front -->
            <div
              class="card-face rounded-2xl border border-gray-200 bg-white shadow-sm flex flex-col items-center justify-center p-6 text-center"
              style="backface-visibility: hidden; position: absolute; inset: 0"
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

              <p class="text-base font-medium text-gray-900 leading-relaxed">
                {{ currentCard.front }}
              </p>

              <!-- Hint -->
              <div class="mt-4">
                <button
                  v-if="currentCard.hint && !showHint"
                  class="text-xs text-gray-600 hover:text-gray-800 underline transition-colors"
                  @click.stop="showHint = true"
                >
                  Show hint
                </button>
                <p v-if="showHint" class="text-xs text-gray-500 italic mt-1">
                  {{ currentCard.hint }}
                </p>
              </div>

              <p class="text-[11px] text-gray-600 mt-6">Click to reveal answer</p>
            </div>

            <!-- Back -->
            <div
              class="card-face rounded-2xl border-2 border-blue-200 bg-blue-50 flex flex-col items-center justify-center p-6 text-center"
              style="
                backface-visibility: hidden;
                position: absolute;
                inset: 0;
                transform: rotateY(180deg);
              "
            >
              <VChip
                v-if="p.show_tags !== false && currentCard.tag"
                size="x-small"
                :color="colour('primary')"
                variant="tonal"
                class="mb-3"
                >{{ currentCard.tag }}</VChip
              >

              <p class="text-base text-gray-800 leading-relaxed">{{ currentCard.back }}</p>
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

          <button
            class="flex-1 py-2 rounded-xl border border-dashed border-gray-200 text-xs text-gray-600 hover:border-blue-300 hover:text-blue-500 transition-colors"
            @click="flip"
          >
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
      <p v-if="unsaved" role="status" class="mt-3 text-center text-sm text-b-muted">
        Your last change wasn't saved. It is only on this page.
      </p>
    </template>
  </div>
</template>

<style scoped>
.card.flipped {
  transform: rotateY(180deg);
}
</style>
