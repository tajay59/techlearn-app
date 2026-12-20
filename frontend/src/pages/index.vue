<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">

    <!-- ══ TOP NAV ══════════════════════════════════════════════════════════════ -->
    <SiteNav />

    <!-- ══ BANNER ═══════════════════════════════════════════════════════════════ -->
    <section class="border-b border-b-border bg-b-card" @mouseenter="bannerPaused = true" @mouseleave="bannerPaused = false">
      <div class="max-w-content mx-auto px-7 pt-5 pb-5">

        <div class="flex items-center gap-3 mb-3.5">
          <span class="kicker"> <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" /> FEATURED · advertisements </span>
          <span class="flex-1 h-px bg-b-border" />
          <span class="font-mono text-[10.5px] text-b-muted tracking-wider">
            {{ String(bannerIndex + 1).padStart(2, '0') }} / {{ String(bannerSlides.length).padStart(2, '0') }} · auto 6.5s
          </span>
        </div>

        <article :key="bannerIndex" class="relative rounded-brand overflow-hidden bg-b-mauve border border-b-border grid min-h-[440px] banner-fade" style="grid-template-columns: 1fr minmax(0, 460px);" >
          <!-- Media LEFT -->
          <div class="border-r border-b-border relative overflow-hidden">
            <template v-if="bannerSlides[bannerIndex]?.media_url">
              <img
                v-if="bannerSlides[bannerIndex].media_type === 'image'"
                :src="bannerSlides[bannerIndex].media_url!"
                alt="" class="w-full h-full object-cover block absolute inset-0"
              />
              <video
                v-else
                :src="bannerSlides[bannerIndex].media_url!"
                autoplay loop muted playsinline
                class="w-full h-full object-cover block absolute inset-0"
              />
              <div v-if="bannerSlides[bannerIndex].media_type === 'video'"
                   class="absolute top-2.5 left-2.5 px-1.5 py-0.5 rounded-sm bg-black/55 backdrop-blur text-white font-mono text-[9.5px] tracking-wider font-semibold">
                ▶ VIDEO · LOOP · MUTED
              </div>
            </template>
            <template v-else>
              <div class="absolute inset-0 flex flex-col items-center justify-center gap-2.5 font-mono text-[11px] uppercase tracking-wider text-b-muted"
                   style="background: repeating-linear-gradient(135deg,#e9ecf0 0 14px,rgba(80,90,110,.08) 14px 16px);">
                <div class="text-[28px] leading-none opacity-40">⊕</div>
                <div class="text-center text-b-muted">{{ bannerSlides[bannerIndex]?.tag }}</div>
              </div>
            </template>
          </div>

          <!-- Text RIGHT -->
          <div class="px-8 py-8 flex flex-col">
            <span class="kicker">
              <span class="inline-block w-[5px] h-[5px] rounded-full"
                    :style="{ background: bannerSlides[bannerIndex]?.accentDot }" />
              {{ bannerSlides[bannerIndex]?.eyebrow }}
            </span>
            <h2 class="display text-[30px] leading-[1.1] font-semibold mt-3 text-b-ink">
              {{ bannerSlides[bannerIndex]?.title }}
            </h2>
            <p class="text-[14px] leading-[1.55] text-b-muted mt-3">
              {{ bannerSlides[bannerIndex]?.desc }}
            </p>
            <div class="mt-4 flex items-center gap-2.5 flex-wrap">
              <span class="font-mono text-[11px] text-b-muted px-2 py-1 rounded bg-b-card border border-b-border">
                {{ bannerSlides[bannerIndex]?.kind === 'tutorial'
                    ? '/learn/' + bannerSlides[bannerIndex]?.tag
                    : 'SKU · ' + bannerSlides[bannerIndex]?.tag }}
              </span>
              <span class="font-mono text-[11px] text-b-muted">{{ bannerSlides[bannerIndex]?.meta }}</span>
            </div>
            <div class="mt-auto pt-5">
              <RouterLink :to="bannerSlides[bannerIndex]?.href ?? '/'"
                class="px-4 py-2.5 rounded-brand text-white text-[13px] font-semibold no-underline inline-flex items-center gap-2"
                :style="{ background: 'var(--brand-primary)' }">
                {{ bannerSlides[bannerIndex]?.cta }}
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
              </RouterLink>
            </div>
          </div>
        </article>

        <!-- Controls -->
        <div class="mt-3.5 grid items-center gap-3" style="grid-template-columns: auto 1fr auto;">
          <div class="flex gap-1">
            <button class="w-7 h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
                    aria-label="Previous slide" @click="bannerPrev">
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" class="rotate-180"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </button>
            <button class="w-7 h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
                    aria-label="Next slide" @click="bannerNext">
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </button>
          </div>

          <div class="flex gap-1.5 overflow-hidden">
            <button
              v-for="(s, i) in bannerSlides" :key="s.id"
              class="flex-1 px-2.5 py-1.5 text-left flex flex-col gap-0.5 min-w-0 relative border-l-2 transition-colors"
              :class="i === bannerIndex ? 'bg-b-sky' : 'bg-transparent hover:bg-b-surface'"
              :style="i === bannerIndex ? { borderLeftColor: 'var(--brand-primary)' } : { borderLeftColor: 'var(--b-border)' }"
              :aria-label="`Go to slide ${i + 1}`"
              @click="bannerGo(i)"
            >
              <span class="font-mono text-[9px] tracking-wider font-semibold"
                    :class="i === bannerIndex ? '' : 'text-b-faint'"
                    :style="i === bannerIndex ? { color: 'var(--brand-primary)' } : {}">
                {{ String(i + 1).padStart(2, '0') }} · {{ s.kind.toUpperCase() }}
              </span>
              <span class="font-sans text-[11px] truncate"
                    :class="i === bannerIndex ? 'text-b-ink font-semibold' : 'text-b-ink2 font-medium'">
                {{ s.tag }}
              </span>
              <span v-if="i === bannerIndex" class="absolute inset-x-0 bottom-0 h-0.5 banner-prog"
                    :style="{ background: 'var(--brand-primary)' }" />
            </button>
          </div>

          <span class="font-mono text-[10.5px] text-b-muted tracking-wider">
            {{ bannerSlides[bannerIndex]?.kind === 'tutorial' ? 'TUTORIAL' : 'PRODUCT' }}
          </span>
        </div>
      </div>
    </section>

    <!-- ══ HERO ══════════════════════════════════════════════════════════════════ -->
    <section class="bg-b-card border-b border-b-border">
      <div class="max-w-content mx-auto px-7 pt-16 pb-12 grid items-center gap-12"
           style="grid-template-columns: 1.4fr 380px;">

        <div>
          <span class="kicker">
            <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" />
            internal · engineering library · since 2023
          </span>
          <h1 class="display text-[52px] leading-[1.04] font-semibold mt-3.5 max-w-[720px] text-b-ink"
              style="text-wrap: balance; letter-spacing: -0.02em;">
            The systems we run, taught by the engineers who maintain them.
          </h1>
          <p class="text-[16px] leading-[1.55] text-b-muted mt-4 max-w-[560px]">
            Interactive tutorials for Vue, IoT and platform engineering, with live broker data,
            runnable code, and the hardware to follow along — at internal cost.
          </p>

          <div class="mt-7 flex items-center gap-3 flex-wrap">
            <RouterLink to="/search"
              class="px-[18px] py-2.5 rounded-brand text-white text-[13.5px] font-semibold no-underline inline-flex items-center gap-2"
              :style="{ background: 'var(--brand-primary)' }">
              Browse {{ total || allTutorials.length }} tutorials
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </RouterLink>
            <RouterLink v-if="auth.role && ['author','editor','admin'].includes(auth.role ?? '')"
              to="/builder/new"
              class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border no-underline inline-flex items-center gap-2 hover:bg-b-surface transition-colors">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
              Author
            </RouterLink>
            <RouterLink to="/shop"
              class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border no-underline hover:bg-b-surface transition-colors">
              Shop hardware
            </RouterLink>
          </div>

          <!-- Resume strip — live if authenticated, static demo otherwise -->
          <div class="mt-7 px-3.5 py-3 bg-b-surface border border-b-border rounded-brand grid items-center gap-3.5"
               style="grid-template-columns: auto 1fr auto;">
            <span class="kicker" :style="{ color: 'var(--brand-primary)' }">
              <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" />
              resume
            </span>
            <div class="flex flex-col gap-1 min-w-0">
              <span class="display text-[13px] font-medium text-b-ink truncate">
                <template v-if="resume">
                  {{ resume.slug }} · {{ Math.round(resume.read_percentage) }}% complete
                </template>
                <template v-else>
                  realtime-mqtt-vue3 · §02 setting up the broker connection
                </template>
              </span>
              <div class="grid items-center gap-2" style="grid-template-columns: 1fr auto;">
                <div class="h-[3px] bg-b-surface2 rounded-full overflow-hidden">
                  <div class="h-full rounded-full transition-all"
                       :style="{ width: (resume ? resume.read_percentage : 32) + '%', background: 'var(--brand-primary)' }" />
                </div>
                <span class="font-mono text-[10.5px] text-b-muted">{{ resume ? Math.round(resume.read_percentage) : 32 }}%</span>
              </div>
            </div>
            <RouterLink
              :to="resume?.slug ? `/tutorial/${resume.slug}` : '/search'"
              class="inline-flex items-center gap-1.5 text-[12px] font-semibold no-underline"
              :style="{ color: 'var(--brand-primary)' }">
              continue
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </RouterLink>
          </div>
        </div>

        <!-- Instrument cluster — static demo widget -->
        <div class="border border-b-border rounded-brand bg-b-surface overflow-hidden">
          <div class="px-3.5 py-2.5 bg-b-card border-b border-b-border flex items-center justify-between">
            <span class="kicker">
              <span class="inline-block w-[5px] h-[5px] rounded-full bg-emerald-500" />
              LIVE · plant/b1/+
            </span>
            <span class="font-mono text-[10.5px] text-b-muted">1.2 Hz</span>
          </div>
          <div class="grid grid-cols-2 gap-px bg-b-border">
            <div v-for="g in CLUSTER" :key="g.l" class="bg-b-card px-4 pt-3.5 pb-3">
              <span class="kicker" :style="{ color: 'var(--b-faint)' }">{{ g.l }}</span>
              <div class="flex items-baseline gap-1 mt-1.5">
                <span class="display text-[26px] font-semibold leading-none text-b-ink">{{ g.v }}</span>
                <span class="font-mono text-[11px] text-b-muted">{{ g.u }}</span>
              </div>
            </div>
          </div>
          <div class="px-3.5 py-2.5 border-t border-b-border grid grid-cols-2 gap-2.5 font-mono text-[10.5px] text-b-muted">
            <span>topic plant/b1/+</span>
            <span class="text-right">qos 1 · retained 4</span>
          </div>
        </div>
      </div>
    </section>

    <!-- ══ STATS BAR ═════════════════════════════════════════════════════════════ -->
    <div class="bg-b-card border-b border-b-border">
      <div class="max-w-content mx-auto grid grid-cols-5">
        <div
          v-for="(cell, i) in statsCells" :key="cell.eye"
          class="py-[18px] px-5"
          :class="i < 4 ? 'border-r border-b-border' : ''"
        >
          <p class="kicker mb-1.5">{{ cell.eye }}</p>
          <p class="display text-[26px] font-semibold leading-none text-b-ink">{{ cell.val }}</p>
          <p class="font-mono text-[10.5px] mt-1" :style="{ color: 'var(--brand-primary)' }">{{ cell.sub }}</p>
        </div>
      </div>
    </div>

    <!-- ══ FRESH FROM THE TEAM ═══════════════════════════════════════════════════ -->
    <section class="max-w-content mx-auto px-7 pt-10 pb-4">
      <div class="flex items-baseline justify-between mb-5">
        <div class="flex items-baseline gap-4">
          <span class="kicker">just published</span>
          <h2 class="display text-[28px] font-semibold text-b-ink">Fresh from the team</h2>
        </div>
        <RouterLink to="/search" class="font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">
          all {{ total || allTutorials.length }} →
        </RouterLink>
      </div>

      <div v-if="loading" class="grid grid-cols-4 gap-3">
        <div v-for="n in 4" :key="n" class="bg-b-card border border-b-border rounded-brand overflow-hidden">
          <div class="h-[140px] bg-b-surface2 animate-pulse" />
          <div class="p-3 space-y-2">
            <div class="h-3 bg-b-surface2 rounded animate-pulse w-2/3" />
            <div class="h-4 bg-b-surface2 rounded animate-pulse" />
            <div class="h-3 bg-b-surface2 rounded animate-pulse w-1/2" />
          </div>
        </div>
      </div>

      <div v-else-if="recentFour.length > 0" class="grid grid-cols-4 gap-3">
        <RouterLink
          v-for="(t, i) in recentFour" :key="t.id"
          :to="`/tutorial/${t.slug}`"
          class="bg-b-card border border-b-border rounded-brand overflow-hidden flex flex-col text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-all"
        >
          <div class="relative h-[140px] overflow-hidden flex items-center justify-center"
               :style="{ background: `linear-gradient(135deg, ${trackColor(t.category)}cc, ${trackColor(t.category)})` }">
            <span class="absolute top-3 left-3 font-mono text-[10px] font-semibold text-white/80 tracking-wider">TUT-{{ trackNum(i) }}</span>
            <span class="display text-[36px] font-extrabold text-white/90 leading-none uppercase">{{ (t.category || 'TL').slice(0, 4) }}</span>
          </div>
          <div class="p-3 flex flex-col flex-1">
            <span class="kicker mb-1">{{ t.category || 'Tutorial' }}<span v-if="fmtMins(t)"> · {{ fmtMins(t) }}</span></span>
            <h3 class="display text-[14.5px] font-semibold leading-snug text-b-ink line-clamp-2 mb-2">{{ t.title }}</h3>
            <p class="text-[12px] text-b-muted leading-relaxed line-clamp-2 flex-1">{{ t.description }}</p>
            <div class="mt-2 pt-2 border-t border-b-border flex items-center justify-between font-mono text-[10.5px] text-b-faint">
              <span>{{ t.author_name ?? 'author' }}</span>
              <span v-if="t.published_at">{{ fmtDate(t.published_at) }}</span>
            </div>
          </div>
        </RouterLink>
      </div>
    </section>

    <!-- ══ TRACKS GRID ═══════════════════════════════════════════════════════════ -->
    <section class="max-w-content mx-auto px-7 pt-10 pb-4">
      <div class="flex items-baseline gap-4 mb-5">
        <span class="kicker">tracks · {{ tracks.length }}</span>
        <h2 class="display text-[28px] font-semibold text-b-ink">Pick a path</h2>
      </div>

      <!-- Loading -->
      <div v-if="loading && tracks.length === 0" class="grid grid-cols-3 gap-3">
        <div v-for="n in 6" :key="n" class="bg-b-card border border-b-border rounded-brand p-[18px] h-28 animate-pulse" />
      </div>

      <div v-else class="grid grid-cols-3 gap-3">
        <RouterLink
          v-for="tr in tracks" :key="tr.id"
          :to="`/search?track=${tr.slug}`"
          class="bg-b-card border border-b-border rounded-brand p-[18px] flex flex-col gap-2 no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-all"
        >
          <div class="flex items-center justify-between">
            <span class="font-mono text-[10px] font-semibold tracking-widest" :style="{ color: tr.color || 'var(--brand-primary)' }">
              TRACK · {{ String(tr.order).padStart(2, '0') }}
            </span>
            <span class="font-mono text-[10px] px-1.5 py-px rounded-sm bg-b-surface2 text-b-muted">
              {{ trackCounts[tr.name.toLowerCase()] ?? 0 }}
            </span>
          </div>
          <h3 class="display text-[19px] font-semibold leading-tight text-b-ink">{{ tr.name }}</h3>
          <p class="text-[12.5px] text-b-muted leading-relaxed">{{ tr.description }}</p>
        </RouterLink>
      </div>
    </section>

    <!-- ══ HARDWARE STRIP ════════════════════════════════════════════════════════ -->
    <section class="bg-b-card border-t border-b border-b-border mt-8">
      <div class="max-w-content mx-auto px-7 py-8">
        <div class="flex items-baseline justify-between mb-5">
          <div class="flex items-baseline gap-4">
            <span class="kicker">
              <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" />
              shop · pairs with tutorials
            </span>
            <h2 class="display text-[24px] font-semibold text-b-ink">Hardware on the shelf, at cost.</h2>
          </div>
          <RouterLink to="/shop" class="font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">open shop →</RouterLink>
        </div>

        <div class="grid grid-cols-4 gap-2.5">
          <RouterLink
            v-for="hw in HARDWARE" :key="hw.sku"
            :to="`/shop?sku=${hw.sku}`"
            class="bg-b-surface border border-b-border rounded-brand overflow-hidden flex flex-col no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-all"
          >
            <div class="h-[90px] flex items-center justify-center relative overflow-hidden"
                 style="background: repeating-linear-gradient(45deg,#e4e7ed 0 10px,#eef0f4 10px 20px);">
              <span class="font-mono text-[10px] font-semibold text-b-faint tracking-wider">{{ hw.sku }}</span>
            </div>
            <div class="p-3 flex flex-col gap-1.5 flex-1">
              <span class="kicker">{{ hw.category }}</span>
              <p class="display text-[13.5px] font-semibold text-b-ink truncate">{{ hw.name }}</p>
              <div class="flex items-center justify-between mt-auto pt-2">
                <span class="font-mono text-[12px] font-semibold text-b-ink">{{ hw.price }}</span>
                <span class="font-mono text-[10px] flex items-center gap-1" :class="hw.stock ? 'text-emerald-600' : 'text-b-faint'">
                  <span class="inline-block w-[5px] h-[5px] rounded-full" :class="hw.stock ? 'bg-emerald-500' : 'bg-b-faint'" />
                  {{ hw.stock ? 'in stock' : 'out of stock' }}
                </span>
              </div>
            </div>
          </RouterLink>
        </div>
      </div>
    </section>

    <!-- ══ STAFF PICKS ═══════════════════════════════════════════════════════════ -->
    <section v-if="staffPicks.length > 0" class="max-w-content mx-auto px-7 pt-10 pb-4">
      <div class="flex items-baseline justify-between mb-5">
        <div class="flex items-baseline gap-4">
          <span class="kicker">staff picks</span>
          <h2 class="display text-[28px] font-semibold text-b-ink">Editor favourites</h2>
        </div>
        <RouterLink to="/learn" class="font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">view all →</RouterLink>
      </div>
      <div class="grid grid-cols-4 gap-3">
        <RouterLink
          v-for="(t, i) in staffPicks" :key="t.id"
          :to="`/tutorial/${t.slug}`"
          class="bg-b-card border border-b-border rounded-brand overflow-hidden flex flex-col text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-all"
        >
          <div class="relative h-[140px] overflow-hidden flex items-center justify-center"
               :style="{ background: `linear-gradient(135deg, ${trackColor(t.category)}cc, ${trackColor(t.category)})` }">
            <span class="absolute top-3 left-3 font-mono text-[10px] font-semibold text-white/80 tracking-wider">TUT-{{ trackNum(i + 100) }}</span>
            <span class="display text-[36px] font-extrabold text-white/90 leading-none uppercase">{{ (t.category || 'TL').slice(0, 4) }}</span>
          </div>
          <div class="p-3 flex flex-col flex-1">
            <span class="kicker mb-1">{{ t.category || 'Tutorial' }}<span v-if="fmtMins(t)"> · {{ fmtMins(t) }}</span></span>
            <h3 class="display text-[14.5px] font-semibold leading-snug text-b-ink line-clamp-2 mb-2">{{ t.title }}</h3>
            <p class="text-[12px] text-b-muted leading-relaxed line-clamp-2 flex-1">{{ t.description }}</p>
            <div class="mt-2 pt-2 border-t border-b-border flex items-center justify-between font-mono text-[10.5px] text-b-faint">
              <span>{{ t.author_name ?? 'author' }}</span>
              <span v-if="difficultyLabel(t)" class="text-[10px] font-semibold" :style="{ color: difficultyColor(t) }">{{ difficultyLabel(t) }}</span>
            </div>
          </div>
        </RouterLink>
      </div>
    </section>

    <!-- ══ CONTRIBUTE ════════════════════════════════════════════════════════════ -->
    <section class="max-w-content mx-auto px-7 py-12 grid items-center gap-10" style="grid-template-columns: 1fr 320px;">
      <div>
        <span class="kicker mb-2 block">contribute</span>
        <h2 class="display text-[28px] font-semibold leading-snug text-b-ink max-w-[540px]">
          The best tutorial on our stack is the one you haven't written yet.
        </h2>
        <p class="text-[14px] text-b-muted leading-relaxed mt-3 max-w-[480px]">
          If you maintain a service, built a tool, or solved a hard problem on our stack, share it. The builder makes it fast — structured blocks, live preview, one-click submit.
        </p>
      </div>
      <div class="flex flex-col gap-3">
        <RouterLink
          :to="auth.role && ['author','editor','admin'].includes(auth.role ?? '') ? '/builder/new' : '/login'"
          class="inline-flex items-center gap-2 px-4 py-2.5 rounded-brand text-white text-[13px] font-semibold no-underline self-start"
          :style="{ background: 'var(--brand-primary)' }">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          {{ auth.role && ['author','editor','admin'].includes(auth.role ?? '') ? 'Start a tutorial' : 'Sign in to contribute' }}
        </RouterLink>
        <a href="#" class="font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">authoring guide →</a>
      </div>
    </section>

    <!-- ══ BROWSE THE LIBRARY ════════════════════════════════════════════════════ -->
    <section class="border-t border-b-border bg-b-surface py-9">
      <div class="max-w-content mx-auto px-7">

        <div class="flex items-baseline justify-between mb-5">
          <h2 class="display text-[28px] font-semibold text-b-ink">Browse the library</h2>
          <span class="font-mono text-[11px] text-b-faint">
            {{ allTutorials.length }} tutorial{{ allTutorials.length === 1 ? '' : 's' }}
            across {{ tracks.length }} track{{ tracks.length === 1 ? '' : 's' }}
          </span>
        </div>

        <div class="flex items-center justify-between mb-4">
          <div class="flex items-center gap-1.5 flex-wrap">
            <button
              class="flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-[12px] font-medium transition-colors"
              :class="trackFilter === null ? 'bg-[var(--brand-primary)] text-white border-[var(--brand-primary)]' : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink'"
              @click="setTrack(null)">
              All
              <span class="text-[10px] font-semibold px-1.5 py-px rounded-full"
                    :class="trackFilter === null ? 'bg-white/20 text-white' : 'bg-b-surface2 text-b-muted'">
                {{ allTutorials.length }}
              </span>
            </button>
            <button
              v-for="tr in tracks" :key="tr.id"
              class="flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-[12px] font-medium transition-colors"
              :class="trackFilter?.toLowerCase() === tr.name.toLowerCase() ? 'bg-[var(--brand-primary)] text-white border-[var(--brand-primary)]' : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink'"
              @click="setTrack(tr.name)">
              {{ tr.name }}
              <span class="text-[10px] font-semibold px-1.5 py-px rounded-full"
                    :class="trackFilter?.toLowerCase() === tr.name.toLowerCase() ? 'bg-white/20 text-white' : 'bg-b-surface2 text-b-muted'">
                {{ trackCounts[tr.name.toLowerCase()] ?? 0 }}
              </span>
            </button>
          </div>
          <RouterLink to="/learn"
            class="flex items-center gap-1.5 text-[12px] text-b-muted border border-b-border rounded-lg px-3 py-1.5 bg-b-card hover:border-b-border2 hover:text-b-ink transition-colors no-underline">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            Browse all
          </RouterLink>
        </div>

        <p class="font-mono text-[11px] text-b-faint mb-4">
          {{ trackFilter ? trackFilter.toLowerCase() : 'all tracks' }} ·
          showing {{ Math.min((page - 1) * perPage + 1, filtered.length) }}–{{ Math.min(page * perPage, filtered.length) }}
          of {{ filtered.length }} ·
          page {{ String(page).padStart(2,'0') }} / {{ String(Math.max(totalPages, 1)).padStart(2,'0') }}
        </p>

        <div v-if="loading" class="grid grid-cols-4 gap-4 mb-7">
          <div v-for="n in 4" :key="n" class="bg-b-card border border-b-border rounded-brand p-5 flex flex-col gap-3">
            <div class="h-3 bg-b-surface2 rounded animate-pulse w-2/5" />
            <div class="h-5 bg-b-surface2 rounded animate-pulse w-4/5" />
            <div class="h-3 bg-b-surface2 rounded animate-pulse" />
            <div class="h-3 bg-b-surface2 rounded animate-pulse w-3/4" />
          </div>
        </div>

        <div v-else-if="filtered.length === 0" class="flex flex-col items-center justify-center py-16 gap-4 text-b-faint">
          <p class="text-[13px]">No tutorials in this track yet.</p>
          <RouterLink v-if="auth.role && ['author','editor','admin'].includes(auth.role ?? '')"
            to="/builder/new"
            class="px-4 py-2 rounded-brand text-[12px] font-semibold text-white no-underline"
            :style="{ background: 'var(--brand-primary)' }">
            Create one
          </RouterLink>
        </div>

        <div v-else class="grid grid-cols-4 gap-4 mb-7">
          <RouterLink
            v-for="(t, i) in pageItems" :key="t.id"
            :to="`/tutorial/${t.slug}`"
            class="bg-b-card border border-b-border rounded-brand p-5 flex flex-col no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-all"
          >
            <div class="flex items-center justify-between mb-3">
              <span v-if="t.category" class="text-[10.5px] font-bold px-2 py-0.5 rounded"
                    :style="{ color: trackColor(t.category), background: trackColor(t.category) + '18' }">
                {{ t.category }}
              </span>
              <code class="font-mono text-[9.5px] text-b-faint tracking-wider">
                TUT-{{ String((page - 1) * perPage + i + 1).padStart(3, '0') }}
              </code>
            </div>
            <h3 class="text-[13px] font-semibold leading-snug text-b-ink mb-2">{{ t.title }}</h3>
            <p class="text-[12px] text-b-muted leading-relaxed flex-1 line-clamp-3 mb-4">{{ t.description }}</p>
            <div class="flex items-center gap-2 pt-3 border-t border-b-surface2 mt-auto">
              <span v-if="difficultyLabel(t)" class="text-[10px] font-semibold px-1.5 py-0.5 rounded border"
                    :style="{ color: difficultyColor(t), borderColor: difficultyColor(t) + '40' }">
                {{ difficultyLabel(t) }}
              </span>
              <span v-if="fmtMins(t)" class="font-mono text-[11px] text-b-faint ml-auto">{{ fmtMins(t) }}</span>
              <span class="font-mono text-[11px] font-semibold" :style="{ color: 'var(--brand-primary)' }">Open →</span>
            </div>
          </RouterLink>
        </div>

        <div v-if="totalPages > 1" class="flex items-center justify-center gap-1">
          <button class="px-3 py-1.5 rounded-lg border border-b-border bg-b-card text-[12px] font-medium text-b-muted hover:border-b-border2 hover:text-b-ink transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
                  :disabled="page === 1" @click="page--">prev</button>
          <button v-for="p in totalPages" :key="p"
                  class="w-8 py-1.5 rounded-lg border text-[12px] font-medium transition-colors"
                  :class="p === page ? 'bg-[var(--brand-primary)] text-white border-[var(--brand-primary)]' : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink'"
                  @click="page = p">{{ String(p).padStart(2,'0') }}</button>
          <button class="px-3 py-1.5 rounded-lg border border-b-border bg-b-card text-[12px] font-medium text-b-muted hover:border-b-border2 hover:text-b-ink transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
                  :disabled="page === totalPages" @click="page++">next</button>
        </div>
      </div>
    </section>

    <!-- ══ FOOTER ════════════════════════════════════════════════════════════════ -->
    <footer class="bg-b-card border-t border-b-border">
      <div class="max-w-content mx-auto px-7 pt-9 pb-0 grid gap-8"
           style="grid-template-columns: 1.6fr repeat(4, 1fr);">

        <div>
          <div class="flex items-center gap-2 mb-3">
            <svg width="20" height="20" viewBox="0 0 22 22">
              <rect x="1" y="1" width="20" height="20" rx="4" :style="{ fill: 'var(--brand-primary)' }" />
              <path d="M6 11 L10 15 L16 7" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="display font-semibold text-[15px] text-b-ink">techlearn</span>
            <span class="font-mono text-[10px] text-b-faint ml-0.5">v3.2.0</span>
          </div>
          <p class="text-[12px] text-b-muted leading-relaxed mb-4 max-w-[220px]">
            Internal engineering library. Self-hosted, single-org, built for our team — no SaaS, no telemetry.
          </p>
          <div class="inline-flex items-center gap-2 px-3 py-2 rounded-brand border border-b-border bg-b-surface">
            <span class="w-[6px] h-[6px] rounded-full bg-emerald-500 shrink-0" />
            <span class="font-mono text-[10.5px] font-bold" style="color: #1e9a4a;">STATUS · operational</span>
            <span class="font-mono text-[10px] text-b-faint">uptime 99.98%</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">LEARN</p>
          <div class="flex flex-col gap-2.5">
            <RouterLink to="/learn"  class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Tutorials</RouterLink>
            <RouterLink to="/learn"  class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Tracks</RouterLink>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Quizzes</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Authors</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Changelog</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">AUTHORING</p>
          <div class="flex flex-col gap-2.5">
            <RouterLink v-if="auth.role && ['author','editor','admin'].includes(auth.role ?? '')"
              to="/builder/new" class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Builder</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Builder</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Block reference</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Style guide</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Submit</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Workflow</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">PLATFORM</p>
          <div class="flex flex-col gap-2.5">
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Status page</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">API reference</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin/mqtt"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">MQTT bridges</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">MQTT bridges</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin/assets"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Assets</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Assets</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin/theme"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Theme</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Theme</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">HELP</p>
          <div class="flex flex-col gap-2.5">
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Shortcuts</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Report bug</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Contact admin</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Contact admin</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Privacy</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Terms</span>
          </div>
        </div>
      </div>

      <div class="border-t border-b-border bg-b-surface mt-8">
        <div class="max-w-content mx-auto px-7 h-10 flex items-center justify-between font-mono text-[10.5px] text-b-faint">
          <span>© 2025 techlearn · self-hosted · single-org · build a3f7c12 · last sync 4m</span>
          <div class="flex items-center gap-3">
            <span class="hover:text-b-ink cursor-default transition-colors">privacy</span>
            <span class="hover:text-b-ink cursor-default transition-colors">terms</span>
            <span class="hover:text-b-ink cursor-default transition-colors">a11y</span>
            <span class="px-1.5 py-0.5 border border-b-border rounded text-[9.5px] font-semibold tracking-wider">EN</span>
          </div>
        </div>
      </div>
    </footer>

  </div>
