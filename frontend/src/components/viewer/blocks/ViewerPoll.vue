<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { AnyBlock } from '@/types/tutorial'
import type { PollProps } from '@/types/blocks'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { pollUrl } from '@/utils/blockId'
import { pollOptions } from '@/utils/poll'

const props = defineProps<{ block: AnyBlock; tutorialId: string; bgOverride?: string }>()

interface Poll {
  my_vote: string[] | null
  results: { voters: number; options: { option_id: string; votes: number }[] } | null
}

const auth = useAuthStore()
const router = useRouter()

const p = computed(() => props.block.props as PollProps)
const options = computed(() => pollOptions(p.value))

// `closed`: the poll isn't in a published tutorial, as in the builder.
const state = ref<'loading' | 'open' | 'closed' | 'failed'>('loading')
const poll = ref<Poll>({ my_vote: null, results: null })
const selected = ref<Set<string>>(new Set())
const sending = ref(false)
const refused = ref(false)

const url = computed(() =>
  props.tutorialId ? pollUrl(props.tutorialId, props.block.id) : undefined,
)
const voted = computed(() => poll.value.my_vote !== null)
/** The reader's own vote is for an option that the author has since removed. */
const voteGone = computed(() => poll.value.my_vote?.length === 0)
const canVote = computed(
  () => auth.isAuthenticated && !voted.value && ['loading', 'open'].includes(state.value),
)

const votes = computed(
  () => new Map(poll.value.results?.options.map(o => [o.option_id, o.votes]) ?? []),
)
const voters = computed(() => poll.value.results?.voters ?? 0)

/** Of the people who voted, so several choices can add up to more than 100. */
function percent(id: string): number {
  return voters.value ? Math.round(((votes.value.get(id) ?? 0) / voters.value) * 100) : 0
}

const turnout = computed(() => {
  if (!voters.value) return 'Nobody has voted yet.'
  return voters.value === 1 ? '1 person has voted.' : `${voters.value} people have voted.`
})

const isMine = (id: string) =>
  voted.value ? !!poll.value.my_vote?.includes(id) : selected.value.has(id)

function toggle(id: string) {
  if (!p.value.multiple) selected.value = new Set([id])
  else if (!selected.value.delete(id)) selected.value.add(id)
}

const statusOf = (error: unknown) =>
  (error as { response?: { status?: number } } | undefined)?.response?.status

async function load() {
  if (!url.value) {
    state.value = 'closed'
    return
  }
  state.value = 'loading'
  try {
    poll.value = (await api.get<Poll>(url.value)).data
    state.value = 'open'
  } catch (error) {
    state.value = statusOf(error) === 404 ? 'closed' : 'failed'
  }
}

async function vote() {
  if (!url.value || !selected.value.size || sending.value) return
  sending.value = true
  refused.value = false
  try {
    const answer = await api.post<Poll>(`${url.value}/votes`, { option_ids: [...selected.value] })
    poll.value = answer.data
  } catch (error) {
    // Voted already, in another tab or on another device: show that vote.
    if (statusOf(error) === 409) await load()
    else refused.value = true
  } finally {
    sending.value = false
  }
}

onMounted(load)
</script>

