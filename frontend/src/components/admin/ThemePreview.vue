<script setup lang="ts">
// The parts of the site the theme reaches, for the Theme page. It takes the mode
// it is in from the nearest data-theme (assets/main.css).
defineProps<{ label: string }>()
</script>

<template>
  <figure class="rounded-brand border border-b-border bg-b-surface text-b-ink">
    <figcaption class="px-4 py-2.5 border-b border-b-border text-[13px] font-semibold">
      {{ label }}
    </figcaption>
    <!-- A picture of the site, not controls: nothing in it can be reached or pressed -->
    <div class="p-4 flex flex-col gap-3 text-[13px]" aria-hidden="true">
      <div class="rounded-brand border border-b-border bg-b-card p-4 flex flex-col gap-2">
        <p class="display text-[16px] font-semibold leading-snug">
          Read a temperature sensor over MQTT
        </p>
        <p class="text-b-muted leading-relaxed">
          Wire the part, read it, and check the numbers against a meter.
        </p>
        <p
          class="pt-2.5 border-t border-b-border flex items-center gap-2 font-mono text-[11px] text-b-muted"
        >
          <span class="px-1.5 py-0.5 rounded-chip bg-b-surface2 text-b-ink2">electronics</span>
          8 min · beginner
        </p>
      </div>
      <div class="h-1 rounded-full bg-b-surface2 overflow-hidden">
        <div class="h-full w-2/5 bg-brand" />
      </div>
      <div class="flex items-center gap-2">
        <span class="px-4 py-2 rounded-brand bg-brand text-brand-on font-semibold"
          >Start tutorial</span
        >
        <span class="px-3 py-2 text-brand font-semibold underline underline-offset-2"
          >All tutorials</span
        >
      </div>
      <span
        class="rounded-brand border border-b-border2 bg-b-card px-3 py-2 font-mono text-[12px] text-b-muted"
        >lab/bench/temperature</span
      >
    </div>
  </figure>
</template>