</template>


<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import type { Tutorial, Track, ResumeProgress } from '@/types/tutorial'
import SiteNav from '@/components/SiteNav.vue'

const auth   = useAuthStore()

// ── Types ──────────────────────────────────────────────────────────────────────

interface BannerSlide {
  id: string
  kind: 'tutorial' | 'product'
  eyebrow: string
  tag: string
  title: string
  desc: string
  cta: string
  href: string
  meta: string
  accentDot: string
  media_url:  string | null
  media_type: 'image' | 'video' | null
}

interface PublicStats {
  tutorial_count: number
  active_learners: number
  reading_hours: number
  author_count: number
}

// ── Banner slides — loaded from API ───────────────────────────────────────────

const bannerSlides = ref<BannerSlide[]>([])

const CLUSTER = [
  { l: 'TEMPERATURE', v: '72.4', u: '°C' },
  { l: 'PRESSURE',    v: '1.41', u: 'bar' },
  { l: 'FLOW',        v: '108',  u: 'L/min' },
  { l: 'LEVEL',       v: '64.0', u: '%' },
]

const HARDWARE = [
  { sku: 'TL-PCB-202', category: 'Bundle',  name: 'IoT Starter Kit',   price: '$64.00', stock: true },
  { sku: 'TL-MCU-001', category: 'MCU',     name: 'ESP32-S3 DevKit',   price: '$18.50', stock: true },
  { sku: 'TL-SEN-101', category: 'Sensor',  name: 'BME280 Breakout',   price: '$9.50',  stock: true },
  { sku: 'TL-PCB-201', category: 'PCB',     name: 'Carrier PCB v2',    price: '$14.00', stock: true },
]

