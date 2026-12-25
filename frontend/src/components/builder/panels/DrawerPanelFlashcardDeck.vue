<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { FlashCard } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import SwitchRow from './parts/SwitchRow.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Local card editing ─────────────────────────────────────────────────────

const localCards = ref<FlashCard[]>(JSON.parse(JSON.stringify(p.value.cards ?? [])))
const expandedCards = ref<number[]>([])

function pushCards() {
  update('cards', JSON.parse(JSON.stringify(localCards.value)))
}

function addCard() {
  const card: FlashCard = {
    id: crypto.randomUUID(),
    front: '',
    back: '',
    hint: '',
    tag: '',
  }
  localCards.value.push(card)
  expandedCards.value = [localCards.value.length - 1]
  pushCards()
}

function removeCard(idx: number) {
  localCards.value.splice(idx, 1)
  pushCards()
}

function moveCard(idx: number, dir: -1 | 1) {
  const target = idx + dir
  if (target < 0 || target >= localCards.value.length) return
  ;[localCards.value[idx], localCards.value[target]] = [
    localCards.value[target],
    localCards.value[idx],
  ]
  pushCards()
}

function updateCardField(idx: number, key: keyof FlashCard, value: string) {
  ;(localCards.value[idx] as any)[key] = value
  pushCards()
}

const cardCount = computed(() => localCards.value.length)
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-b-border">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab" class="flex-1 overflow-y-auto">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VExpansionPanels multiple :model-value="[0, 1]">
          <!-- Settings -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Deck title</div>
                  <VTextField
                    aria-label="Deck title"
                    :model-value="p.title ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Flashcards"
                    @update:model-value="v => update('title', v || undefined)"
                  />
                </div>

                <SwitchRow
                  label="Shuffle cards"
                  hint="Randomise order on each load"
                  :on="!!p.shuffle"
                  @change="v => update('shuffle', v || undefined)"
                />

                <SwitchRow
                  label="Show progress bar"
                  hint="Known / total card count"
                  :on="p.show_progress !== false"
                  @change="v => update('show_progress', v ? undefined : false)"
                />

                <SwitchRow
                  label="Show tags"
                  hint="Display tag chip on each card"
                  :on="p.show_tags !== false"
                  @change="v => update('show_tags', v ? undefined : false)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Cards -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Cards<span class="insp-count">{{ cardCount }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <!-- Per-card editors -->
                <VExpansionPanels v-model="expandedCards" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="(card, idx) in localCards"
                    :key="card.id"
                    :value="idx"
                    elevation="0"
                    class="border border-b-border rounded-brand mb-1 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span class="text-[12px] font-semibold text-b-muted shrink-0">{{
                          idx + 1
                        }}</span>
                        <span class="text-[12px] text-b-ink2 truncate">{{
                          card.front || 'Untitled card'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>
                    <VExpansionPanelText>
                      <div class="space-y-2">
                        <div>
                          <div class="insp-label">Front (question)</div>
                          <VTextarea
                            aria-label="Front (question)"
                            :model-value="card.front"
                            density="compact"
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="What is...?"
                            @update:model-value="v => updateCardField(idx, 'front', v)"
                          />
                        </div>

                        <div>
                          <div class="insp-label">Back (answer)</div>
                          <VTextarea
                            aria-label="Back (answer)"
                            :model-value="card.back"
                            density="compact"
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="The answer is..."
                            @update:model-value="v => updateCardField(idx, 'back', v)"
                          />
                        </div>

                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="insp-label">Hint (optional)</div>
                            <VTextField
                              aria-label="Hint (optional)"
                              :model-value="card.hint ?? ''"
                              density="compact"
                              hide-details
                              placeholder="Think about..."
                              @update:model-value="v => updateCardField(idx, 'hint', v)"
                            />
                          </div>
                          <div>
                            <div class="insp-label">Tag (optional)</div>
                            <VTextField
                              aria-label="Tag (optional)"
                              :model-value="card.tag ?? ''"
                              density="compact"
                              hide-details
                              placeholder="e.g. GPIO"
                              @update:model-value="v => updateCardField(idx, 'tag', v)"
                            />
                          </div>
                        </div>

                        <!-- Card actions -->
                        <div class="flex items-center justify-between pt-1">
                          <div class="flex gap-1">
                            <button
                              type="button"
                              class="insp-icon"
                              title="Move up"
                              aria-label="Move up"
                              :disabled="idx === 0"
                              @click="moveCard(idx, -1)"
                            >
                              <AppIcon icon="arrow_upward" size="16" />
                            </button>
                            <button
                              type="button"
                              class="insp-icon"
                              title="Move down"
                              aria-label="Move down"
                              :disabled="idx === localCards.length - 1"
                              @click="moveCard(idx, 1)"
                            >
                              <AppIcon icon="arrow_downward" size="16" />
                            </button>
                          </div>
                          <button
                            type="button"
                            class="insp-action insp-danger"
                            @click="removeCard(idx)"
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <!-- Add card -->
                <button type="button" class="add-row" @click="addCard">
                  <AppIcon icon="add" size="16" />Add card
                </button>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>
        </VExpansionPanels>
      </VTabsWindowItem>

      <!-- ══════════════════════════════════════════════
            CONTAINER TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>
