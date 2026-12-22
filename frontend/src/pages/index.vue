<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />

    <!-- ══ BANNER: slides an admin chose, checked against what exists ═══════════ -->
    <section
      v-if="!bannersReady || bannerSlides.length"
      class="border-b border-b-border bg-b-surface"
      aria-roledescription="carousel"
      aria-label="Featured"
      v-on="bannerHold"
    >
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-5 pb-5">
        <div class="flex items-center gap-3 mb-3.5">
          <span class="text-[13px] font-semibold text-b-ink">Featured</span>
          <span class="flex-1 h-px bg-b-border" />
          <span v-if="bannerSlides.length" class="font-mono text-[11px] text-b-muted">
            {{ String(bannerIndex + 1).padStart(2, '0') }} /
            {{ String(bannerSlides.length).padStart(2, '0') }} ·
            {{ bannerPaused ? 'paused' : 'auto'
            }}<span class="max-sm:hidden">{{ bannerPaused ? '' : ' 6.5s' }}</span>
          </span>
        </div>

        <!-- While the slides are checked: the card's own size, so nothing below jumps -->
        <div
          v-if="!bannersReady"
          class="rounded-brand border border-b-border bg-b-card aspect-[16/9] md:aspect-auto md:h-[440px] animate-pulse"
          aria-hidden="true"
        />

        <article
          v-else-if="slide"
          :key="bannerIndex"
          :aria-live="bannerRunning ? 'off' : 'polite'"
          class="relative rounded-brand overflow-hidden bg-b-mauve border border-b-border grid grid-cols-1 md:grid-cols-[1fr_minmax(0,460px)] md:min-h-[440px] banner-fade"
        >
          <!-- Media LEFT -->
          <div
            class="aspect-[16/9] md:aspect-auto border-b md:border-b-0 md:border-r border-b-border relative overflow-hidden"
          >
            <template v-if="slide.media_url">
              <img
                v-if="slide.media_type === 'image'"
                :src="slide.media_url"
                :srcset="mediaSrcset(slide.media_url)"
                :sizes="BANNER_SIZES"
                fetchpriority="high"
                alt=""
                class="w-full h-full object-cover block absolute inset-0"
                :style="{ objectPosition: slide.media_position || 'center' }"
              />
              <video
                v-else
                :src="slide.media_url"
                :autoplay="!bannerPaused"
                loop
                muted
                playsinline
                class="w-full h-full object-cover block absolute inset-0"
                :style="{ objectPosition: slide.media_position || 'center' }"
              />
            </template>
            <div
              v-else
              class="absolute inset-0 hatch flex items-center justify-center font-mono text-[11px] text-b-muted"
            >
              {{ slide.kind === 'product' ? slide.sku : '' }}
            </div>
          </div>

          <!-- Text RIGHT -->
          <div class="p-5 md:p-8 flex flex-col min-h-[260px] md:min-h-0">
            <p
              class="display text-[30px] leading-[1.1] font-semibold text-b-ink"
              style="text-wrap: balance"
            >
              {{ slide.title }}
            </p>
            <p class="text-[14px] leading-[1.55] text-b-muted mt-3" style="text-wrap: pretty">
              {{ slide.desc }}
            </p>
            <p v-if="slide.facts" class="mt-4 font-mono text-[11px] text-b-ink2">
              {{ slide.facts }}
            </p>
            <div class="mt-auto pt-5">
              <RouterLink
                :to="slide.to"
                class="px-4 py-2.5 rounded-brand bg-b-card text-b-ink text-[13px] font-semibold border border-b-border2 no-underline inline-flex items-center gap-2 hover:bg-b-surface transition-colors"
              >
                {{ slide.cta }}
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <line x1="5" y1="12" x2="19" y2="12" />
                  <polyline points="12 5 19 12 12 19" />
                </svg>
              </RouterLink>
            </div>
          </div>
        </article>

        <!-- Controls -->
        <div
          v-if="bannersReady && bannerSlides.length > 1"
          class="mt-3.5 grid items-center gap-3 grid-cols-[auto_1fr]"
        >
          <div class="flex gap-1">
            <button
              class="w-11 h-11 md:w-7 md:h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
              aria-label="Previous slide"
              @click="bannerPrev"
            >
              <svg
                width="11"
                height="11"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
                class="rotate-180"
                aria-hidden="true"
              >
                <line x1="5" y1="12" x2="19" y2="12" />
                <polyline points="12 5 19 12 12 19" />
              </svg>
            </button>
            <button
              class="w-11 h-11 md:w-7 md:h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
              :aria-label="bannerPaused ? 'Play slides' : 'Pause slides'"
              @click="bannerPaused = !bannerPaused"
            >
              <svg
                width="12"
                height="12"
                viewBox="0 0 24 24"
                fill="currentColor"
                aria-hidden="true"
              >
                <path :d="bannerPaused ? 'M7 4l13 8-13 8z' : 'M6 4h4v16H6zM14 4h4v16h-4z'" />
              </svg>
            </button>
            <button
              class="w-11 h-11 md:w-7 md:h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
              aria-label="Next slide"
              @click="bannerNext"
            >
              <svg
                width="11"
                height="11"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <line x1="5" y1="12" x2="19" y2="12" />
                <polyline points="12 5 19 12 12 19" />
              </svg>
            </button>
          </div>

          <div class="flex gap-1.5 overflow-hidden">
            <button
              v-for="(s, i) in bannerSlides"
              :key="s.id"
              class="flex-1 min-h-11 md:min-h-0 px-1.5 md:px-2.5 py-1.5 text-center md:text-left flex flex-col justify-center gap-0.5 min-w-0 relative border-l-2 transition-colors"
              :class="i === bannerIndex ? 'bg-b-sky' : 'bg-transparent hover:bg-b-card'"
              :style="
                i === bannerIndex
                  ? { borderLeftColor: 'var(--brand-primary)' }
                  : { borderLeftColor: 'var(--b-border)' }
              "
              :aria-current="i === bannerIndex || undefined"
              @click="bannerGo(i)"
            >
              <span
                class="font-mono text-[11px] font-semibold"
                :class="i === bannerIndex ? 'text-b-ink' : 'text-b-muted'"
              >
                {{ String(i + 1).padStart(2, '0')
                }}<span class="max-md:hidden">
                  · {{ s.kind === 'product' ? 'Part' : 'Tutorial' }}</span
                >
              </span>
              <span
                class="max-md:hidden font-sans text-[12px] truncate"
                :class="i === bannerIndex ? 'text-b-ink font-semibold' : 'text-b-ink2 font-medium'"
              >
                {{ s.title }}
              </span>
              <span class="sr-only md:hidden">, go to slide: {{ s.title }}</span>
              <span
                v-if="i === bannerIndex && bannerRunning"
                class="absolute inset-x-0 bottom-0 h-0.5 banner-prog"
                :style="{ background: 'var(--brand-primary)' }"
              />
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- ══ HERO: what TechLearn is, and where to start ═══════════════════════════ -->
    <section class="bg-b-card border-b border-b-border">
      <div
        class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 md:pt-16 pb-12 grid grid-cols-1 items-center gap-10 md:gap-12"
        :class="{ 'min-[1025px]:grid-cols-[1.4fr_380px]': showLibrary }"
      >
        <div>
          <h1
            class="display text-[36px] sm:text-[44px] md:text-[52px] leading-[1.04] font-semibold max-w-[720px] text-b-ink"
            style="text-wrap: balance; letter-spacing: -0.02em"
          >
            Learn electronics, IoT and software by building them.
          </h1>
          <p
            class="text-[16px] leading-[1.55] text-b-muted mt-4 max-w-[560px]"
            style="text-wrap: pretty"
          >
            Interactive tutorials with live data, code to run, and the parts to follow along.
          </p>

          <div class="mt-7 flex items-center gap-3 flex-wrap">
            <RouterLink
              to="/learn"
              class="px-[18px] py-2.5 rounded-brand text-white text-[13.5px] font-semibold no-underline inline-flex items-center gap-2 bg-[var(--brand-primary)] hover:brightness-125 transition-[filter]"
            >
              Browse {{ total > 1 ? `${total} tutorials` : 'tutorials' }}
              <svg
                width="13"
                height="13"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <line x1="5" y1="12" x2="19" y2="12" />
                <polyline points="12 5 19 12 12 19" />
              </svg>
            </RouterLink>
            <RouterLink
              to="/shop"
              class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border no-underline hover:bg-b-surface transition-colors"
            >
              Shop hardware
            </RouterLink>
            <RouterLink
              v-if="canWrite"
              to="/builder/new"
              class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border no-underline inline-flex items-center gap-2 hover:bg-b-surface transition-colors"
            >
              <svg
                width="13"
                height="13"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M12 20h9" />
                <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
              </svg>
              Write a tutorial
            </RouterLink>
          </div>

          <!-- Resume strip: only for someone who has started a tutorial -->
          <RouterLink
            v-if="resume?.slug"
            :to="`/tutorial/${resume.slug}`"
            class="mt-7 px-3.5 py-3 bg-b-surface border border-b-border rounded-brand grid items-center gap-3.5 no-underline text-b-ink hover:border-b-border2 transition-colors"
            style="grid-template-columns: 1fr auto"
          >
            <div class="flex flex-col gap-1.5 min-w-0">
              <span class="text-[13px] text-b-muted">Continue where you left off</span>
              <span class="display text-[14px] font-semibold text-b-ink truncate">{{
                resume.title || resume.slug
              }}</span>
              <div class="grid items-center gap-2" style="grid-template-columns: 1fr auto">
                <div class="h-[3px] bg-b-surface2 rounded-full overflow-hidden">
                  <div
                    class="h-full rounded-full bg-[var(--brand-primary)]"
                    :style="{ width: resume.read_percentage + '%' }"
                  />
                </div>
                <span class="font-mono text-[11px] text-b-muted"
                  >{{ Math.round(resume.read_percentage) }}% read</span
                >
              </div>
            </div>
            <svg
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.5"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <line x1="5" y1="12" x2="19" y2="12" />
              <polyline points="12 5 19 12 12 19" />
            </svg>
          </RouterLink>
        </div>

        <!-- The library in figures, all counted from what is published -->
        <div
          v-if="showLibrary"
          class="border border-b-border rounded-brand bg-b-surface overflow-hidden"
        >
          <p
            class="px-4 py-2.5 bg-b-card border-b border-b-border text-[13px] font-semibold text-b-ink"
          >
            The library
          </p>
          <dl class="grid grid-cols-2 gap-px bg-b-border">
            <div
              v-for="cell in libraryCells"
              :key="cell.label"
              class="bg-b-card px-4 pt-3.5 pb-3 flex flex-col-reverse justify-end"
            >
              <dt class="text-[13px] text-b-ink2 mt-2">{{ cell.label }}</dt>
              <dd class="display text-[26px] font-semibold leading-none text-b-ink tabular-nums">
                {{ cell.value }}
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </section>

    <!-- ══ TUTORIALS COULDN'T BE LOADED ═════════════════════════════════════════ -->
    <section
      v-if="failed"
      role="alert"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-4"
    >
      <h2 class="display text-[28px] font-semibold text-b-ink">The tutorials couldn’t be loaded</h2>
      <p class="text-[14px] text-b-muted mt-2">Check your connection, then try again.</p>
      <button
        class="mt-5 px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border hover:border-b-border2 transition-colors"
        @click="fetchAll"
      >
        Try again
      </button>
    </section>

    <section
      v-if="!loading && !failed && allTutorials.length === 0"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-4"
    >
      <div
        class="bg-b-card border border-b-border rounded-brand px-6 py-10 flex flex-col items-center gap-4 text-center"
      >
        <p class="text-[14px] text-b-muted">
          No tutorials yet. They appear here once they are published.
        </p>
        <RouterLink
          v-if="canWrite"
          to="/builder/new"
          class="px-4 py-2 rounded-brand text-[13px] font-semibold text-white no-underline bg-[var(--brand-primary)]"
        >
          Write a tutorial
        </RouterLink>
      </div>
    </section>

    <!-- ══ JUST PUBLISHED ════════════════════════════════════════════════════════ -->
    <section
      v-if="loading || recentFour.length"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-12 pb-2"
    >
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-5">
        <h2 class="display text-[28px] font-semibold text-b-ink">Just published</h2>
        <RouterLink to="/learn" class="section-link">Browse all tutorials →</RouterLink>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
        <template v-if="loading">
          <div
            v-for="n in 4"
            :key="n"
            class="bg-b-card border border-b-border rounded-brand p-4 space-y-2.5"
          >
            <div class="h-4 bg-b-surface2 rounded animate-pulse w-4/5" />
            <div class="h-3 bg-b-surface2 rounded animate-pulse" />
            <div class="h-3 bg-b-surface2 rounded animate-pulse w-2/3" />
            <div class="h-3 bg-b-surface2 rounded animate-pulse w-1/2 mt-4" />
          </div>
        </template>
        <TutorialCard v-else v-for="t in recentFour" :key="t.id" :tutorial="t" show-date />
      </div>
    </section>

    <!-- ══ SERIES: projects in several parts (PRD SER-4) ═══════════════════════════ -->
    <section
      v-if="seriesCards.length"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-12 pb-2"
      aria-labelledby="home-series-heading"
    >
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-5">
        <h2 id="home-series-heading" class="display text-[28px] font-semibold text-b-ink">
          Build a project, part by part
        </h2>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
        <SeriesCard v-for="s in seriesCards" :key="s.id" :series="s" />
      </div>
    </section>

    <!-- ══ TRACKS: only those with published tutorials ═══════════════════════════ -->
    <section
      v-if="!failed && (loading || liveTracks.length)"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-12 pb-2"
    >
      <h2 class="display text-[28px] font-semibold text-b-ink mb-5">Pick a track</h2>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
        <template v-if="loading">
          <div
            v-for="n in 3"
            :key="n"
            class="bg-b-card border border-b-border rounded-brand p-[18px] h-28 animate-pulse"
          />
        </template>
        <RouterLink
          v-else
          v-for="tr in liveTracks"
          :key="tr.id"
          :to="`/search?track=${tr.slug}`"
          class="group bg-b-card border border-b-border rounded-brand p-[18px] flex flex-col gap-2 no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-[border-color,box-shadow]"
        >
          <div class="flex items-baseline justify-between gap-3">
            <h3
              class="display text-[19px] font-semibold leading-tight text-b-ink group-hover:underline underline-offset-2 decoration-1"
            >
              {{ tr.name }}
            </h3>
            <span class="shrink-0 font-mono text-[11px] text-b-muted">{{
              countLabel(trackCount(tr))
            }}</span>
          </div>
          <p class="text-[13px] text-b-muted leading-relaxed" style="text-wrap: pretty">
            {{ tr.description }}
          </p>
        </RouterLink>
      </div>
    </section>

    <!-- ══ PARTS ═════════════════════════════════════════════════════════════════ -->
    <section v-if="parts.length" class="bg-b-card border-t border-b border-b-border mt-12">
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-10">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-1.5">
          <h2 class="display text-[24px] font-semibold text-b-ink">Parts to build with</h2>
          <RouterLink to="/shop" class="section-link">Open the shop →</RouterLink>
        </div>
        <p class="text-[14px] text-b-muted mb-5 max-w-[620px]" style="text-wrap: pretty">
          Boards, sensors and tools for the projects. The shop is a catalogue for now: you can’t
          order here yet.
        </p>

        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2.5">
          <RouterLink
            v-for="hw in parts"
            :key="hw.sku"
            :to="`/shop?sku=${hw.sku}`"
            class="group bg-b-surface border border-b-border rounded-brand overflow-hidden flex flex-col no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-[border-color,box-shadow]"
          >
            <div class="h-[90px] flex items-center justify-center relative overflow-hidden hatch">
              <img
                v-if="hw.image_ids?.[0]"
                :src="`/media/${hw.image_ids[0]}?variant=thumbnail`"
                alt=""
                class="absolute inset-0 w-full h-full object-cover"
              />
              <span v-else class="font-mono text-[11px] text-b-muted">{{ hw.sku }}</span>
            </div>
            <div class="p-3 flex flex-col gap-1 flex-1">
              <p
                class="display text-[14px] font-semibold text-b-ink leading-snug line-clamp-2 group-hover:underline underline-offset-2 decoration-1"
              >
                {{ hw.name }}
              </p>
              <p class="text-[12px] text-b-muted">{{ categoryLabel(hw.category) }}</p>
              <div
                class="flex items-center justify-between gap-2 mt-auto pt-2 font-mono text-[11px] text-b-muted"
              >
                <span class="text-[12px] font-semibold text-b-ink">${{ hw.price.toFixed(2) }}</span>
                <span>{{ usedIn(hw) ? `in ${countLabel(usedIn(hw))}` : stockLabel(hw) }}</span>
              </div>
            </div>
          </RouterLink>
        </div>
      </div>
    </section>

    <!-- ══ START WITH THE BASICS: the reader's next step ═════════════════════════ -->
    <section v-if="starters.length" class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-12 pb-2">
      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-1.5">
        <h2 class="display text-[28px] font-semibold text-b-ink">Start with the basics</h2>
        <RouterLink to="/learn" class="section-link">Browse all tutorials →</RouterLink>
      </div>
      <p class="text-[14px] text-b-muted mb-5">
        Beginner tutorials from the tracks, free to read without an account.
      </p>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
        <TutorialCard v-for="t in starters" :key="t.id" :tutorial="t" />
      </div>
    </section>

    <!-- ══ WRITE FOR TECHLEARN: one line, for the few who will ═══════════════════ -->
    <section class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-12 pb-14">
      <p class="text-[14px] text-b-muted leading-relaxed max-w-[720px]" style="text-wrap: pretty">
        Built something worth explaining? Tutorials are written in a block builder with a live
        preview, and every one is reviewed before it is published.
        <RouterLink
          :to="canWrite ? '/builder/new' : '/login'"
          class="text-b-ink font-semibold underline underline-offset-2 decoration-1 hover:decoration-2 whitespace-nowrap"
        >
          {{ canWrite ? 'Write a tutorial →' : 'Sign in to write one →' }}
        </RouterLink>
      </p>
    </section>

    <SiteFooter />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import type { Tutorial, Track, ResumeProgress } from '@/types/tutorial'
