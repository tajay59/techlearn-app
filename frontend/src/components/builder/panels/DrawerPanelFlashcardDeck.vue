<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { FlashCard } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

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
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-gray-100">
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
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Deck title</div>
                  <VTextField
                    :model-value="p.title ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="Flashcards"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('title', v || undefined)"
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Shuffle cards</span>
                    <p class="text-[10px] text-gray-400">Randomise order on each load</p>
                  </div>
                  <VSwitch
                    :model-value="!!p.shuffle"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('shuffle', v || undefined)"
                    inset
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Show progress bar</span>
                    <p class="text-[10px] text-gray-400">Known / total card count</p>
                  </div>
                  <VSwitch
                    :model-value="p.show_progress !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('show_progress', v ? undefined : false)"
                    inset
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Show tags</span>
                    <p class="text-[10px] text-gray-400">Display tag chip on each card</p>
                  </div>
                  <VSwitch
                    :model-value="p.show_tags !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('show_tags', v ? undefined : false)"
                    inset
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Cards -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Cards
              <VChip size="x-small" class="ml-2" color="primary" variant="tonal">{{
                cardCount
              }}</VChip>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <!-- Per-card editors -->
                <VExpansionPanels v-model="expandedCards" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="(card, idx) in localCards"
                    :key="card.id"
                    :value="idx"
                    elevation="0"
                    class="border border-gray-200 rounded-xl mb-1 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span class="text-[11px] font-semibold text-gray-500 shrink-0">{{
                          idx + 1
                        }}</span>
                        <span class="text-[12px] text-gray-700 truncate">{{
                          card.front || 'Untitled card'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>
                    <VExpansionPanelText>
                      <div class="space-y-2 pb-1">
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Front (question)</div>
                          <VTextarea
                            :model-value="card.front"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="What is...?"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateCardField(idx, 'front', v)"
                          />
                        </div>

                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Back (answer)</div>
                          <VTextarea
                            :model-value="card.back"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="The answer is..."
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateCardField(idx, 'back', v)"
                          />
                        </div>

                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Hint (optional)</div>
                            <VTextField
                              :model-value="card.hint ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              placeholder="Think about..."
                              class="border rounded-lg border-neutral-300 overflow-hidden"
                              @update:model-value="v => updateCardField(idx, 'hint', v)"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Tag (optional)</div>
                            <VTextField
                              :model-value="card.tag ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              placeholder="e.g. GPIO"
                              class="border rounded-lg border-neutral-300 overflow-hidden"
                              @update:model-value="v => updateCardField(idx, 'tag', v)"
                            />
                          </div>
                        </div>

                        <!-- Card actions -->
                        <div class="flex items-center justify-between pt-1">
                          <div class="flex gap-1">
                            <VBtn
                              icon
                              size="x-small"
                              variant="text"
                              color="gray"
                              :disabled="idx === 0"
                              title="Move up"
                              @click="moveCard(idx, -1)"
                            >
                              <AppIcon icon="arrow_upward" class="text-[14px]" />
                            </VBtn>
                            <VBtn
                              icon
                              size="x-small"
                              variant="text"
                              color="gray"
                              :disabled="idx === localCards.length - 1"
                              title="Move down"
                              @click="moveCard(idx, 1)"
                            >
                              <AppIcon icon="arrow_downward" class="text-[14px]" />
                            </VBtn>
                          </div>
                          <VBtn
                            size="x-small"
                            variant="text"
                            color="error"
                            @click="removeCard(idx)"
                          >
                            <AppIcon icon="delete" class="text-[14px] mr-0.5" />
                            Remove
                          </VBtn>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <!-- Add card -->
                <button
                  class="w-full py-2 rounded-xl border border-dashed border-gray-300 text-xs text-gray-400 hover:border-blue-400 hover:text-blue-500 transition-colors flex items-center justify-center gap-1"
                  @click="addCard"
                >
                  <AppIcon icon="add" class="text-[14px]" />
                  Add card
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
