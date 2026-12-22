<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Local question state ───────────────────────────────────────────────────────

interface Option {
  id: string
  text: string
  correct: boolean
}

interface Question {
  id: string
  question_text: string
  type: 'single' | 'multiple'
  options: Option[]
  explanation?: string
}

const localQuestions = ref<Question[]>(JSON.parse(JSON.stringify(p.value.questions ?? [])))

function pushUpdate() {
  update('questions', JSON.parse(JSON.stringify(localQuestions.value)))
}

// ── Question CRUD ──────────────────────────────────────────────────────────────

function addQuestion() {
  localQuestions.value.push({
    id: crypto.randomUUID(),
    question_text: '',
    type: 'single',
    options: [
      { id: crypto.randomUUID(), text: '', correct: false },
      { id: crypto.randomUUID(), text: '', correct: false },
    ],
    explanation: '',
  })
  pushUpdate()
}

function removeQuestion(qi: number) {
  localQuestions.value.splice(qi, 1)
  pushUpdate()
}

function moveUp(qi: number) {
  if (qi === 0) return
  const [q] = localQuestions.value.splice(qi, 1)
  localQuestions.value.splice(qi - 1, 0, q)
  pushUpdate()
}

function moveDown(qi: number) {
  if (qi >= localQuestions.value.length - 1) return
  const [q] = localQuestions.value.splice(qi, 1)
  localQuestions.value.splice(qi + 1, 0, q)
  pushUpdate()
}

function updateQuestionText(qi: number, text: string) {
  localQuestions.value[qi].question_text = text
  pushUpdate()
}

function updateQuestionType(qi: number, type: 'single' | 'multiple') {
  localQuestions.value[qi].type = type
  if (type === 'single') {
    const opts = localQuestions.value[qi].options
    const firstCorrect = opts.findIndex(o => o.correct)
    opts.forEach((o, i) => {
      o.correct = i === firstCorrect && firstCorrect !== -1
    })
  }
  pushUpdate()
}

function updateExplanation(qi: number, text: string) {
  localQuestions.value[qi].explanation = text
  pushUpdate()
}

// ── Option CRUD ────────────────────────────────────────────────────────────────

function addOption(qi: number) {
  localQuestions.value[qi].options.push({ id: crypto.randomUUID(), text: '', correct: false })
  pushUpdate()
}

function removeOption(qi: number, oi: number) {
  localQuestions.value[qi].options.splice(oi, 1)
  pushUpdate()
}

function updateOptionText(qi: number, oi: number, text: string) {
  localQuestions.value[qi].options[oi].text = text
  pushUpdate()
}