import SiteNav from '@/components/SiteNav.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import TutorialCard from '@/components/TutorialCard.vue'
import SeriesCard from '@/components/series/SeriesCard.vue'
import type { SeriesCardData } from '@/types/series'
import { useCarousel } from '@/composables/useCarousel'
import { BANNER_SIZES, mediaSrcset } from '@/utils/media'
import { slideButton, slideSku, slideTutorialSlug } from '@/utils/bannerTargets'
import { categoryLabel, type Product } from '@/types/shop'
import { setPageMeta } from '@/utils/pageMeta'

const auth = useAuthStore()
const canWrite = computed(() => ['author', 'editor', 'admin'].includes(auth.role ?? ''))

// As an admin saves it on the Settings page (settings-svc BannerSlide)
interface BannerSlide {
  id: string
  kind: 'tutorial' | 'product'
  eyebrow?: string | null
  tag?: string | null
  title: string
  desc?: string | null
  cta?: string | null
  href?: string | null
  meta?: string | null
  media_url: string | null
  media_type: 'image' | 'video' | null
  media_position?: string | null
}

// As the page shows it: the link, facts and button come from the tutorial or
// part itself, not from what was typed when the slide was made.
interface ShownSlide extends BannerSlide {
  to: string
  facts: string
  cta: string
  sku: string
}

