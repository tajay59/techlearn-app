<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')
const assetPickerOpen = ref(false)

const hasSource = computed(() => !!(p.value.asset_id || p.value.src))

function clearSource() {
  update('asset_id', '')
  update('src', '')
}

const FIT_OPTIONS = [
  { value: 'contain', label: 'Contain' },
  { value: 'cover', label: 'Cover' },
  { value: 'fill', label: 'Fill' },
  { value: 'none', label: 'None' },
]

const ALIGNMENT_OPTIONS = [
  { value: 'left', icon: 'format_align_left' },
  { value: 'center', icon: 'format_align_center' },
  { value: 'right', icon: 'format_align_right' },
]

// ── Padding / Margin link state ────────────────────────────────────────────

const POS_ICONS: Record<string, string> = {
  'left top':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M16 7H8a1 1 0 0 0-1 1v8a1 1 0 0 0 1.707.707l8-8A1 1 0 0 0 16 7" clip-rule="evenodd"/></svg>',
  'center top':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M17 15a1 1 0 0 0 .707-1.707l-5-5a1 1 0 0 0-1.414 0l-5 5A1 1 0 0 0 7 15z" clip-rule="evenodd"/></svg>',
  'right top':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M17 16V8a1 1 0 0 0-1-1H8a1 1 0 0 0-.707 1.707l8 8A1 1 0 0 0 17 16" clip-rule="evenodd"/></svg>',
  'left center':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M15 7a1 1 0 0 0-1.707-.707l-5 5a1 1 0 0 0 0 1.414l5 5A1 1 0 0 0 15 17z" clip-rule="evenodd"/></svg>',
  center:
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" d="M12 22q-2.075 0-3.9-.788t-3.175-2.137T2.788 15.9T2 12t.788-3.9t2.137-3.175T8.1 2.788T12 2t3.9.788t3.175 2.137T21.213 8.1T22 12t-.788 3.9t-2.137 3.175t-3.175 2.138T12 22"/></svg>',
  'right center':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M9 17a1 1 0 0 0 1.707.707l5-5a1 1 0 0 0 0-1.414l-5-5A1 1 0 0 0 9 7z" clip-rule="evenodd"/></svg>',
  'left bottom':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M7 8v8a1 1 0 0 0 1 1h8a1 1 0 0 0 .707-1.707l-8-8A1 1 0 0 0 7 8" clip-rule="evenodd"/></svg>',
  'center bottom':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path fill="currentColor" fill-rule="evenodd" d="M7 9a1 1 0 0 0-.707 1.707l5 5a1 1 0 0 0 1.414 0l5-5A1 1 0 0 0 17 9z" clip-rule="evenodd"/></svg>',
  'right bottom':
    '<svg class="h-5 w-5" viewBox="0 0 24 24"><path d="M0 0h24v24H0z" fill="none"/><path transform="translate(24,0) scale(-1,1)" fill="currentColor" fill-rule="evenodd" d="M7 8v8a1 1 0 0 0 1 1h8a1 1 0 0 0 .707-1.707l-8-8A1 1 0 0 0 7 8" clip-rule="evenodd"/></svg>',
}
function posIcon(pos: string) {
  return POS_ICONS[pos] ?? pos
}
</script>