// ── API state ──────────────────────────────────────────────────────────────────

const allTutorials = ref<Tutorial[]>([])
const tracks       = ref<Track[]>([])
const stats        = ref<PublicStats | null>(null)
const resume       = ref<ResumeProgress | null>(null)
const loading      = ref(true)
const total        = ref(0)
const trackFilter  = ref<string | null>(null)
const page         = ref(1)
const perPage      = 4

// ── Track colour map (from API, falls back to a palette) ───────────────────────

const FALLBACK_PALETTE = ['#2e62e8', '#7c3aed', '#dc2626', '#1e9a4a', '#d97706', '#0891b2']

const trackColorMap = computed<Record<string, string>>(() => {
  const map: Record<string, string> = {}
  tracks.value.forEach((t, i) => {
    map[t.name.toLowerCase()] = t.color || FALLBACK_PALETTE[i % FALLBACK_PALETTE.length]
  })
  return map
})

function trackColor(category: string): string {
  return trackColorMap.value[category.toLowerCase()] ?? FALLBACK_PALETTE[0]
}

// ── Tutorial derived state ─────────────────────────────────────────────────────

// Normalise: compare category lowercased against track name lowercased
const trackCounts = computed<Record<string, number>>(() => {
  const map: Record<string, number> = {}
  for (const t of allTutorials.value) {
    const key = (t.category || 'other').toLowerCase()
    map[key] = (map[key] ?? 0) + 1
  }
  return map
})