interface PublicStats {
  tutorial_count: number
  active_learners: number
  reading_hours: number
  author_count: number
}

// ── Banner slides, loaded from the API ─────────────────────────────────────────

const bannerSlides = ref<ShownSlide[]>([])
const bannersReady = ref(false)
const slide = computed<ShownSlide | undefined>(() => bannerSlides.value[bannerIndex.value])

const {
  index: bannerIndex,
  paused: bannerPaused,
  running: bannerRunning,
  hold: bannerHold,
  next: bannerNext,
  prev: bannerPrev,
  go: bannerGo,
} = useCarousel(
  computed(() => bannerSlides.value.length),
  6500,
)

// A slide is left out only when what it names is known not to exist: a
// tutorial that isn't published, a part the shop doesn't list. If a check
// can't be made, the slide shows as typed.
async function checkSlide(
  b: BannerSlide,
  shop: Product[] | null,
  published: PublishedPage | null,
): Promise<ShownSlide | null> {
  if (b.kind === 'product') {
    const sku = slideSku(b)
    const part = shop?.find(p => p.sku === sku)
    if (shop && !part) return null
    return {
      ...b,
      sku,
      to: sku ? `/shop?sku=${encodeURIComponent(sku)}` : '/shop',
      facts: part ? [sku, `$${part.price.toFixed(2)}`, stockLabel(part)].join(' · ') : sku,
      cta: slideButton('product', true),
    }
  }
  const slug = slideTutorialSlug(b)
  if (!slug)
    return { ...b, sku: '', to: b.href || '/learn', facts: '', cta: slideButton('tutorial', false) }
  // The published list the page already loads settles most slugs without a
  // request; only a slug past its first page is looked up on its own.
  const listed = published?.data.find(t => t.slug === slug)
  if (!listed && published && published.meta.total <= published.data.length) return null
  try {
    const t = listed ?? (await api.get<Tutorial>(`/tutorials/by-slug/${slug}`)).data
    const facts = [
      t.category,
      t.metadata?.read_time_minutes ? `${t.metadata.read_time_minutes} min` : '',
      t.metadata?.difficulty ?? '',
    ]
    return {
      ...b,
      sku: '',
      to: `/tutorial/${slug}`,
      facts: facts.filter(Boolean).join(' · '),
      cta: slideButton('tutorial', true),
    }
  } catch (e) {
    if ((e as { response?: { status?: number } }).response?.status === 404) return null
    return { ...b, sku: '', to: `/tutorial/${slug}`, facts: '', cta: slideButton('tutorial', true) }
  }
}

