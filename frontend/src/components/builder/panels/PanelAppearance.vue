<script setup lang="ts">
import { ref } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { AnyBlock, BlockStyle } from '@/types/tutorial'
import { FONT_OPTIONS, WEIGHT_OPTIONS } from '@/composables/useBlockPanel'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()

function styleVal(key: keyof BlockStyle): string {
  return (props.block.style?.[key] as string) ?? ''
}
function updateStyle(key: keyof BlockStyle, value: string) {
  builder.updateStyle(props.block.id, key, value)
}

const borderRadiusLinked = ref(true)
const paddingLinked = ref(true)
const marginLinked = ref(true)

function unlinkBorderRadius() {
  borderRadiusLinked.value = false
  const v = styleVal('borderRadius')
  if (v) {
    updateStyle('borderTopLeftRadius', v)
    updateStyle('borderTopRightRadius', v)
    updateStyle('borderBottomRightRadius', v)
    updateStyle('borderBottomLeftRadius', v)
    updateStyle('borderRadius', '')
  }
}
function linkBorderRadius() {
  borderRadiusLinked.value = true
  const v = styleVal('borderTopLeftRadius') || styleVal('borderRadius')
  updateStyle('borderTopLeftRadius', '')
  updateStyle('borderTopRightRadius', '')
  updateStyle('borderBottomRightRadius', '')
  updateStyle('borderBottomLeftRadius', '')
  updateStyle('borderRadius', v)
}
function unlinkPadding() {
  paddingLinked.value = false
  const v = styleVal('padding')
  if (v) {
    updateStyle('paddingTop', v)
    updateStyle('paddingRight', v)
    updateStyle('paddingBottom', v)
    updateStyle('paddingLeft', v)
    updateStyle('padding', '')
  }
}
function linkPadding() {
  paddingLinked.value = true
  const v = styleVal('paddingTop') || styleVal('padding')
  updateStyle('paddingTop', '')
  updateStyle('paddingRight', '')
  updateStyle('paddingBottom', '')
  updateStyle('paddingLeft', '')
  updateStyle('padding', v)
}
function unlinkMargin() {
  marginLinked.value = false
  const v = styleVal('margin')
  if (v) {
    updateStyle('marginTop', v)
    updateStyle('marginRight', v)
    updateStyle('marginBottom', v)
    updateStyle('marginLeft', v)
    updateStyle('margin', '')
  }
}
function linkMargin() {
  marginLinked.value = true
  const v = styleVal('marginTop') || styleVal('margin')
  updateStyle('marginTop', '')
  updateStyle('marginRight', '')
  updateStyle('marginBottom', '')
  updateStyle('marginLeft', '')
  updateStyle('margin', v)
}

const showSection = ref(true)
</script>