const filtered = computed<Tutorial[]>(() =>
  trackFilter.value
    ? allTutorials.value.filter(t => t.category.toLowerCase() === trackFilter.value!.toLowerCase())
    : allTutorials.value
)

const totalPages = computed(() => Math.ceil(filtered.value.length / perPage))

const pageItems = computed<Tutorial[]>(() =>
  filtered.value.slice((page.value - 1) * perPage, page.value * perPage)
)

const recentFour = computed<Tutorial[]>(() =>
  [...allTutorials.value]
    .sort((a, b) => {
      const aD = a.published_at ?? a.created_at ?? ''
      const bD = b.published_at ?? b.created_at ?? ''
      return bD.localeCompare(aD)
    })
    .slice(0, 4)
)

const staffPicks = computed<Tutorial[]>(() => {
  const recentIds = new Set(recentFour.value.map(t => t.id))
  const byTrack = new Map<string, Tutorial>()
  for (const t of allTutorials.value) {
    if (recentIds.has(t.id)) continue
    const key = (t.category || 'other').toLowerCase()
    if (!byTrack.has(key)) byTrack.set(key, t)
    if (byTrack.size >= 4) break
  }
  const result = Array.from(byTrack.values())
  if (result.length < 4) {
    for (const t of allTutorials.value) {
      if (recentIds.has(t.id) || result.some(r => r.id === t.id)) continue
      result.push(t)
      if (result.length >= 4) break
    }
  }
  return result.slice(0, 4)
})