// ── API state ──────────────────────────────────────────────────────────────────

const allTutorials = ref<Tutorial[]>([])
const tracks = ref<Track[]>([])
const stats = ref<PublicStats | null>(null)
const resume = ref<ResumeProgress | null>(null)
const loading = ref(true)
const failed = ref(false)
const products = ref<Product[]>([])
const total = ref(0)

// ── Tracks ─────────────────────────────────────────────────────────────────────

// Counted by tutorial-svc, which links tutorials to their track by ID
function trackCount(tr: Track): number {
  return tr.tutorial_count ?? 0
}

// An empty track would lead to "No results", so only tracks with tutorials show
const liveTracks = computed(() => tracks.value.filter(tr => trackCount(tr) > 0))

function countLabel(n: number): string {
  return n === 1 ? '1 tutorial' : `${n} tutorials`
}

// ── Tutorials ──────────────────────────────────────────────────────────────────

const newestFirst = computed<Tutorial[]>(() =>
  [...allTutorials.value].sort((a, b) =>
    (b.published_at ?? b.created_at ?? '').localeCompare(a.published_at ?? a.created_at ?? ''),
  ),
)

const recentFour = computed(() => newestFirst.value.slice(0, 4))

const DIFFICULTY_RANK: Record<string, number> = { beginner: 0, intermediate: 1, advanced: 2 }