<template>
  <VSheet class="flex-1 overflow-y-auto flex flex-col">
    <VTabs v-model="tab" color="primary" density="compact">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab" class="flex-1">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component" class="flex flex-col">
        <!-- Image source -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="text-[11px] text-gray-500">Image source</div>

          <!-- Thumbnail preview -->
          <div
            v-if="p.asset_id"
            class="relative rounded-xl overflow-hidden border border-gray-200 bg-gray-50"
          >
            <img :src="`/media/${p.asset_id}`" class="w-full h-28 object-cover" alt="" />
            <VBtn
              icon
              size="x-small"
              variant="elevated"
              class="absolute top-1.5 right-1.5 bg-white! text-gray-500"
              title="Clear image"
              @click="clearSource"
            >
              <AppIcon icon="close" class="text-[14px]" />
            </VBtn>
          </div>

          <VBtn
            variant="outlined"
            size="small"
            class="w-full border-neutral-300 text-gray-600 justify-start"
            @click="assetPickerOpen = true"
          >
            <AppIcon icon="image" class="text-[16px] mr-2" />
            {{ p.asset_id ? 'Change image…' : 'Choose from library…' }}
          </VBtn>

          <AssetPickerDialog
            v-model="assetPickerOpen"
            :types="['image']"
            :current-value="(p.asset_id as string) ?? undefined"
            :tutorial-id="builder.tutorialId ?? undefined"
            :block-id="block.id"
            @select="
              id => {
                update('asset_id', id)
                update('src', '')
              }
            "
          />

          <!-- External URL -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Or external URL</div>
            <VTextField
              :model-value="(p.src as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="https://example.com/image.jpg"
              @update:model-value="
                v => {
                  update('src', v)
                  if (v) update('asset_id', '')
                }
              "
            />
          </div>

          <VBtn
            v-if="hasSource && !p.asset_id"
            variant="plain"
            size="x-small"
            class="text-gray-400 px-0!"
            @click="clearSource"
            >Clear source</VBtn
          >
        </div>

        <VDivider />

        <!-- Alt + Caption -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Alt text</div>
            <VTextField
              :model-value="(p.alt as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="Describe the image"
              @update:model-value="v => update('alt', v)"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Caption</div>
            <VTextField
              :model-value="(p.caption as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="Image caption (optional)"
              @update:model-value="v => update('caption', v)"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Credits</div>
            <VTextField
              :model-value="(p.credits as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="© Photographer / Source"
              @update:model-value="v => update('credits', v)"
            />
          </div>
        </div>

        <VDivider />

        <!-- Link -->
        <div class="px-4 pt-3 pb-2">
          <div class="text-[10px] text-gray-400 mb-1">
            Link URL <span class="text-gray-300">(makes image clickable)</span>
          </div>
          <VTextField
            :model-value="(p.href as string) ?? ''"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            class="border rounded-xl border-neutral-300 overflow-hidden"
            placeholder="https://"
            @update:model-value="v => update('href', v)"
          />
          <AddressWarning :value="p.href" kind="link" />
        </div>

        <VDivider />

        <!-- Dimensions -->
        <div class="px-4 pt-3 pb-2">
          <div class="text-[11px] text-gray-500 mb-1.5">Dimensions</div>
          <div class="grid grid-cols-2 gap-2">
            <div>
              <div class="text-[10px] text-gray-400 mb-1">Width</div>
              <VTextField
                :model-value="(p.width as string) ?? ''"
                density="compact"
                variant="solo-inverted"
                flat
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                placeholder="100%"
                @update:model-value="v => update('width', v)"
              />
            </div>
            <div>
              <div class="text-[10px] text-gray-400 mb-1">Height</div>
              <VTextField
                :model-value="(p.height as string) ?? ''"
                density="compact"
                variant="solo-inverted"
                flat
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                placeholder="auto"
                @update:model-value="v => update('height', v)"
              />
            </div>
          </div>
        </div>

        <VDivider />

        <!-- Object fit -->
        <div class="px-4 pt-3 pb-2">
          <div class="text-[11px] text-gray-500 mb-1.5">Object fit</div>
          <VBtnToggle
            :model-value="p.fit ?? 'contain'"
            mandatory
            density="compact"
            variant="outlined"
            divided
            rounded="lg"
            class="w-full"
            @update:model-value="v => update('fit', v)"
          >
            <VBtn
              v-for="opt in FIT_OPTIONS"
              :key="opt.value"
              :value="opt.value"
              class="flex-1 text-xs"
            >
              {{ opt.label }}
            </VBtn>
          </VBtnToggle>
        </div>

        <VDivider />

        <!-- Alignment -->
        <div class="px-4 pt-3 pb-2">
          <div class="text-[11px] text-gray-500 mb-1.5">Alignment</div>
          <VBtnToggle
            :model-value="p.alignment ?? 'left'"
            mandatory
            density="compact"
            variant="outlined"
            divided
            rounded="lg"
            class="w-full"
            @update:model-value="v => update('alignment', v)"
          >
            <VBtn v-for="a in ALIGNMENT_OPTIONS" :key="a.value" :value="a.value" class="flex-1">
              <AppIcon :icon="a.icon" class="text-[16px]!" />
            </VBtn>
          </VBtnToggle>
        </div>

        <VDivider />

        <!-- Image border radius -->
        <div class="px-4 pt-3 pb-2">
          <div class="text-[11px] text-gray-500 mb-1.5">Image border radius</div>
          <VTextField
            :model-value="(p.imageBorderRadius as string) ?? ''"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            class="border rounded-xl border-neutral-300 overflow-hidden"
            placeholder="0px"
            @update:model-value="v => update('imageBorderRadius', v)"
          />
        </div>

        <VDivider />

        <!-- Image position -->
        <div class="px-4 pt-3 pb-2">
          <div class="text-[11px] text-gray-500 mb-1.5">Image position</div>
          <div class="grid grid-cols-3 gap-1">
            <button
              v-for="pos in [
                'left top',
                'center top',
                'right top',
                'left center',
                'center',
                'right center',
                'left bottom',
                'center bottom',
                'right bottom',
              ]"
              :key="pos"
              class="flex items-center justify-center p-1.5 rounded-lg border transition-colors"
              :class="
                ((p.imageObjectPosition as string) ?? 'center') === pos
                  ? 'border-blue-500 bg-blue-50 text-blue-600'
                  : 'border-gray-200 text-gray-400 hover:bg-gray-50 hover:text-gray-600'
              "
              :title="pos"
              @click="update('imageObjectPosition', pos)"
              v-html="posIcon(pos)"
            />
          </div>
        </div>

        <VDivider />

        <!-- Opacity -->
        <div class="px-4 pt-3 pb-3">
          <div class="text-[11px] text-gray-500 mb-1">
            Opacity <span class="text-gray-400 ml-1">{{ (p.opacity as number) ?? 100 }}%</span>
          </div>
          <VSlider
            :model-value="(p.opacity as number) ?? 100"
            :min="0"
            :max="100"
            :step="1"
            density="compact"
            hide-details
            color="primary"
            @update:model-value="v => update('opacity', v)"
          />
        </div>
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