// ── Stats bar cells ────────────────────────────────────────────────────────────

const statsCells = computed(() => [
  {
    eye: 'TUTORIALS',
    val: String(stats.value?.tutorial_count ?? (total.value || '—')),
    sub: `across ${tracks.value.length || 6} tracks`,
  },
  {
    eye: 'ACTIVE LEARNERS · 7D',
    val: stats.value ? stats.value.active_learners.toLocaleString() : '—',
    sub: 'unique readers',
  },
  {
    eye: 'READING HOURS · 30D',
    val: stats.value ? String(stats.value.reading_hours) : '—',
    sub: 'time on platform',
  },
  {
    eye: 'AUTHORS',
    val: stats.value ? String(stats.value.author_count) : '—',
    sub: 'contributing writers',
  },
  {
    eye: 'UPTIME',
    val: '99.98%',
    sub: 'broker · 46d 12h',
  },
])

// ── Banner carousel ────────────────────────────────────────────────────────────

const bannerIndex  = ref(0)
const bannerPaused = ref(false)
let   bannerTimer: number | undefined
const BANNER_INTERVAL = 6500

function bannerStart() {
  bannerStop()
  if (!bannerPaused.value)
    bannerTimer = window.setInterval(bannerNext, BANNER_INTERVAL)
}
function bannerStop() { if (bannerTimer) clearInterval(bannerTimer) }
function bannerNext() { bannerIndex.value = (bannerIndex.value + 1) % (bannerSlides.value.length || 1); bannerStart() }
function bannerPrev() { bannerIndex.value = (bannerIndex.value - 1 + (bannerSlides.value.length || 1)) % (bannerSlides.value.length || 1); bannerStart() }
function bannerGo(n: number) { bannerIndex.value = n; bannerStart() }