function setCorrect(qi: number, oi: number, val: boolean) {
  const q = localQuestions.value[qi]
  if (q.type === 'single') {
    q.options.forEach((o, i) => {
      o.correct = i === oi ? val : false
    })
  } else {
    q.options[oi].correct = val
  }
  pushUpdate()
}
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <!-- Tabs -->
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
                  <div class="text-[11px] text-gray-500 mb-1">
                    Quiz title <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.title as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="Knowledge check"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('title', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Pass score — {{ p.pass_score ?? 70 }}%
                  </div>
                  <VSlider
                    :model-value="(p.pass_score as number) ?? 70"
                    min="0"
                    max="100"
                    step="5"
                    color="primary"
                    hide-details
                    @update:model-value="v => update('pass_score', v)"
                  />
                </div>

                <VDivider />

                <div class="space-y-1">
                  <div class="flex items-center justify-between py-1">
                    <div>
                      <span class="text-[13px] text-gray-700">Show correct answers</span>
                      <p class="text-[10px] text-gray-400">Highlight right/wrong after submit</p>
                    </div>
                    <VSwitch
                      :model-value="(p.show_answers ?? true) !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('show_answers', v)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-1">
                    <span class="text-[13px] text-gray-700">Allow retries</span>
                    <VSwitch
                      :model-value="(p.retry ?? true) !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('retry', v)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-1">
                    <span class="text-[13px] text-gray-700">Randomise question order</span>
                    <VSwitch
                      :model-value="!!p.randomise"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('randomise', v)"
                      inset
                    />
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Questions -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Questions
              <span class="ml-2 text-[11px] text-gray-400 font-normal">{{
                localQuestions.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <!-- No questions placeholder -->
                <div v-if="localQuestions.length === 0" class="text-center py-6 text-gray-400">
                  <AppIcon icon="quiz" class="text-3xl block mb-1 text-gray-300" />
                  <p class="text-xs">No questions yet</p>
                </div>

                <!-- Question cards -->
                <div
                  v-for="(q, qi) in localQuestions"
                  :key="q.id"
                  class="border border-gray-200 rounded-xl overflow-hidden"
                >
                  <!-- Question header -->
                  <div
                    class="flex items-center gap-1.5 px-2.5 py-2 bg-gray-50 border-b border-gray-200"
                  >
                    <span class="text-[11px] font-semibold text-gray-500 shrink-0"
                      >Q{{ qi + 1 }}</span
                    >

                    <!-- Type toggle -->
                    <div
                      class="flex rounded-lg border border-gray-200 overflow-hidden text-[10px] shrink-0"
                    >
                      <button
                        class="px-2 py-0.5 transition-colors"
                        :class="
                          q.type === 'single'
                            ? 'bg-blue-500 text-white'
                            : 'bg-white text-gray-500 hover:bg-gray-50'
                        "
                        @click="updateQuestionType(qi, 'single')"
                      >
                        Single
                      </button>
                      <button
                        class="px-2 py-0.5 transition-colors border-l border-gray-200"
                        :class="
                          q.type === 'multiple'
                            ? 'bg-blue-500 text-white'
                            : 'bg-white text-gray-500 hover:bg-gray-50'
                        "
                        @click="updateQuestionType(qi, 'multiple')"
                      >
                        Multi
                      </button>
                    </div>

                    <div class="ml-auto flex items-center gap-0.5">
                      <button
                        class="w-6 h-6 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-200 disabled:opacity-30 transition-colors"
                        :disabled="qi === 0"
                        @click="moveUp(qi)"
                      >
                        <AppIcon icon="arrow_upward" class="text-[14px]" />
                      </button>
                      <button
                        class="w-6 h-6 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-200 disabled:opacity-30 transition-colors"
                        :disabled="qi === localQuestions.length - 1"
                        @click="moveDown(qi)"
                      >
                        <AppIcon icon="arrow_downward" class="text-[14px]" />
                      </button>
                      <button
                        class="w-6 h-6 flex items-center justify-center rounded text-red-300 hover:text-red-600 hover:bg-red-50 transition-colors"
                        @click="removeQuestion(qi)"
                      >
                        <AppIcon icon="delete" class="text-[14px]" />
                      </button>
                    </div>
                  </div>

                  <!-- Question body -->
                  <div class="p-2.5 space-y-2.5">
                    <!-- Question text -->
                    <VTextField
                      :model-value="q.question_text"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      placeholder="Question text…"
                      class="border rounded-lg border-neutral-300 overflow-hidden"
                      @update:model-value="v => updateQuestionText(qi, v)"
                    />

                    <!-- Options -->
                    <div class="space-y-1.5">
                      <div
                        v-for="(opt, oi) in q.options"
                        :key="opt.id"
                        class="flex items-center gap-1.5"
                      >
                        <!-- Correct toggle -->
                        <button
                          class="w-5 h-5 shrink-0 rounded-full border-2 flex items-center justify-center transition-colors"
                          :class="
                            opt.correct
                              ? 'border-green-500 bg-green-500 text-white'
                              : 'border-gray-300 hover:border-green-400'
                          "
                          :title="opt.correct ? 'Mark as incorrect' : 'Mark as correct'"
                          @click="setCorrect(qi, oi, !opt.correct)"
                        >
                          <AppIcon icon="check" class="text-[11px]" v-if="opt.correct" />
                        </button>

                        <!-- Option text -->
                        <VTextField
                          :model-value="opt.text"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          :placeholder="`Option ${oi + 1}…`"
                          class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                          @update:model-value="v => updateOptionText(qi, oi, v)"
                        />

                        <!-- Remove option -->
                        <button
                          class="w-5 h-5 shrink-0 flex items-center justify-center rounded text-gray-300 hover:text-red-500 transition-colors"
                          :disabled="q.options.length <= 1"
                          @click="removeOption(qi, oi)"
                        >
                          <AppIcon icon="close" class="text-[14px]" />
                        </button>
                      </div>

                      <!-- Add option -->
                      <button
                        class="w-full flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] text-gray-500 hover:text-blue-600 hover:bg-blue-50 border border-dashed border-gray-200 hover:border-blue-300 transition-colors"
                        @click="addOption(qi)"
                      >
                        <AppIcon icon="add" class="text-[14px]" />
                        Add option
                      </button>
                    </div>

                    <!-- Explanation -->
                    <div>
                      <div class="text-[10px] text-gray-400 mb-1">
                        Explanation <span class="text-gray-300">(shown after submit)</span>
                      </div>
                      <VTextField
                        :model-value="q.explanation ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        placeholder="Optional explanation…"
                        class="border rounded-lg border-neutral-300 overflow-hidden"
                        @update:model-value="v => updateExplanation(qi, v)"
                      />
                    </div>
                  </div>
                </div>

                <!-- Add question button -->
                <button
                  class="w-full flex items-center justify-center gap-1.5 py-2.5 rounded-xl border-2 border-dashed border-gray-200 text-sm text-gray-500 hover:text-blue-600 hover:border-blue-300 hover:bg-blue-50 transition-colors"
                  @click="addQuestion"
                >
                  <AppIcon icon="add_circle" class="text-[18px]" />
                  Add Question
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