<template>
  <div class="border-t border-gray-100">
    <button
      class="w-full flex items-center justify-between px-4 py-2.5 text-[10px] font-bold text-gray-400 uppercase tracking-wider hover:bg-gray-50 transition-colors"
      @click="showSection = !showSection"
    >
      Appearance
      <AppIcon
        icon="expand_less"
        class="text-[14px] transition-transform"
        :class="{ 'rotate-180': !showSection }"
      />
    </button>

    <div v-if="showSection" class="px-4 pb-4 space-y-4">
      <!-- Size -->
      <div class="space-y-2">
        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Size</div>
        <div class="grid grid-cols-2 gap-2">
          <div>
            <div class="text-[11px] text-gray-500 mb-1">Width</div>
            <VTextField
              :model-value="styleVal('width')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="100%, 480px"
              @update:model-value="updateStyle('width', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[11px] text-gray-500 mb-1">Height</div>
            <VTextField
              :model-value="styleVal('height')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="auto, 200px"
              @update:model-value="updateStyle('height', $event ?? '')"
            />
          </div>
        </div>
      </div>

      <!-- Typography -->
      <div class="space-y-2">
        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Typography</div>
        <div>
          <div class="text-[11px] text-gray-500 mb-1">Font family</div>
          <VAutocomplete
            :model-value="styleVal('fontFamily') || null"
            :items="FONT_OPTIONS"
            item-title="label"
            item-value="value"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            class="border rounded-xl border-neutral-300 overflow-hidden"
            placeholder="Default"
            clearable
            @update:model-value="updateStyle('fontFamily', $event ?? '')"
          >
            <template #item="{ props: iProps, item }">
              <VListItem v-bind="iProps" :style="item.value ? { fontFamily: item.value } : {}" />
            </template>
          </VAutocomplete>
        </div>
        <div class="grid grid-cols-2 gap-2">
          <div>
            <div class="text-[11px] text-gray-500 mb-1">Font size</div>
            <VTextField
              :model-value="styleVal('fontSize')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="16px, 1rem"
              @update:model-value="updateStyle('fontSize', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[11px] text-gray-500 mb-1">Weight</div>
            <VSelect
              :model-value="styleVal('fontWeight') || null"
              :items="WEIGHT_OPTIONS"
              item-title="label"
              item-value="value"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              clearable
              @update:model-value="updateStyle('fontWeight', $event ?? '')"
            />
          </div>
        </div>
      </div>

      <!-- Color -->
      <div class="space-y-2">
        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Color</div>
        <div>
          <div class="text-[11px] text-gray-500 mb-1">Text color</div>
          <div class="flex items-center gap-2">
            <input
              :value="styleVal('color')"
              type="color"
              class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
              @input="updateStyle('color', ($event.target as HTMLInputElement).value)"
            />
            <VTextField
              :model-value="styleVal('color')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="inherit"
              @update:model-value="updateStyle('color', $event ?? '')"
            />
          </div>
        </div>
        <div>
          <div class="text-[11px] text-gray-500 mb-1">Background</div>
          <div class="flex items-center gap-2">
            <div
              class="relative w-8 h-8 shrink-0 rounded border border-gray-200 overflow-hidden cursor-pointer"
              style="
                background-image:
                  linear-gradient(45deg, #ccc 25%, transparent 25%),
                  linear-gradient(-45deg, #ccc 25%, transparent 25%),
                  linear-gradient(45deg, transparent 75%, #ccc 75%),
                  linear-gradient(-45deg, transparent 75%, #ccc 75%);
                background-size: 8px 8px;
                background-position:
                  0 0,
                  0 4px,
                  4px -4px,
                  -4px 0;
              "
              @click="updateStyle('backgroundColor', 'transparent')"
            >
              <div
                class="absolute inset-0 rounded"
                :style="
                  styleVal('backgroundColor') && styleVal('backgroundColor') !== 'transparent'
                    ? { background: styleVal('backgroundColor') }
                    : {}
                "
              />
            </div>
            <input
              :value="styleVal('backgroundColor') || '#ffffff'"
              type="color"
              class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
              @input="updateStyle('backgroundColor', ($event.target as HTMLInputElement).value)"
            />
            <VTextField
              :model-value="styleVal('backgroundColor')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="transparent"
              @update:model-value="updateStyle('backgroundColor', $event ?? '')"
            />
          </div>
          <VBtn
            variant="plain"
            size="x-small"
            class="text-gray-400 px-0! mt-1"
            @click="updateStyle('backgroundColor', 'transparent')"
          >
            Set transparent
          </VBtn>
        </div>
      </div>

      <!-- Border radius -->
      <div class="space-y-2">
        <div class="flex items-center justify-between">
          <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
            Border radius
          </div>
          <VBtn
            icon
            variant="plain"
            size="x-small"
            :color="borderRadiusLinked ? 'primary' : undefined"
            @click="borderRadiusLinked ? unlinkBorderRadius() : linkBorderRadius()"
          >
            <AppIcon :icon="borderRadiusLinked ? 'link' : 'link_off'" class="text-[14px]!" />
          </VBtn>
        </div>
        <div v-if="borderRadiusLinked">
          <VTextField
            :model-value="styleVal('borderRadius')"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            class="border rounded-xl border-neutral-300 overflow-hidden"
            placeholder="8px, 50%"
            @update:model-value="updateStyle('borderRadius', $event ?? '')"
          />
        </div>
        <div v-else class="grid grid-cols-2 gap-2">
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Top left</div>
            <VTextField
              :model-value="styleVal('borderTopLeftRadius')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('borderTopLeftRadius', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Top right</div>
            <VTextField
              :model-value="styleVal('borderTopRightRadius')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('borderTopRightRadius', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Bottom left</div>
            <VTextField
              :model-value="styleVal('borderBottomLeftRadius')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('borderBottomLeftRadius', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Bottom right</div>
            <VTextField
              :model-value="styleVal('borderBottomRightRadius')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('borderBottomRightRadius', $event ?? '')"
            />
          </div>
        </div>
      </div>

      <!-- Padding -->
      <div class="space-y-2">
        <div class="flex items-center justify-between">
          <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Padding</div>
          <VBtn
            icon
            variant="plain"
            size="x-small"
            :color="paddingLinked ? 'primary' : undefined"
            @click="paddingLinked ? unlinkPadding() : linkPadding()"
          >
            <AppIcon :icon="paddingLinked ? 'link' : 'link_off'" class="text-[14px]!" />
          </VBtn>
        </div>
        <div v-if="paddingLinked">
          <VTextField
            :model-value="styleVal('padding')"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            class="border rounded-xl border-neutral-300 overflow-hidden"
            placeholder="16px, 1rem 2rem"
            @update:model-value="updateStyle('padding', $event ?? '')"
          />
        </div>
        <div v-else class="grid grid-cols-2 gap-2">
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Top</div>
            <VTextField
              :model-value="styleVal('paddingTop')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('paddingTop', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Right</div>
            <VTextField
              :model-value="styleVal('paddingRight')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('paddingRight', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Bottom</div>
            <VTextField
              :model-value="styleVal('paddingBottom')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('paddingBottom', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Left</div>
            <VTextField
              :model-value="styleVal('paddingLeft')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('paddingLeft', $event ?? '')"
            />
          </div>
        </div>
      </div>

      <!-- Margin -->
      <div class="space-y-2">
        <div class="flex items-center justify-between">
          <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Margin</div>
          <VBtn
            icon
            variant="plain"
            size="x-small"
            :color="marginLinked ? 'primary' : undefined"
            @click="marginLinked ? unlinkMargin() : linkMargin()"
          >
            <AppIcon :icon="marginLinked ? 'link' : 'link_off'" class="text-[14px]!" />
          </VBtn>
        </div>
        <div v-if="marginLinked">
          <VTextField
            :model-value="styleVal('margin')"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            class="border rounded-xl border-neutral-300 overflow-hidden"
            placeholder="0 auto, 16px"
            @update:model-value="updateStyle('margin', $event ?? '')"
          />
        </div>
        <div v-else class="grid grid-cols-2 gap-2">
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Top</div>
            <VTextField
              :model-value="styleVal('marginTop')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('marginTop', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Right</div>
            <VTextField
              :model-value="styleVal('marginRight')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('marginRight', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Bottom</div>
            <VTextField
              :model-value="styleVal('marginBottom')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('marginBottom', $event ?? '')"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Left</div>
            <VTextField
              :model-value="styleVal('marginLeft')"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="updateStyle('marginLeft', $event ?? '')"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