// ── Helpers ────────────────────────────────────────────────────────────────────

function fmtMins(t: Tutorial): string {
  const m = t.metadata?.read_time_minutes
  return m ? `${m} min` : ''
}

function fmtDate(iso: string | null): string {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}

function trackNum(idx: number): string {
  return String(idx + 1).padStart(3, '0')
}

function difficultyLabel(t: Tutorial): string {
  return t.metadata?.difficulty ?? ''
}

function difficultyColor(t: Tutorial): string {
  const d = difficultyLabel(t)
  if (d === 'beginner')     return '#1e9a4a'
  if (d === 'intermediate') return '#d97706'
  if (d === 'advanced')     return '#dc2626'
  return 'var(--b-faint)'
}

function setTrack(t: string | null) { trackFilter.value = t; page.value = 1 }

// ── Data fetch ─────────────────────────────────────────────────────────────────

async function fetchAll() {
  loading.value = true
  try {
    // allSettled: one failed call (tracks, stats) must not blank the
    // tutorial list (TAD RISK-1). Public page, so failures stay silent.
    const [tutRes, tracksRes, statsRes] = await Promise.allSettled([
      api.get<{ data: Tutorial[]; meta: { total: number } }>(
        '/tutorials/published',
        { params: { page: 1, per_page: 100 } },
      ),
      api.get<Track[]>('/tracks'),
      api.get<PublicStats>('/tutorials/public/stats'),
    ])
    if (tutRes.status === 'fulfilled') {
      allTutorials.value = tutRes.value.data.data
      total.value        = tutRes.value.data.meta.total
    }
    if (tracksRes.status === 'fulfilled') tracks.value = tracksRes.value.data
    if (statsRes.status === 'fulfilled')  stats.value  = statsRes.value.data
  } catch {
    // unexpected response shape — leave the sections empty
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
    const res = await api.get<BannerSlide[]>('/settings/banners')
    bannerSlides.value = res.data
  } catch {
    // leave empty — section renders nothing gracefully
  }
}