// The easiest tutorial from each track, in the tracks' order, leaving out the
// ones just shown. Only tutorials marked beginner count as "the basics".
const starters = computed<Tutorial[]>(() => {
  const shown = new Set(recentFour.value.map(t => t.id))
  const picks: Tutorial[] = []
  for (const tr of liveTracks.value) {
    const easiest = allTutorials.value
      .filter(
        t =>
          !shown.has(t.id) &&
          (t.category || '').toLowerCase() === tr.name.toLowerCase() &&
          t.metadata?.difficulty === 'beginner',
      )
      .sort(
        (a, b) =>
          (DIFFICULTY_RANK[a.metadata?.difficulty ?? ''] ?? 9) -
            (DIFFICULTY_RANK[b.metadata?.difficulty ?? ''] ?? 9) ||
          (a.metadata?.read_time_minutes ?? 99) - (b.metadata?.read_time_minutes ?? 99),
      )[0]
    if (easiest) picks.push(easiest)
    if (picks.length === 4) break
  }
  // Fewer tracks than four: the next beginner tutorials, shortest first
  const taken = new Set([...shown, ...picks.map(t => t.id)])
  const more = allTutorials.value
    .filter(t => !taken.has(t.id) && t.metadata?.difficulty === 'beginner')
    .sort((a, b) => (a.metadata?.read_time_minutes ?? 99) - (b.metadata?.read_time_minutes ?? 99))
  return [...picks, ...more].slice(0, 4)
})

