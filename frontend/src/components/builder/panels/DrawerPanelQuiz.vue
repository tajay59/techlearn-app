<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import SwitchRow from './parts/SwitchRow.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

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

const QUESTION_TYPES = [
  { value: 'single', label: 'Single' },
  { value: 'multiple', label: 'Multi' },
] as const
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <!-- Tabs -->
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
                  <div class="insp-label">
                    Quiz title <span class="text-b-muted">(optional)</span>
                  </div>
                  <VTextField
                    aria-label="Quiz title"
                    :model-value="(p.title as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Knowledge check"
                    @update:model-value="v => update('title', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Pass score — {{ p.pass_score ?? 70 }}%</div>
                  <VSlider
                    :aria-label="`Pass score — ${p.pass_score ?? 70}%`"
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
                  <SwitchRow
                    label="Show correct answers"
                    hint="Highlight right/wrong after submit"
                    :on="(p.show_answers ?? true) !== false"
                    @change="v => update('show_answers', v)"
                  />

                  <SwitchRow
                    label="Allow retries"
                    :on="(p.retry ?? true) !== false"
                    @change="v => update('retry', v)"
                  />

                  <SwitchRow
                    label="Randomise question order"
                    :on="!!p.randomise"
                    @change="v => update('randomise', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Questions -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Questions
              <span class="ml-2 text-[12px] text-b-muted font-normal">{{
                localQuestions.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <!-- No questions placeholder -->
                <div v-if="localQuestions.length === 0" class="text-center py-6 text-b-muted">
                  <AppIcon icon="quiz" class="text-3xl block mb-1 text-b-muted" />
                  <p class="text-xs">No questions yet</p>
                </div>

                <!-- Question cards -->
                <div
                  v-for="(q, qi) in localQuestions"
                  :key="q.id"
                  class="border border-b-border rounded-brand overflow-hidden"
                >
                  <!-- Question header -->
                  <div
                    class="flex items-center gap-1.5 px-2.5 py-2 bg-b-surface border-b border-b-border"
                  >
                    <span class="text-[12px] font-semibold text-b-muted shrink-0"
                      >Q{{ qi + 1 }}</span
                    >

                    <ChoiceBar
                      class="w-36"
                      label="Question type"
                      :model-value="q.type"
                      :options="QUESTION_TYPES"
                      @update:model-value="v => updateQuestionType(qi, v!)"
                    />

                    <div class="ml-auto flex items-center gap-0.5">
                      <button
                        type="button"
                        class="insp-icon"
                        title="Move up"
                        aria-label="Move up"
                        :disabled="qi === 0"
                        @click="moveUp(qi)"
                      >
                        <AppIcon icon="arrow_upward" size="16" />
                      </button>
                      <button
                        type="button"
                        class="insp-icon"
                        title="Move down"
                        aria-label="Move down"
                        :disabled="qi === localQuestions.length - 1"
                        @click="moveDown(qi)"
                      >
                        <AppIcon icon="arrow_downward" size="16" />
                      </button>
                      <button
                        type="button"
                        class="insp-icon insp-remove"
                        title="Remove question"
                        aria-label="Remove question"
                        @click="removeQuestion(qi)"
                      >
                        <AppIcon icon="delete" size="16" />
                      </button>
                    </div>
                  </div>

                  <!-- Question body -->
                  <div class="p-2.5 space-y-2.5">
                    <!-- Question text -->
                    <VTextField
                      :model-value="q.question_text"
                      density="compact"
                      hide-details
                      placeholder="Question text…"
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
                          type="button"
                          class="insp-icon"
                          :class="opt.correct && 'bg-st-success-tint !text-st-success'"
                          :title="opt.correct ? 'Mark as incorrect' : 'Mark as correct'"
                          :aria-label="opt.correct ? 'Mark as incorrect' : 'Mark as correct'"
                          @click="setCorrect(qi, oi, !opt.correct)"
                        >
                          <AppIcon
                            :icon="opt.correct ? 'check_circle' : 'radio_button_unchecked'"
                            size="18"
                          />
                        </button>

                        <!-- Option text -->
                        <VTextField
                          :model-value="opt.text"
                          density="compact"
                          hide-details
                          :placeholder="`Option ${oi + 1}…`"
                          class="flex-1"
                          @update:model-value="v => updateOptionText(qi, oi, v)"
                        />

                        <!-- Remove option -->
                        <button
                          type="button"
                          class="insp-icon insp-remove"
                          title="Remove option"
                          aria-label="Remove option"
                          :disabled="q.options.length <= 1"
                          @click="removeOption(qi, oi)"
                        >
                          <AppIcon icon="close" size="16" />
                        </button>
                      </div>

                      <!-- Add option -->
                      <button type="button" class="add-row" @click="addOption(qi)">
                        <AppIcon icon="add" size="16" />Add option
                      </button>
                    </div>

                    <!-- Explanation -->
                    <div>
                      <div class="insp-label">
                        Explanation <span class="text-b-muted">(shown after submit)</span>
                      </div>
                      <VTextField
                        aria-label="Explanation"
                        :model-value="q.explanation ?? ''"
                        density="compact"
                        hide-details
                        placeholder="Optional explanation…"
                        @update:model-value="v => updateExplanation(qi, v)"
                      />
                    </div>
                  </div>
                </div>

                <!-- Add question button -->
                <button type="button" class="add-row" @click="addQuestion">
                  <AppIcon icon="add" size="16" />Add Question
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
