<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">

    <!-- ══ TOP NAV ══════════════════════════════════════════════════════════════ -->
    <SiteNav />

    <!-- ══ BANNER ═══════════════════════════════════════════════════════════════ -->
    <section v-if="bannersLoading || bannerSlides.length" class="border-b border-b-border bg-b-card" aria-roledescription="carousel" aria-label="Featured" v-on="bannerHold">
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-5 pb-5">

        <div class="flex items-center gap-3 mb-3.5">
          <span class="kicker"> <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" /> FEATURED · advertisements </span>
          <span class="flex-1 h-px bg-b-border" />
          <span v-if="bannerSlides.length" class="font-mono text-[10.5px] text-b-muted tracking-wider">
            {{ String(bannerIndex + 1).padStart(2, '0') }} / {{ String(bannerSlides.length).padStart(2, '0') }}<span class="max-sm:hidden">{{ bannerPaused ? ' · paused' : ' · auto 6.5s' }}</span>
          </span>
        </div>

        <article :key="bannerIndex" :aria-live="bannerRunning ? 'off' : 'polite'" class="relative rounded-brand overflow-hidden bg-b-mauve border border-b-border grid grid-cols-1 md:grid-cols-[1fr_minmax(0,460px)] md:min-h-[440px] banner-fade">
          <!-- Media LEFT -->
          <div class="aspect-[16/9] md:aspect-auto border-b md:border-b-0 md:border-r border-b-border relative overflow-hidden">
            <template v-if="bannerSlides[bannerIndex]?.media_url">
              <img
                v-if="bannerSlides[bannerIndex].media_type === 'image'"
                :src="bannerSlides[bannerIndex].media_url!"
                alt="" class="w-full h-full object-cover block absolute inset-0"
              />
              <video
                v-else
                :src="bannerSlides[bannerIndex].media_url!"
                :autoplay="!bannerPaused" loop muted playsinline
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
          <div class="p-5 md:p-8 flex flex-col min-h-[300px] md:min-h-0">
            <span class="kicker">
              <span class="inline-block w-[5px] h-[5px] rounded-full"
                    :style="{ background: bannerSlides[bannerIndex]?.accentDot }" />
              {{ bannerSlides[bannerIndex]?.eyebrow }}
            </span>
            <p class="display text-[30px] leading-[1.1] font-semibold mt-3 text-b-ink">
              {{ bannerSlides[bannerIndex]?.title }}
            </p>
            <p class="text-[14px] leading-[1.55] text-b-muted mt-3">
              {{ bannerSlides[bannerIndex]?.desc }}
            </p>
            <div class="mt-4 flex items-center gap-2.5 flex-wrap">
              <span class="font-mono text-[11px] text-b-muted px-2 py-1 rounded bg-b-card border border-b-border">
                {{ bannerSlides[bannerIndex]?.kind === 'tutorial'
                    ? bannerSlides[bannerIndex]?.href.replace(/^\/learn\/(?=.)/, '/tutorial/')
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
        <div class="mt-3.5 grid items-center gap-3 grid-cols-[auto_1fr] md:grid-cols-[auto_1fr_auto]">
          <div class="flex gap-1">
            <button class="w-11 h-11 md:w-7 md:h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
                    aria-label="Previous slide" @click="bannerPrev">
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" class="rotate-180"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </button>
            <button class="w-11 h-11 md:w-7 md:h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
                    :aria-label="bannerPaused ? 'Play slides' : 'Pause slides'" @click="bannerPaused = !bannerPaused">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path :d="bannerPaused ? 'M7 4l13 8-13 8z' : 'M6 4h4v16H6zM14 4h4v16h-4z'" /></svg>
            </button>
            <button class="w-11 h-11 md:w-7 md:h-7 rounded border border-b-border bg-b-card text-b-ink2 inline-flex items-center justify-center hover:bg-b-surface2 transition-colors"
                    aria-label="Next slide" @click="bannerNext">
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </button>
          </div>

          <div class="flex gap-1.5 overflow-hidden">
            <button
              v-for="(s, i) in bannerSlides" :key="s.id"
              class="flex-1 min-h-11 md:min-h-0 px-1.5 md:px-2.5 py-1.5 text-center md:text-left flex flex-col justify-center gap-0.5 min-w-0 relative border-l-2 transition-colors"
              :class="i === bannerIndex ? 'bg-b-sky' : 'bg-transparent hover:bg-b-surface'"
              :style="i === bannerIndex ? { borderLeftColor: 'var(--brand-primary)' } : { borderLeftColor: 'var(--b-border)' }"
              :aria-current="i === bannerIndex || undefined"
              @click="bannerGo(i)"
            >
              <span class="font-mono text-[9px] tracking-wider font-semibold"
                    :class="i === bannerIndex ? '' : 'text-b-muted'"
                    :style="i === bannerIndex ? { color: 'var(--brand-primary)' } : {}">
                {{ String(i + 1).padStart(2, '0') }}<span class="max-md:hidden"> · {{ s.kind.toUpperCase() }}</span>
              </span>
              <span class="max-md:hidden font-sans text-[11px] truncate"
                    :class="i === bannerIndex ? 'text-b-ink font-semibold' : 'text-b-ink2 font-medium'">
                {{ s.tag }}
              </span>
              <span class="sr-only">, go to slide: {{ s.title }}</span>
              <span v-if="i === bannerIndex && bannerRunning" class="absolute inset-x-0 bottom-0 h-0.5 banner-prog"
                    :style="{ background: 'var(--brand-primary)' }" />
            </button>
          </div>

          <span class="max-md:hidden font-mono text-[10.5px] text-b-muted tracking-wider">
            {{ bannerSlides[bannerIndex]?.kind === 'tutorial' ? 'TUTORIAL' : 'PRODUCT' }}
          </span>
        </div>
      </div>
    </section>

    <!-- ══ HERO ══════════════════════════════════════════════════════════════════ -->
    <section class="bg-b-card border-b border-b-border">
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 md:pt-16 pb-12 grid grid-cols-1 items-center gap-12"
           :class="{ 'min-[1025px]:grid-cols-[1.4fr_380px]': loading || stats }">

        <div>
          <span class="kicker">
            <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" />
            electronics · IoT · software
          </span>
          <h1 class="display text-[52px] leading-[1.04] font-semibold mt-3.5 max-w-[720px] text-b-ink"
              style="text-wrap: balance; letter-spacing: -0.02em;">
            The systems we run, taught by the engineers who maintain them.
          </h1>
          <p class="text-[16px] leading-[1.55] text-b-muted mt-4 max-w-[560px]">
            Interactive tutorials for Vue, IoT and platform engineering, with live data,
            code to run, and the parts to follow along.
          </p>

          <div class="mt-7 flex items-center gap-3 flex-wrap">
            <RouterLink to="/search"
              class="px-[18px] py-2.5 rounded-brand text-white text-[13.5px] font-semibold no-underline inline-flex items-center gap-2"
              :style="{ background: 'var(--brand-primary)' }">
              Browse {{ total > 1 ? `${total} tutorials` : 'tutorials' }}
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

          <!-- Resume strip: only for someone who has started a tutorial -->
          <div v-if="resume?.slug" class="mt-7 px-3.5 py-3 bg-b-surface border border-b-border rounded-brand grid items-center gap-3.5"
               style="grid-template-columns: auto 1fr auto;">
            <span class="kicker" :style="{ color: 'var(--brand-primary)' }">
              <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" />
              resume
            </span>
            <div class="flex flex-col gap-1 min-w-0">
              <span class="display text-[13px] font-medium text-b-ink truncate">
                {{ resume.title || resume.slug }}
              </span>
              <div class="grid items-center gap-2" style="grid-template-columns: 1fr auto;">
                <div class="h-[3px] bg-b-surface2 rounded-full overflow-hidden">
                  <div class="h-full rounded-full transition-all"
                       :style="{ width: resume.read_percentage + '%', background: 'var(--brand-primary)' }" />
                </div>
                <span class="font-mono text-[10.5px] text-b-muted">{{ Math.round(resume.read_percentage) }}%</span>
              </div>
            </div>
            <RouterLink
              :to="`/tutorial/${resume.slug}`"
              class="min-h-6 inline-flex items-center gap-1.5 text-[12px] font-semibold no-underline"
              :style="{ color: 'var(--brand-primary)' }">
              continue
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </RouterLink>
          </div>
        </div>

        <!-- Reading panel: counts from GET /tutorials/public/stats -->
        <div v-if="loading || stats" class="border border-b-border rounded-brand bg-b-surface overflow-hidden">
          <div class="px-3.5 py-2.5 bg-b-card border-b border-b-border">
            <span class="kicker">the library</span>
          </div>
          <dl class="grid grid-cols-2 gap-px bg-b-border">
            <div v-for="cell in statsCells" :key="cell.label" class="bg-b-card px-4 pt-3.5 pb-3">
              <dt class="kicker">{{ cell.label }}</dt>
              <dd class="display text-[26px] font-semibold leading-none text-b-ink mt-1.5">{{ cell.value }}</dd>
              <dd class="font-mono text-[10.5px] text-b-muted mt-1.5">{{ cell.note }}</dd>
            </div>
          </dl>
        </div>
      </div>
    </section>

    <!-- ══ TUTORIALS COULDN'T BE LOADED ═════════════════════════════════════════ -->
    <section v-if="failed" role="alert" class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-4">
      <h2 class="display text-[28px] font-semibold text-b-ink">The tutorials couldn’t be loaded</h2>
      <p class="text-[14px] text-b-muted mt-2">Check your connection, then try again.</p>
      <button class="mt-5 px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border hover:border-b-border2 transition-colors"
              @click="fetchAll">Try again</button>
    </section>

    <!-- ══ FRESH FROM THE TEAM ═══════════════════════════════════════════════════ -->
    <section v-if="loading || recentFour.length" class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-4">
      <div class="flex items-baseline justify-between gap-4 mb-5">
        <div class="flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <span class="kicker">just published</span>
          <h2 class="display text-[28px] font-semibold text-b-ink">Fresh from the team</h2>
        </div>
        <RouterLink to="/search" class="shrink-0 py-1 font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">
          all {{ total || '' }} →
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

      <div v-else class="grid grid-cols-4 gap-3">
        <RouterLink
          v-for="(t, i) in recentFour" :key="t.id"
          :to="`/tutorial/${t.slug}`"
          class="bg-b-card border border-b-border rounded-brand overflow-hidden flex flex-col text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-all"
        >
          <div class="relative h-[140px] overflow-hidden flex items-center justify-center"
               :style="{ background: coverGradient(trackColor(t.category)) }">
            <span class="absolute top-3 left-3 font-mono text-[10px] font-semibold text-white tracking-wider">TUT-{{ trackNum(i) }}</span>
            <span class="display text-[36px] font-extrabold text-white leading-none uppercase">{{ (t.category || 'TL').slice(0, 4) }}</span>
          </div>
          <div class="p-3 flex flex-col flex-1">
            <span class="kicker mb-1">{{ t.category || 'Tutorial' }}<span v-if="fmtMins(t)"> · {{ fmtMins(t) }}</span></span>
            <h3 class="display text-[14.5px] font-semibold leading-snug text-b-ink line-clamp-2 mb-2">{{ t.title }}</h3>
            <p class="text-[12px] text-b-muted leading-relaxed line-clamp-2 flex-1">{{ t.description }}</p>
            <div class="mt-2 pt-2 border-t border-b-border flex items-center justify-between font-mono text-[10.5px] text-b-subtle">
              <span>{{ t.author_name ?? 'author' }}</span>
              <span v-if="t.published_at">{{ fmtDate(t.published_at) }}</span>
            </div>
          </div>
        </RouterLink>
      </div>
    </section>

    <!-- ══ TRACKS GRID ═══════════════════════════════════════════════════════════ -->
    <section v-if="loading || tracks.length" class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-4">
      <div class="flex items-baseline gap-4 mb-5">
        <span class="kicker">tracks<template v-if="tracks.length"> · {{ tracks.length }}</template></span>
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
            <span class="font-mono text-[10px] font-semibold tracking-widest" :style="{ color: readable(trackColor(tr.name)) }">
              TRACK · {{ String(tr.order).padStart(2, '0') }}
            </span>
            <span v-if="!failed" class="font-mono text-[10px] px-1.5 py-px rounded-sm bg-b-surface2 text-b-muted">
              {{ trackCounts[tr.name.toLowerCase()] ?? 0 }}
            </span>
          </div>
          <h3 class="display text-[19px] font-semibold leading-tight text-b-ink">{{ tr.name }}</h3>
          <p class="text-[12.5px] text-b-muted leading-relaxed">{{ tr.description }}</p>
        </RouterLink>
      </div>
    </section>

    <!-- ══ HARDWARE STRIP ════════════════════════════════════════════════════════ -->
    <section v-if="parts.length" class="bg-b-card border-t border-b border-b-border mt-8">
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-8">
        <div class="flex items-baseline justify-between gap-4 mb-5">
          <div class="flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <span class="kicker">
              <span class="inline-block w-[5px] h-[5px] rounded-full" :style="{ background: 'var(--brand-primary)' }" />
              shop
            </span>
            <h2 class="display text-[24px] font-semibold text-b-ink">Parts to build with</h2>
          </div>
          <RouterLink to="/shop" class="shrink-0 py-1 font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">open shop →</RouterLink>
        </div>

        <div class="grid grid-cols-4 gap-2.5">
          <RouterLink
            v-for="hw in parts" :key="hw.sku"
            :to="`/shop?sku=${hw.sku}`"
            class="bg-b-surface border border-b-border rounded-brand overflow-hidden flex flex-col no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-all"
          >
            <div class="h-[90px] flex items-center justify-center relative overflow-hidden"
                 style="background: repeating-linear-gradient(45deg,#e4e7ed 0 10px,#eef0f4 10px 20px);">
              <img v-if="hw.image_ids?.[0]" :src="`/media/${hw.image_ids[0]}?variant=thumbnail`" alt="" class="absolute inset-0 w-full h-full object-cover" />
              <span v-else class="font-mono text-[10px] font-semibold text-b-muted tracking-wider">{{ hw.sku }}</span>
            </div>
            <div class="p-3 flex flex-col gap-1.5 flex-1">
              <span class="kicker">{{ categoryLabel(hw.category) }}</span>
              <p class="display text-[13.5px] font-semibold text-b-ink truncate">{{ hw.name }}</p>
              <div class="flex items-center justify-between mt-auto pt-2">
                <span class="font-mono text-[12px] font-semibold text-b-ink">${{ hw.price.toFixed(2) }}</span>
                <span class="font-mono text-[10px] flex items-center gap-1" :class="hw.stock === 'in_stock' ? 'text-emerald-700' : 'text-b-muted'">
                  <span class="inline-block w-[5px] h-[5px] rounded-full" :class="hw.stock === 'in_stock' ? 'bg-emerald-500' : 'bg-b-faint'" />
                  {{ { in_stock: 'in stock', low: 'low stock', backorder: 'backorder' }[hw.stock] }}
                </span>
              </div>
            </div>
          </RouterLink>
        </div>
      </div>
    </section>

    <!-- ══ MORE TUTORIALS ═══════════════════════════════════════════════════════════ -->
    <section v-if="morePicks.length > 0" class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-4">
      <div class="flex items-baseline justify-between gap-4 mb-5">
        <div class="flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <span class="kicker">across the tracks</span>
          <h2 class="display text-[28px] font-semibold text-b-ink">More to explore</h2>
        </div>
        <RouterLink to="/learn" class="shrink-0 py-1 font-mono text-[11px] text-b-muted hover:text-b-ink transition-colors no-underline">view all →</RouterLink>
      </div>
      <div class="grid grid-cols-4 gap-3">
        <RouterLink
          v-for="(t, i) in morePicks" :key="t.id"
          :to="`/tutorial/${t.slug}`"
          class="bg-b-card border border-b-border rounded-brand overflow-hidden flex flex-col text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-all"
        >
          <div class="relative h-[140px] overflow-hidden flex items-center justify-center"
               :style="{ background: coverGradient(trackColor(t.category)) }">
            <span class="absolute top-3 left-3 font-mono text-[10px] font-semibold text-white tracking-wider">TUT-{{ trackNum(i + 100) }}</span>
            <span class="display text-[36px] font-extrabold text-white leading-none uppercase">{{ (t.category || 'TL').slice(0, 4) }}</span>
          </div>
          <div class="p-3 flex flex-col flex-1">
            <span class="kicker mb-1">{{ t.category || 'Tutorial' }}<span v-if="fmtMins(t)"> · {{ fmtMins(t) }}</span></span>
            <h3 class="display text-[14.5px] font-semibold leading-snug text-b-ink line-clamp-2 mb-2">{{ t.title }}</h3>
            <p class="text-[12px] text-b-muted leading-relaxed line-clamp-2 flex-1">{{ t.description }}</p>
            <div class="mt-2 pt-2 border-t border-b-border flex items-center justify-between font-mono text-[10.5px] text-b-subtle">
              <span>{{ t.author_name ?? 'author' }}</span>
              <span v-if="difficultyLabel(t)" class="text-[10px] font-semibold" :style="{ color: difficultyText(difficultyLabel(t)) }">{{ difficultyLabel(t) }}</span>
            </div>
          </div>
        </RouterLink>
      </div>
    </section>

    <!-- ══ CONTRIBUTE ════════════════════════════════════════════════════════════ -->
    <section class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-12 grid grid-cols-1 md:grid-cols-[1fr_320px] items-center gap-6 md:gap-10">
      <div>
        <span class="kicker mb-2 block">contribute</span>
        <h2 class="display text-[28px] font-semibold leading-snug text-b-ink max-w-[540px]">
          The best tutorial is the one you haven’t written yet.
        </h2>
        <p class="text-[14px] text-b-muted leading-relaxed mt-3 max-w-[480px]">
          If you have built a tool, run a service or solved a hard problem, share how. The builder has structured blocks, a live preview and a review step before anything is published.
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
      </div>
    </section>

    <!-- ══ BROWSE THE LIBRARY ════════════════════════════════════════════════════ -->
    <section v-if="!failed" class="border-t border-b-border bg-b-surface py-9">
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7">

        <div class="flex items-baseline justify-between gap-4 mb-5">
          <h2 class="display text-[28px] font-semibold text-b-ink">Browse the library</h2>
          <span v-if="!loading" class="font-mono text-[11px] text-b-subtle">
            {{ allTutorials.length }} tutorial{{ allTutorials.length === 1 ? '' : 's' }}
            across {{ tracks.length }} track{{ tracks.length === 1 ? '' : 's' }}
          </span>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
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

        <p v-if="filtered.length" class="font-mono text-[11px] text-b-subtle mb-4">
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

        <div v-else-if="filtered.length === 0" class="flex flex-col items-center justify-center py-16 gap-4 text-b-subtle">
          <p class="text-[13px]">{{ trackFilter ? 'No tutorials in this track yet.' : 'No tutorials yet. They appear here once they are published.' }}</p>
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
                    :style="{ color: readable(trackColor(t.category)), background: trackColor(t.category) + '18' }">
                {{ t.category }}
              </span>
              <code class="font-mono text-[9.5px] text-b-subtle tracking-wider">
                TUT-{{ String((page - 1) * perPage + i + 1).padStart(3, '0') }}
              </code>
            </div>
            <h3 class="text-[13px] font-semibold leading-snug text-b-ink mb-2">{{ t.title }}</h3>
            <p class="text-[12px] text-b-muted leading-relaxed flex-1 line-clamp-3 mb-4">{{ t.description }}</p>
            <div class="flex items-center gap-2 pt-3 border-t border-b-surface2 mt-auto">
              <span v-if="difficultyLabel(t)" class="text-[10px] font-semibold px-1.5 py-0.5 rounded border"
                    :style="{ color: difficultyText(difficultyLabel(t)) }">
                {{ difficultyLabel(t) }}
              </span>
              <span v-if="fmtMins(t)" class="font-mono text-[11px] text-b-subtle ml-auto">{{ fmtMins(t) }}</span>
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
import { useCarousel } from '@/composables/useCarousel'
import { categoryLabel, type Product } from '@/types/shop'
import { coverGradient, difficultyText, readable } from '@/utils/contrast'
import { setPageMeta } from '@/utils/pageMeta'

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

const bannerSlides   = ref<BannerSlide[]>([])
const bannersLoading = ref(true)

// ── API state ──────────────────────────────────────────────────────────────────

const allTutorials = ref<Tutorial[]>([])
const tracks       = ref<Track[]>([])
const stats        = ref<PublicStats | null>(null)
const resume       = ref<ResumeProgress | null>(null)
const loading      = ref(true)
const failed       = ref(false)
const parts        = ref<Product[]>([])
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

const morePicks = computed<Tutorial[]>(() => {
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

const statsCells = computed(() => {
  const s = stats.value
  return [
    { label: 'tutorials',     value: s?.tutorial_count.toLocaleString('en-GB') ?? '—', note: tracks.value.length ? `in ${tracks.value.length} tracks` : 'published' },
    { label: 'learners',      value: s?.active_learners.toLocaleString('en-GB') ?? '—', note: 'last 7 days' },
    { label: 'reading hours', value: s?.reading_hours.toLocaleString('en-GB') ?? '—', note: 'last 30 days' },
    { label: 'authors',       value: s?.author_count.toLocaleString('en-GB') ?? '—', note: 'published here' },
  ]
})

// ── Banner carousel ────────────────────────────────────────────────────────────

const {
  index: bannerIndex, paused: bannerPaused, running: bannerRunning, hold: bannerHold,
  next: bannerNext, prev: bannerPrev, go: bannerGo,
} = useCarousel(computed(() => bannerSlides.value.length), 6500)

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

function setTrack(t: string | null) { trackFilter.value = t; page.value = 1 }

// ── Data fetch ─────────────────────────────────────────────────────────────────

async function fetchAll() {
  loading.value = true
  failed.value  = false
  try {
    // allSettled: one failed call (tracks, stats) must not blank the
    // tutorial list (TAD RISK-1). Only a missing list is reported.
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
    } else {
      failed.value = true
    }
    if (tracksRes.status === 'fulfilled') tracks.value = tracksRes.value.data
    if (statsRes.status === 'fulfilled')  stats.value  = statsRes.value.data
  } catch {
    failed.value = true  // unexpected response shape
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
    // no banners: the section is hidden
  } finally {
    bannersLoading.value = false
  }
}

// One available part from each category, up to four
async function fetchParts() {
  try {
    const res = await api.get<{ items: Product[] }>('/shop/products', { params: { page: 1, page_size: 100 } })
    const byCategory = new Map<string, Product>()
    for (const p of res.data.items) {
      if (p.stock !== 'backorder' && !byCategory.has(p.category)) byCategory.set(p.category, p)
    }
    parts.value = [...byCategory.values()].slice(0, 4)
  } catch {
    // the section stays hidden
  }
}

onMounted(async () => {
  setPageMeta()
  await Promise.all([fetchAll(), fetchResume(), fetchBanners(), fetchParts()])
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
  .grid.grid-cols-4 { grid-template-columns: repeat(2, 1fr) !important; }
  .grid.grid-cols-3 { grid-template-columns: repeat(2, 1fr) !important; }
}
@media (max-width: 640px) {
  .grid.grid-cols-4,
  .grid.grid-cols-3 { grid-template-columns: 1fr !important; }
  h1.display { font-size: 36px !important; }
}
</style>