// ── The library panel ──────────────────────────────────────────────────────────

const showLibrary = computed(
  () => !failed.value && (loading.value || allTutorials.value.length > 0),
)

const libraryCells = computed(() => {
  const n = (v: number | null | undefined) =>
    loading.value || v == null ? '—' : v.toLocaleString('en-GB')
  const beginner = allTutorials.value.filter(t => t.metadata?.difficulty === 'beginner').length
  return [
    { label: 'tutorials, free to read', value: n(total.value || null) },
    {
      label: liveTracks.value.length === 1 ? 'track' : 'tracks',
      value: n(loading.value ? null : liveTracks.value.length),
    },
    { label: 'for beginners', value: n(loading.value ? null : beginner) },
    {
      label: stats.value?.author_count === 1 ? 'author' : 'authors',
      value: n(stats.value?.author_count),
    },
  ]
})

// ── Parts ──────────────────────────────────────────────────────────────────────

const publishedSlugs = computed(() => new Set(allTutorials.value.map(t => t.slug)))

// How many published tutorials list this part. A part names a tutorial by its
// slug or its path; one that isn't published doesn't count.
function usedIn(p: Product): number {
  return (p.tutorial_paths ?? []).filter(path =>
    publishedSlugs.value.has(path.split('/').filter(Boolean).pop() ?? ''),
  ).length
}