onMounted(async () => {
  await Promise.all([fetchAll(), fetchResume(), fetchBanners()])
  bannerStart()
})

onUnmounted(() => {
  bannerStop()
})
</script>


<style scoped>
.banner-fade { animation: bf .45s ease both; }
.banner-prog { animation: bp 6.5s linear forwards; width: 0; }
@keyframes bf { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes bp { from { width: 0; } to { width: 100%; } }

.line-clamp-2 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.line-clamp-3 { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }

@keyframes pulse { 0%,100% { opacity:1 } 50% { opacity:.45 } }
.animate-pulse { animation: pulse 1.5s ease-in-out infinite; }

@media (max-width: 1024px) {
  .grid[style*="1.4fr"] { grid-template-columns: 1fr !important; }
  .grid[style*="1.6fr"] { grid-template-columns: repeat(2, 1fr) !important; }
  .grid.grid-cols-4 { grid-template-columns: repeat(2, 1fr) !important; }
  .grid.grid-cols-3 { grid-template-columns: repeat(2, 1fr) !important; }
  .grid.grid-cols-5 { grid-template-columns: repeat(2, 1fr) !important; }
}
@media (max-width: 640px) {
  article[style*="grid-template-columns"] { grid-template-columns: 1fr !important; }
  .grid.grid-cols-4,
  .grid.grid-cols-3 { grid-template-columns: 1fr !important; }
  h1.display { font-size: 36px !important; }
}
</style>