<template>
  <div
    class="overflow-hidden rounded-brand border border-b-border bg-b-card"
    :style="bgOverride ? { backgroundColor: bgOverride } : undefined"
  >
    <div class="flex items-center gap-2 border-b border-b-border bg-b-surface px-4 py-2.5 sm:px-5">
      <AppIcon icon="ballot" size="18" class="text-b-muted" />
      <span class="text-[14px] font-semibold text-b-ink">Poll</span>
      <span v-if="p.multiple" class="ml-auto font-mono text-[12px] text-b-muted"
        >Multiple choice</span
      >
    </div>

    <p
      v-if="!p.question && !options.length"
      class="px-4 py-9 text-center text-[13px] text-b-muted sm:px-5"
    >
      No poll configured
    </p>

    <div
      v-else
      class="space-y-4 px-4 py-5 sm:px-5"
      role="group"
      :aria-labelledby="`${block.id}-question`"
    >
      <div>
        <p
          :id="`${block.id}-question`"
          class="max-w-(--reading-measure) text-[16px] font-semibold leading-snug text-b-ink"
        >
          {{ p.question || 'Poll' }}
        </p>
        <p v-if="p.multiple && canVote" class="mt-1 text-sm text-b-muted">
          Choose one or more, then vote.
        </p>
      </div>

      <ul class="space-y-2">
        <li v-for="option in options" :key="option.id">
          <component
            :is="canVote ? 'button' : 'div'"
            :type="canVote ? 'button' : undefined"
            :aria-pressed="canVote ? selected.has(option.id) : undefined"
            class="poll-option relative flex min-h-11 w-full items-center gap-3 overflow-hidden rounded-brand border px-3.5 py-2 text-left text-[15px] text-b-ink"
            :class="[
              isMine(option.id) ? 'border-brand' : 'border-b-border',
              canVote ? 'cursor-pointer hover:border-brand' : '',
            ]"
            @click="canVote && toggle(option.id)"
          >
            <span
              v-if="poll.results"
              class="poll-bar absolute inset-y-0 left-0"
              :class="isMine(option.id) ? 'bg-brand/14' : 'bg-b-surface2'"
              :style="{ width: `${percent(option.id)}%` }"
            />
            <span
              v-if="canVote || state === 'closed' || isMine(option.id)"
              class="relative flex h-5 w-5 shrink-0 items-center justify-center border"
              :class="[
                p.multiple ? 'rounded-chip' : 'rounded-full',
                isMine(option.id) ? 'border-brand bg-brand text-brand-on' : 'border-b-subtle',
              ]"
            >
              <AppIcon v-if="isMine(option.id)" icon="check" class="text-[14px]" />
            </span>
            <span class="relative min-w-0 flex-1 break-words">
              {{ option.text }}
              <span v-if="voted && isMine(option.id)" class="sr-only">(your vote)</span>
            </span>
            <span
              v-if="poll.results"
              class="relative shrink-0 font-mono text-[13px] tabular-nums text-b-ink2"
            >
              {{ percent(option.id) }}%
              <span class="text-b-muted">({{ votes.get(option.id) ?? 0 }})</span>
            </span>
          </component>
        </li>
      </ul>
      <p v-if="!options.length" class="text-sm text-b-muted">No options configured.</p>

      <div aria-live="polite" class="space-y-1 text-sm text-b-muted">
        <p v-if="voteGone">You have voted. The option you chose is no longer in this poll.</p>
        <p v-else-if="voted">Thanks for voting.</p>
        <p v-if="poll.results">
          {{ turnout }}
        </p>
        <p v-if="refused" class="text-st-danger">Your vote wasn't saved. Try again.</p>
      </div>

      <p v-if="state === 'failed'" class="text-sm text-b-muted">
        The poll couldn't be loaded.
        <button type="button" class="text-b-ink underline underline-offset-2" @click="load">
          Try again
        </button>
      </p>
      <p v-else-if="state === 'closed'" class="text-sm text-b-muted">
        Readers can vote once the tutorial is published.
      </p>
      <VBtn
        v-else-if="canVote"
        color="primary"
        block
        :loading="sending"
        :disabled="state !== 'open' || !selected.size"
        @click="vote"
      >
        Vote
      </VBtn>
      <p v-else-if="!auth.isAuthenticated" class="text-sm text-b-muted">
        <RouterLink
          :to="{ path: '/login', query: { redirect: router.currentRoute.value.fullPath } }"
          class="text-b-ink underline underline-offset-2"
          >Log in to participate</RouterLink
        >
      </p>
    </div>
  </div>
</template>

<style scoped>
.poll-bar {
  transition: width 400ms cubic-bezier(0.16, 1, 0.3, 1);
}
.poll-option:focus-visible {
  outline: 2px solid var(--brand-primary);
  outline-offset: 2px;
}
@media (prefers-reduced-motion: reduce) {
  .poll-bar {
    transition: none;
  }
}
</style>