// One available part from each category, up to four: those used in the most
// published tutorials first, then in the shop's own order.
const parts = computed<Product[]>(() => {
  const ranked = products.value
    .filter(p => p.stock !== 'backorder')
    .map((p, i) => ({ p, i, n: usedIn(p) }))
    .sort((a, b) => b.n - a.n || a.i - b.i)
  const byCategory = new Map<string, Product>()
  for (const { p } of ranked) if (!byCategory.has(p.category)) byCategory.set(p.category, p)
  return [...byCategory.values()].slice(0, 4)
})

function stockLabel(p: Product): string {
  return { in_stock: 'in stock', low: 'low stock', backorder: 'backorder' }[p.stock] ?? ''
}

// ── Data fetch ─────────────────────────────────────────────────────────────────

async function fetchAll() {
  // A retry (after a failure) asks again; the first call uses the shared request
  if (publishedTried) publishedRequest = requestPublished()
  publishedTried = true
  loading.value = true
  failed.value = false
  try {
    // allSettled: one failed call (tracks, stats) must not blank the
    // tutorial list (TAD RISK-1). Only a missing list is reported.
    const [tutRes, tracksRes, statsRes] = await Promise.allSettled([
      publishedRequest,
      api.get<Track[]>('/tracks'),
      api.get<PublicStats>('/tutorials/public/stats'),
    ])
    if (tutRes.status === 'fulfilled') {
      allTutorials.value = tutRes.value.data.data
      total.value = tutRes.value.data.meta.total
    } else {
      failed.value = true
    }
    if (tracksRes.status === 'fulfilled') tracks.value = tracksRes.value.data
    if (statsRes.status === 'fulfilled') stats.value = statsRes.value.data
  } catch {
    failed.value = true // unexpected response shape
  } finally {
    loading.value = false
  }
}

async function fetchResume() {
  if (!auth.isAuthenticated) return
  try {
    const res = await api.get<ResumeProgress | null>('/progress/resume')
    resume.value = res.data ?? null
  } catch {
    resume.value = null
  }
}

async function fetchBanners() {
  try {
    const [res, shop, published] = await Promise.all([
      api.get<BannerSlide[]>('/settings/banners'),
      shopRequest,
      publishedRequest.then(
        r => r.data,
        () => null,
      ),
    ])
    const shown = await Promise.all(res.data.map(b => checkSlide(b, shop, published)))
    bannerSlides.value = shown.filter((b): b is ShownSlide => b !== null)
  } catch {
    // no banners: the section is hidden
  } finally {
    bannersReady.value = true
  }
}

// One available part from each category, up to four, those used in tutorials first
// The shop's list, read once for the parts and the product slides; null if it
// couldn't be read (the parts section then stays hidden).
// The published tutorials, asked for once: the lists and the banner check share them
type PublishedPage = { data: Tutorial[]; meta: { total: number } }
const requestPublished = () =>
  api.get<PublishedPage>('/tutorials/published', { params: { page: 1, per_page: 100 } })
let publishedRequest = requestPublished()
let publishedTried = false

const shopRequest: Promise<Product[] | null> = api
  .get<{ items: Product[] }>('/shop/products', { params: { page: 1, page_size: 100 } })
  .then(res => res.data.items)
  .catch(() => null)

// Published series, newest first; the section stays hidden without any
const seriesCards = ref<SeriesCardData[]>([])
async function fetchSeries() {
  try {
    const res = await api.get<{ data: SeriesCardData[] }>('/series/published', {
      params: { page: 1, per_page: 4 },
    })
    seriesCards.value = res.data.data
  } catch {
    /* the section stays hidden */
  }
}

async function fetchParts() {
  products.value = (await shopRequest) ?? []
}

onMounted(async () => {
  setPageMeta()
  await Promise.all([fetchAll(), fetchResume(), fetchBanners(), fetchParts(), fetchSeries()])
})
</script>

<style scoped>
.banner-fade {
  animation: bf 0.45s ease both;
}
.banner-prog {
  animation: bp 6.5s linear forwards;
  width: 0;
}
@keyframes bf {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
@keyframes bp {
  from {
    width: 0;
  }
  to {
    width: 100%;
  }
}

.section-link {
  padding: 4px 0;
  font-size: 13px;
  font-weight: 500;
  color: var(--b-ink-2);
  text-decoration: underline;
  text-underline-offset: 3px;
  text-decoration-thickness: 1px;
  text-decoration-color: var(--b-border-2);
  white-space: nowrap;
  transition: text-decoration-color 0.15s;
}
.section-link:hover {
  color: var(--b-ink);
  text-decoration-color: currentColor;
}

/* A part without a photo: the fine diagonal hatch of a technical drawing */
.hatch {
  background: repeating-linear-gradient(
    45deg,
    var(--b-surface-2) 0 10px,
    var(--b-surface) 10px 20px
  );
}

.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.45;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .animate-pulse,
  .banner-fade {
    animation: none;
  }
}
</style>
