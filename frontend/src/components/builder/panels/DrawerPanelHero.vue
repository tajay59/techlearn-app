<template>
  <VSheet>
    <VTabs v-model="tab" color="primary">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider></VDivider>

    <VTabsWindow v-model="tab">
      <VTabsWindowItem value="component">
        <VSheet>
          <!-- ══════════════════════════════════════════════
                COMPONENT TAB
          ══════════════════════════════════════════════ -->
          <VExpansionPanels v-model="openSections">
            <!-- Badge -->
            <VExpansionPanel value="badge">
              <VExpansionPanelTitle>Badge</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-4 pb-5 pt-1">
                  <!-- Visible -->
                  <div class="flex items-center justify-between">
                    <div class="text-[11px] text-gray-500">Visible</div>
                    <VSwitch
                      :model-value="p.badgeVisible ?? false"
                      density="compact"
                      color="primary"
                      inset
                      hide-details
                      @update:model-value="v => update('badgeVisible', v)"
                    />
                  </div>

                  <!-- Text -->
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Text</div>
                    <VTextField
                      :model-value="(p.badgeText as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="Available for Work"
                      @update:model-value="v => update('badgeText', v)"
                    />
                  </div>

                  <!-- Colors -->
                  <div class="space-y-3">
                    <div>
                      <div class="flex items-center justify-between mb-1">
                        <div class="text-[11px] text-gray-500">Background</div>
                        <VBtn
                          variant="plain"
                          size="x-small"
                          class="text-gray-400 px-0!"
                          @click="update('badgeColor', 'transparent')"
                          >Transparent</VBtn
                        >
                      </div>
                      <ColorAlphaPicker
                        :model-value="(p.badgeColor as string) ?? ''"
                        placeholder="rgba(255,255,255,0.15)"
                        @update:model-value="v => update('badgeColor', v)"
                      />
                    </div>
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Dot color</div>
                      <ColorAlphaPicker
                        :model-value="(p.badgeDotColor as string) ?? ''"
                        placeholder="#22c55e"
                        @update:model-value="v => update('badgeDotColor', v)"
                      />
                    </div>
                  </div>

                  <!-- Border -->
                  <div class="space-y-3">
                    <div
                      class="text-[10px] font-bold text-gray-400 uppercase tracking-widest pt-1 border-t border-gray-100"
                    >
                      Border
                    </div>
                    <div class="grid grid-cols-2 gap-3">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Width</div>
                        <VTextField
                          :model-value="(p.badgeBorderWidth as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('badgeBorderWidth', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Style</div>
                        <VSelect
                          :model-value="(p.badgeBorderStyle as string) || 'solid'"
                          :items="BORDER_STYLE_OPTIONS"
                          item-title="label"
                          item-value="value"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          @update:model-value="v => update('badgeBorderStyle', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Color</div>
                        <ColorAlphaPicker
                          :model-value="(p.badgeBorderColor as string) ?? ''"
                          placeholder="#ffffff"
                          @update:model-value="v => update('badgeBorderColor', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Radius</div>
                        <VTextField
                          :model-value="(p.badgeBorderRadius as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="9999px"
                          @update:model-value="v => update('badgeBorderRadius', v)"
                        />
                      </div>
                    </div>
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Border gradient</div>
                      <VTextField
                        :model-value="(p.badgeBorderGradient as string) ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="linear-gradient(to right, #f00, #00f)"
                        @update:model-value="v => update('badgeBorderGradient', v)"
                      />
                      <p class="text-[10px] text-gray-400 mt-1.5">
                        Overrides border color. Requires border width.
                      </p>
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Title -->
            <VExpansionPanel value="title">
              <VExpansionPanelTitle>Title</VExpansionPanelTitle>
              <VExpansionPanelText>
                <TitleConfigPanel
                  :blockId="block.id"
                  configKey="titleConfig"
                  label="Title"
                  :modelValue="(p as HeroProps).titleConfig"
                  :heroProps="p as HeroProps"
                />
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Subtitle -->
            <VExpansionPanel value="subtitle">
              <VExpansionPanelTitle>Subtitle</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="px-4 py-3 flex items-center justify-between border-b border-gray-100">
                  <div class="text-[11px] text-gray-500">Visible</div>
                  <VSwitch
                    :model-value="p.subtitleVisible ?? true"
                    density="compact"
                    color="primary"
                    inset
                    hide-details
                    @update:model-value="v => update('subtitleVisible', v)"
                  />
                </div>
                <TitleConfigPanel
                  :blockId="block.id"
                  configKey="subtitleConfig"
                  label="Subtitle"
                  :modelValue="(p as HeroProps).subtitleConfig"
                  :heroProps="p as HeroProps"
                />
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- CTA Buttons -->
            <VExpansionPanel value="cta">
              <VExpansionPanelTitle>CTA Buttons</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-4 pb-4">
                  <!-- Direction -->
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Layout</div>
                    <VBtnToggle
                      :model-value="(p.ctaDirection as string) ?? 'horizontal'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      @update:model-value="v => update('ctaDirection', v)"
                    >
                      <VBtn
                        v-for="d in ['horizontal', 'vertical'] as const"
                        :key="d"
                        :value="d"
                        class="flex-1"
                      >
                        <AppIcon
                          :icon="d === 'horizontal' ? 'table_rows' : 'view_column'"
                          class="text-[13px] mr-1"
                        />
                        {{ d.charAt(0).toUpperCase() + d.slice(1) }}
                      </VBtn>
                    </VBtnToggle>
                    <p class="text-[10px] text-gray-400 mt-1.5">
                      If a button's width is set to 100%, this layout toggle will have no effect on
                      that button.
                    </p>
                  </div>
                </div>

                <!-- Nested accordions for Primary / Secondary — no outer padding so borders go edge-to-edge -->
                <VExpansionPanels
                  v-model="openCtaSections"
                  class="panel-accordion"
                  variant="accordion"
                >
                  <!-- Primary -->
                  <VExpansionPanel value="cta-primary">
                    <VExpansionPanelTitle>
                      <div class="flex items-center justify-between flex-1 mr-2">
                        <span>Primary</span>
                        <VSwitch
                          :model-value="p.ctaVisible ?? true"
                          density="compact"
                          color="primary"
                          hide-details
                          @update:model-value="v => update('ctaVisible', v)"
                          @click.stop
                          inset
                        />
                      </div>
                    </VExpansionPanelTitle>
                    <VExpansionPanelText>
                      <div class="space-y-3 px-4 pb-4">
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Label</div>
                            <VTextField
                              :model-value="p.cta_label ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="Get started"
                              @update:model-value="v => update('cta_label', v)"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">URL</div>
                            <VTextField
                              :model-value="p.cta_url ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="https://"
                              @update:model-value="v => update('cta_url', v)"
                            />
                            <AddressWarning :value="p.cta_url" kind="link" />
                          </div>
                        </div>
                        <div class="flex items-center justify-between">
                          <div class="text-[11px] text-gray-500">Open in new tab</div>
                          <VSwitch
                            :model-value="p.cta_newTab ?? false"
                            density="compact"
                            color="primary"
                            inset
                            hide-details
                            @update:model-value="v => update('cta_newTab', v)"
                          />
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Typography
                        </div>
                        <div class="space-y-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Font family</div>
                            <VAutocomplete
                              :model-value="elStyleVal('ctaStyle', 'fontFamily')"
                              :items="FONT_OPTIONS"
                              item-title="label"
                              item-value="value"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="Inherit"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'fontFamily', v ?? '')
                              "
                            >
                              <template #item="{ item, props: iProps }">
                                <VListItem
                                  v-bind="iProps"
                                  :style="item.value ? { fontFamily: item.value } : {}"
                                />
                              </template>
                            </VAutocomplete>
                          </div>
                          <div class="grid grid-cols-2 gap-2">
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Weight</div>
                              <VSelect
                                :model-value="elStyleVal('ctaStyle', 'fontWeight')"
                                :items="WEIGHT_OPTIONS"
                                item-title="label"
                                item-value="value"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="Inherit"
                                @update:model-value="
                                  v => updateElStyle('ctaStyle', 'fontWeight', v ?? '')
                                "
                              />
                            </div>
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Size</div>
                              <VTextField
                                :model-value="elStyleVal('ctaStyle', 'fontSize')"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="0.875rem"
                                @update:model-value="
                                  v => updateElStyle('ctaStyle', 'fontSize', v ?? '')
                                "
                              />
                            </div>
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Line height</div>
                              <VTextField
                                :model-value="elStyleVal('ctaStyle', 'lineHeight')"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="1.25"
                                @update:model-value="
                                  v => updateElStyle('ctaStyle', 'lineHeight', v ?? '')
                                "
                              />
                            </div>
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Letter spacing</div>
                              <VTextField
                                :model-value="elStyleVal('ctaStyle', 'letterSpacing')"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="0em"
                                @update:model-value="
                                  v => updateElStyle('ctaStyle', 'letterSpacing', v ?? '')
                                "
                              />
                            </div>
                          </div>
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Color
                        </div>
                        <div class="space-y-2">
                          <div class="col-span-2">
                            <div class="text-[11px] text-gray-500 mb-1">Text color</div>
                            <ColorAlphaPicker
                              :model-value="elStyleVal('ctaStyle', 'color')"
                              placeholder="#fff"
                              @update:model-value="v => updateElStyle('ctaStyle', 'color', v)"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Background</div>
                            <ColorAlphaPicker
                              :model-value="elStyleVal('ctaStyle', 'backgroundColor')"
                              placeholder="brand"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'backgroundColor', v)
                              "
                            />
                            <VBtn
                              variant="plain"
                              size="x-small"
                              class="text-gray-400 px-0! mt-1"
                              @click="updateElStyle('ctaStyle', 'backgroundColor', 'transparent')"
                              >Set transparent</VBtn
                            >
                          </div>
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Alignment
                        </div>
                        <VBtnToggle
                          :model-value="elStyleVal('ctaStyle', 'textAlign') || 'center'"
                          mandatory
                          density="compact"
                          variant="outlined"
                          divided
                          rounded="lg"
                          class="w-full"
                          @update:model-value="v => updateElStyle('ctaStyle', 'textAlign', v)"
                        >
                          <VBtn
                            v-for="a in ['left', 'center', 'right']"
                            :key="a"
                            :value="a"
                            class="flex-1"
                          >
                            <AppIcon
                              :icon="
                                a === 'left'
                                  ? 'format_align_left'
                                  : a === 'center'
                                    ? 'format_align_center'
                                    : 'format_align_right'
                              "
                              class="text-[13px]"
                            />
                          </VBtn>
                        </VBtnToggle>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Size
                        </div>
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Width</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'width')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="auto"
                              @update:model-value="v => updateElStyle('ctaStyle', 'width', v ?? '')"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Height</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'height')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="auto"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'height', v ?? '')
                              "
                            />
                          </div>
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Border
                        </div>
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Width</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'borderWidth')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'borderWidth', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Style</div>
                            <VSelect
                              :model-value="elStyleVal('ctaStyle', 'borderStyle') || 'solid'"
                              :items="BORDER_STYLE_OPTIONS"
                              item-title="label"
                              item-value="value"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'borderStyle', v ?? '')
                              "
                            />
                          </div>
                          <div class="col-span-2">
                            <div class="text-[11px] text-gray-500 mb-1">Color</div>
                            <ColorAlphaPicker
                              :model-value="elStyleVal('ctaStyle', 'borderColor')"
                              placeholder="#ffffff"
                              @update:model-value="v => updateElStyle('ctaStyle', 'borderColor', v)"
                            />
                          </div>
                          <div class="col-span-2">
                            <div class="text-[11px] text-gray-500 mb-1">Border radius</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'borderRadius')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0.75rem"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'borderRadius', v ?? '')
                              "
                            />
                          </div>
                        </div>

                        <div class="flex items-center justify-between">
                          <div
                            class="text-[10px] font-bold text-gray-400 uppercase tracking-widest"
                          >
                            Padding
                          </div>
                          <VBtn
                            variant="plain"
                            size="x-small"
                            :color="ctaPadLinked ? 'primary' : undefined"
                            @click="ctaPadLinked ? unlinkElPad('ctaStyle') : linkElPad('ctaStyle')"
                            >{{ ctaPadLinked ? 'All' : 'Individual' }}</VBtn
                          >
                        </div>
                        <VTextField
                          v-if="ctaPadLinked"
                          :model-value="elStyleVal('ctaStyle', 'padding')"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0.625rem 1.5rem"
                          @update:model-value="v => updateElStyle('ctaStyle', 'padding', v ?? '')"
                        />
                        <div v-else class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'paddingTop')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'paddingTop', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'paddingRight')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'paddingRight', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'paddingBottom')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'paddingBottom', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'paddingLeft')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'paddingLeft', v ?? '')
                              "
                            />
                          </div>
                        </div>

                        <div class="flex items-center justify-between">
                          <div
                            class="text-[10px] font-bold text-gray-400 uppercase tracking-widest"
                          >
                            Margin
                          </div>
                          <VBtn
                            variant="plain"
                            size="x-small"
                            :color="ctaMarLinked ? 'primary' : undefined"
                            @click="ctaMarLinked ? unlinkElMar('ctaStyle') : linkElMar('ctaStyle')"
                            >{{ ctaMarLinked ? 'All' : 'Individual' }}</VBtn
                          >
                        </div>
                        <VTextField
                          v-if="ctaMarLinked"
                          :model-value="elStyleVal('ctaStyle', 'margin')"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => updateElStyle('ctaStyle', 'margin', v ?? '')"
                        />
                        <div v-else class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'marginTop')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'marginTop', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'marginRight')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'marginRight', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'marginBottom')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'marginBottom', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                            <VTextField
                              :model-value="elStyleVal('ctaStyle', 'marginLeft')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('ctaStyle', 'marginLeft', v ?? '')
                              "
                            />
                          </div>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>

                  <!-- Secondary -->
                  <VExpansionPanel value="cta-secondary">
                    <VExpansionPanelTitle>
                      <div class="flex items-center justify-between flex-1 mr-2">
                        <span>Secondary</span>
                        <VSwitch
                          :model-value="p.cta2Visible ?? false"
                          density="compact"
                          color="primary"
                          inset
                          hide-details
                          @update:model-value="v => update('cta2Visible', v)"
                          @click.stop
                        />
                      </div>
                    </VExpansionPanelTitle>
                    <VExpansionPanelText>
                      <div class="space-y-3 px-4 pb-4">
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Label</div>
                            <VTextField
                              :model-value="p.cta2_label ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="Learn more"
                              @update:model-value="v => update('cta2_label', v)"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">URL</div>
                            <VTextField
                              :model-value="p.cta2_url ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="https://"
                              @update:model-value="v => update('cta2_url', v)"
                            />
                            <AddressWarning :value="p.cta2_url" kind="link" />
                          </div>
                        </div>
                        <div class="flex items-center justify-between">
                          <div class="text-[11px] text-gray-500">Open in new tab</div>
                          <VSwitch
                            :model-value="p.cta2_newTab ?? false"
                            inset
                            density="compact"
                            color="primary"
                            hide-details
                            @update:model-value="v => update('cta2_newTab', v)"
                          />
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Typography
                        </div>
                        <div class="space-y-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Font family</div>
                            <VAutocomplete
                              :model-value="elStyleVal('cta2Style', 'fontFamily')"
                              :items="FONT_OPTIONS"
                              item-title="label"
                              item-value="value"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="Inherit"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'fontFamily', v ?? '')
                              "
                            >
                              <template #item="{ item, props: iProps }">
                                <VListItem
                                  v-bind="iProps"
                                  :style="item.value ? { fontFamily: item.value } : {}"
                                />
                              </template>
                            </VAutocomplete>
                          </div>
                          <div class="grid grid-cols-2 gap-2">
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Weight</div>
                              <VSelect
                                :model-value="elStyleVal('cta2Style', 'fontWeight')"
                                :items="WEIGHT_OPTIONS"
                                item-title="label"
                                item-value="value"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="Inherit"
                                @update:model-value="
                                  v => updateElStyle('cta2Style', 'fontWeight', v ?? '')
                                "
                              />
                            </div>
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Size</div>
                              <VTextField
                                :model-value="elStyleVal('cta2Style', 'fontSize')"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="0.875rem"
                                @update:model-value="
                                  v => updateElStyle('cta2Style', 'fontSize', v ?? '')
                                "
                              />
                            </div>
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Line height</div>
                              <VTextField
                                :model-value="elStyleVal('cta2Style', 'lineHeight')"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="1.25"
                                @update:model-value="
                                  v => updateElStyle('cta2Style', 'lineHeight', v ?? '')
                                "
                              />
                            </div>
                            <div>
                              <div class="text-[11px] text-gray-500 mb-1">Letter spacing</div>
                              <VTextField
                                :model-value="elStyleVal('cta2Style', 'letterSpacing')"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="0em"
                                @update:model-value="
                                  v => updateElStyle('cta2Style', 'letterSpacing', v ?? '')
                                "
                              />
                            </div>
                          </div>
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Color
                        </div>
                        <div class="space-y-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Text color</div>
                            <ColorAlphaPicker
                              :model-value="elStyleVal('cta2Style', 'color')"
                              placeholder="#fff"
                              @update:model-value="v => updateElStyle('cta2Style', 'color', v)"
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Background</div>
                            <ColorAlphaPicker
                              :model-value="elStyleVal('cta2Style', 'backgroundColor')"
                              placeholder="transparent"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'backgroundColor', v)
                              "
                            />
                            <VBtn
                              variant="plain"
                              size="x-small"
                              class="text-gray-400 px-0! mt-1"
                              @click="updateElStyle('cta2Style', 'backgroundColor', 'transparent')"
                              >Set transparent</VBtn
                            >
                          </div>
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Alignment
                        </div>
                        <VBtnToggle
                          :model-value="elStyleVal('cta2Style', 'textAlign') || 'center'"
                          mandatory
                          density="compact"
                          variant="outlined"
                          divided
                          rounded="lg"
                          class="w-full"
                          @update:model-value="v => updateElStyle('cta2Style', 'textAlign', v)"
                        >
                          <VBtn
                            v-for="a in ['left', 'center', 'right']"
                            :key="a"
                            :value="a"
                            class="flex-1"
                          >
                            <AppIcon
                              :icon="
                                a === 'left'
                                  ? 'format_align_left'
                                  : a === 'center'
                                    ? 'format_align_center'
                                    : 'format_align_right'
                              "
                              class="text-[13px]"
                            />
                          </VBtn>
                        </VBtnToggle>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Size
                        </div>
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Width</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'width')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="auto"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'width', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Height</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'height')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="auto"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'height', v ?? '')
                              "
                            />
                          </div>
                        </div>

                        <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                          Border
                        </div>
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Width</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'borderWidth')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'borderWidth', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[11px] text-gray-500 mb-1">Style</div>
                            <VSelect
                              :model-value="elStyleVal('cta2Style', 'borderStyle') || 'solid'"
                              :items="BORDER_STYLE_OPTIONS"
                              item-title="label"
                              item-value="value"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'borderStyle', v ?? '')
                              "
                            />
                          </div>
                          <div class="col-span-2">
                            <div class="text-[11px] text-gray-500 mb-1">Color</div>
                            <ColorAlphaPicker
                              :model-value="elStyleVal('cta2Style', 'borderColor')"
                              placeholder="rgba(255,255,255,0.4)"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'borderColor', v)
                              "
                            />
                          </div>
                          <div class="col-span-2">
                            <div class="text-[11px] text-gray-500 mb-1">Border radius</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'borderRadius')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0.75rem"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'borderRadius', v ?? '')
                              "
                            />
                          </div>
                        </div>

                        <div class="flex items-center justify-between">
                          <div
                            class="text-[10px] font-bold text-gray-400 uppercase tracking-widest"
                          >
                            Padding
                          </div>
                          <VBtn
                            variant="plain"
                            size="x-small"
                            :color="cta2PadLinked ? 'primary' : undefined"
                            @click="
                              cta2PadLinked ? unlinkElPad('cta2Style') : linkElPad('cta2Style')
                            "
                            >{{ cta2PadLinked ? 'All' : 'Individual' }}</VBtn
                          >
                        </div>
                        <VTextField
                          v-if="cta2PadLinked"
                          :model-value="elStyleVal('cta2Style', 'padding')"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0.625rem 1.5rem"
                          @update:model-value="v => updateElStyle('cta2Style', 'padding', v ?? '')"
                        />
                        <div v-else class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'paddingTop')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'paddingTop', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'paddingRight')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'paddingRight', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'paddingBottom')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'paddingBottom', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'paddingLeft')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'paddingLeft', v ?? '')
                              "
                            />
                          </div>
                        </div>

                        <div class="flex items-center justify-between">
                          <div
                            class="text-[10px] font-bold text-gray-400 uppercase tracking-widest"
                          >
                            Margin
                          </div>
                          <VBtn
                            variant="plain"
                            size="x-small"
                            :color="cta2MarLinked ? 'primary' : undefined"
                            @click="
                              cta2MarLinked ? unlinkElMar('cta2Style') : linkElMar('cta2Style')
                            "
                            >{{ cta2MarLinked ? 'All' : 'Individual' }}</VBtn
                          >
                        </div>
                        <VTextField
                          v-if="cta2MarLinked"
                          :model-value="elStyleVal('cta2Style', 'margin')"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => updateElStyle('cta2Style', 'margin', v ?? '')"
                        />
                        <div v-else class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'marginTop')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'marginTop', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'marginRight')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'marginRight', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'marginBottom')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'marginBottom', v ?? '')
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                            <VTextField
                              :model-value="elStyleVal('cta2Style', 'marginLeft')"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="0px"
                              @update:model-value="
                                v => updateElStyle('cta2Style', 'marginLeft', v ?? '')
                              "
                            />
                          </div>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>
              </VExpansionPanelText>
            </VExpansionPanel>
          </VExpansionPanels>
        </VSheet>
      </VTabsWindowItem>

      <VTabsWindowItem value="container">
        <VSheet>
          <!-- ══════════════════════════════════════════════
                CONTAINER TAB
          ══════════════════════════════════════════════ -->
          <VExpansionPanels v-model="openContainerSections">
            <!-- Background -->
            <VExpansionPanel value="c-bg">
              <VExpansionPanelTitle>Background</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-4 pb-5 pt-1">
                  <!-- Type switcher -->
                  <VBtnToggle
                    :model-value="(p.bgType as string) ?? 'solid'"
                    mandatory
                    density="compact"
                    variant="outlined"
                    divided
                    rounded="lg"
                    class="w-full"
                    @update:model-value="v => setBgType(v as any)"
                  >
                    <VBtn
                      v-for="t in ['solid', 'gradient', 'image', 'video'] as const"
                      :key="t"
                      :value="t"
                      class="flex-1 capitalize"
                    >
                      {{ t.charAt(0).toUpperCase() + t.slice(1) }}
                    </VBtn>
                  </VBtnToggle>

                  <!-- ── SOLID ── -->
                  <template v-if="((p.bgType as string) ?? 'solid') === 'solid'">
                    <ColorAlphaPicker
                      :model-value="styleVal('backgroundColor')"
                      placeholder="#1e3a5f"
                      @update:model-value="v => updateStyle('backgroundColor', v)"
                    />
                    <VBtn
                      variant="plain"
                      size="x-small"
                      class="text-gray-400 px-0!"
                      @click="updateStyle('backgroundColor', 'transparent')"
                      >Set transparent</VBtn
                    >
                  </template>

                  <!-- ── GRADIENT ── -->
                  <template v-else-if="(p.bgType as string) === 'gradient'">
                    <div class="grad-preview" :style="{ background: gradientCss }" />

                    <!-- Angle -->
                    <div class="grad-angle-wrap">
                      <div class="grad-compass">
                        <template v-for="(preset, i) in ANGLE_PRESETS_GRID" :key="i">
                          <div v-if="preset === null" class="grad-compass-center">
                            <span class="grad-compass-val"
                              >{{ (p.bgGradientAngle as number) ?? 135 }}°</span
                            >
                          </div>
                          <button
                            v-else
                            class="grad-dir-btn"
                            :class="{
                              'grad-dir-btn--on': (p.bgGradientAngle ?? 135) === preset.angle,
                            }"
                            :title="`${preset.angle}°`"
                            @click="setAngle(preset.angle)"
                          >
                            <svg
                              viewBox="0 0 16 16"
                              class="grad-arrow"
                              :style="{ transform: `rotate(${preset.angle}deg)` }"
                            >
                              <path
                                d="M8 13V3M8 3L5 6.5M8 3L11 6.5"
                                stroke="currentColor"
                                stroke-width="1.6"
                                stroke-linecap="round"
                                stroke-linejoin="round"
                                fill="none"
                              />
                            </svg>
                          </button>
                        </template>
                      </div>
                      <div class="grad-angle-input-wrap">
                        <VTextField
                          :model-value="String((p.bgGradientAngle as number) ?? 135)"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          type="number"
                          @update:model-value="v => setAngle(Number(v))"
                        />
                        <span class="grad-deg-unit">°</span>
                      </div>
                    </div>

                    <!-- Color stops -->
                    <div>
                      <div class="flex items-center justify-between mb-2">
                        <div class="text-[11px] text-gray-500">Color stops</div>
                        <VBtn
                          v-if="gradientStops.length < 4"
                          variant="tonal"
                          size="x-small"
                          color="primary"
                          @click="addStop"
                          >+ Add stop</VBtn
                        >
                      </div>

                      <div class="grad-bar" :style="{ background: gradientCss }">
                        <div
                          v-for="(stop, i) in gradientStops"
                          :key="i"
                          class="grad-pip"
                          :style="{ left: stop.position + '%', backgroundColor: stop.color }"
                        />
                      </div>

                      <div class="grad-stop-list">
                        <div v-for="(stop, i) in gradientStops" :key="i" class="grad-stop-card">
                          <div class="grad-swatch">
                            <div
                              class="grad-swatch-color"
                              :style="{ backgroundColor: stop.color }"
                            />
                            <input
                              type="color"
                              :value="stop.color"
                              class="grad-swatch-picker"
                              @input="
                                setStop(i, 'color', ($event.target as HTMLInputElement).value)
                              "
                            />
                          </div>

                          <VTextField
                            :model-value="stop.color"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="grad-hex border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="#000000"
                            @update:model-value="v => setStop(i, 'color', v ?? '')"
                          />
                          <div class="grad-pos">
                            <VSlider
                              :model-value="stop.position"
                              :min="0"
                              :max="100"
                              :step="1"
                              hide-details
                              density="compact"
                              color="primary"
                              @update:model-value="v => setStop(i, 'position', Number(v))"
                            />
                            <span class="grad-pos-val">{{ stop.position }}%</span>
                          </div>
                          <VBtn
                            v-if="gradientStops.length > 2"
                            variant="plain"
                            size="x-small"
                            icon
                            @click="removeStop(i)"
                          >
                            <AppIcon icon="close" class="text-[13px]" />
                          </VBtn>
                        </div>
                      </div>
                    </div>

                    <!-- Raw CSS override -->
                    <div>
                      <VBtn
                        variant="plain"
                        size="x-small"
                        class="text-gray-500 px-0!"
                        @click="gradientRawOpen = !gradientRawOpen"
                      >
                        <span class="mr-1">{{ gradientRawOpen ? '▾' : '▸' }}</span>Raw CSS
                      </VBtn>
                      <VTextField
                        v-if="gradientRawOpen"
                        :model-value="(p.bgGradient as string) ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden mt-1"
                        placeholder="linear-gradient(135deg, #1e1b4b, #4c1d95)"
                        @update:model-value="v => update('bgGradient', v)"
                      />
                    </div>
                  </template>

                  <!-- ── VIDEO ── -->
                  <template v-else-if="(p.bgType as string) === 'video'">
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Video file</div>
                      <div v-if="p.bgVideoAssetId" class="bg-img-thumb">
                        <video
                          class="w-full h-full object-cover"
                          :src="`/media/${p.bgVideoAssetId as string}`"
                          muted
                          preload="metadata"
                        />
                        <div class="bg-img-thumb-overlay">
                          <button class="side-thumb-change" @click="bgVideoPickerOpen = true">
                            Change
                          </button>
                          <button class="side-thumb-remove" @click="update('bgVideoAssetId', '')">
                            Remove
                          </button>
                        </div>
                      </div>
                      <button v-else class="pick-img-btn" @click="bgVideoPickerOpen = true">
                        <AppIcon icon="video_library" class="text-[16px]" />
                        Choose from library
                      </button>
                      <AssetPickerDialog
                        v-model="bgVideoPickerOpen"
                        :types="['video']"
                        :current-value="(p.bgVideoAssetId as string) ?? undefined"
                        :tutorial-id="builder.tutorialId ?? undefined"
                        :block-id="block.id"
                        @select="id => update('bgVideoAssetId', id)"
                      />
                    </div>

                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">
                        Poster image (mobile fallback)
                      </div>
                      <div v-if="p.bgVideoPosterAssetId" class="bg-img-thumb">
                        <img :src="`/media/${p.bgVideoPosterAssetId as string}`" />
                        <div class="bg-img-thumb-overlay">
                          <button class="side-thumb-change" @click="bgVideoPosterPickerOpen = true">
                            Change
                          </button>
                          <button
                            class="side-thumb-remove"
                            @click="update('bgVideoPosterAssetId', undefined)"
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                      <button v-else class="pick-img-btn" @click="bgVideoPosterPickerOpen = true">
                        <AppIcon icon="photo_library" class="text-[16px]" />
                        Choose from library
                      </button>
                      <AssetPickerDialog
                        v-model="bgVideoPosterPickerOpen"
                        :types="['image']"
                        :current-value="(p.bgVideoPosterAssetId as string) ?? undefined"
                        :tutorial-id="builder.tutorialId ?? undefined"
                        :block-id="block.id"
                        @select="id => update('bgVideoPosterAssetId', id)"
                      />
                    </div>

                    <div class="space-y-3">
                      <div class="flex items-center justify-between">
                        <div class="text-[11px] text-gray-500">Autoplay</div>
                        <VSwitch
                          :model-value="(p.bgVideoAutoplay as boolean) !== false"
                          density="compact"
                          color="primary"
                          inset
                          hide-details
                          @update:model-value="v => update('bgVideoAutoplay', v)"
                        />
                      </div>
                      <div class="flex items-center justify-between">
                        <div class="text-[11px] text-gray-500">Muted</div>
                        <VSwitch
                          :model-value="(p.bgVideoMuted as boolean) !== false"
                          density="compact"
                          color="primary"
                          inset
                          hide-details
                          @update:model-value="v => update('bgVideoMuted', v)"
                        />
                      </div>
                      <div class="flex items-center justify-between">
                        <div class="text-[11px] text-gray-500">Loop</div>
                        <VSwitch
                          :model-value="(p.bgVideoLoop as boolean) !== false"
                          density="compact"
                          color="primary"
                          inset
                          hide-details
                          @update:model-value="v => update('bgVideoLoop', v)"
                        />
                      </div>
                    </div>

                    <div class="space-y-3">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Overlay color</div>
                        <ColorAlphaPicker
                          :model-value="(p.overlayColor as string) ?? ''"
                          placeholder="#000000"
                          @update:model-value="v => update('overlayColor', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Overlay opacity</div>
                        <div class="flex items-center gap-3">
                          <VSlider
                            :model-value="((p.overlayOpacity as number) ?? 0.4) * 100"
                            :min="0"
                            :max="100"
                            :step="5"
                            hide-details
                            density="compact"
                            color="primary"
                            class="flex-1"
                            @update:model-value="v => update('overlayOpacity', (v as number) / 100)"
                          />
                          <span class="text-xs font-mono text-gray-600 w-8 text-right"
                            >{{ Math.round(((p.overlayOpacity as number) ?? 0.4) * 100) }}%</span
                          >
                        </div>
                      </div>
                    </div>
                  </template>

                  <!-- ── IMAGE ── -->
                  <template v-else-if="(p.bgType as string) === 'image'">
                    <div v-if="p.bgImage" class="bg-img-thumb">
                      <img :src="p.bgImage as string" />
                      <div class="bg-img-thumb-overlay">
                        <button class="side-thumb-change" @click="bgImagePickerOpen = true">
                          Change
                        </button>
                        <button class="side-thumb-remove" @click="update('bgImage', '')">
                          Remove
                        </button>
                      </div>
                    </div>
                    <button v-else class="pick-img-btn" @click="bgImagePickerOpen = true">
                      <AppIcon icon="photo_library" class="text-[16px]" />
                      Choose from library
                    </button>

                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Or enter URL</div>
                      <VTextField
                        :model-value="(p.bgImage as string) ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="https://…"
                        @update:model-value="v => update('bgImage', v)"
                      />
                    </div>

                    <AssetPickerDialog
                      v-model="bgImagePickerOpen"
                      :types="['image']"
                      :current-value="
                        (p.bgImage as string)?.startsWith('/media/')
                          ? (p.bgImage as string).replace('/media/', '')
                          : undefined
                      "
                      :tutorial-id="builder.tutorialId ?? undefined"
                      :block-id="block.id"
                      @select="id => update('bgImage', `/media/${id}`)"
                    />

                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Image fit</div>
                      <VBtnToggle
                        :model-value="p.bgFit ?? 'cover'"
                        mandatory
                        density="compact"
                        variant="outlined"
                        divided
                        rounded="lg"
                        class="w-full"
                        @update:model-value="v => update('bgFit', v as HeroProps['bgFit'])"
                      >
                        <VBtn
                          v-for="fit in ['cover', 'contain', 'center']"
                          :key="fit"
                          :value="fit"
                          class="flex-1 capitalize"
                          >{{ fit }}</VBtn
                        >
                      </VBtnToggle>
                    </div>

                    <div class="space-y-3">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Overlay color</div>
                        <ColorAlphaPicker
                          :model-value="(p.overlayColor as string) ?? ''"
                          placeholder="#000000"
                          @update:model-value="v => update('overlayColor', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Overlay opacity</div>
                        <div class="flex items-center gap-3">
                          <VSlider
                            :model-value="((p.overlayOpacity as number) ?? 0.4) * 100"
                            :min="0"
                            :max="100"
                            :step="5"
                            hide-details
                            density="compact"
                            color="primary"
                            class="flex-1"
                            @update:model-value="v => update('overlayOpacity', (v as number) / 100)"
                          />
                          <span class="text-xs font-mono text-gray-600 w-8 text-right"
                            >{{ Math.round(((p.overlayOpacity as number) ?? 0.4) * 100) }}%</span
                          >
                        </div>
                      </div>
                    </div>

                    <div class="bg-anim-section">
                      <div class="flex items-center justify-between">
                        <div class="text-[11px] text-gray-500">Animation</div>
                        <VSwitch
                          :model-value="!!p.bgImageAnimation && p.bgImageAnimation !== 'none'"
                          density="compact"
                          color="primary"
                          inset
                          hide-details
                          @update:model-value="
                            v => update('bgImageAnimation', v ? 'ken-burns-in' : 'none')
                          "
                        />
                      </div>
                      <div
                        v-if="p.bgImageAnimation && p.bgImageAnimation !== 'none'"
                        class="bg-anim-grid"
                      >
                        <button
                          v-for="anim in BG_ANIMATIONS"
                          :key="anim.value"
                          class="bg-anim-card"
                          :class="{ 'bg-anim-card--on': p.bgImageAnimation === anim.value }"
                          @click="update('bgImageAnimation', anim.value)"
                        >
                          <span class="bg-anim-icon" v-html="anim.icon" />
                          <span class="bg-anim-name">{{ anim.label }}</span>
                          <span class="bg-anim-desc">{{ anim.desc }}</span>
                        </button>
                      </div>
                    </div>
                  </template>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Layout -->
            <VExpansionPanel value="c-layout">
              <VExpansionPanelTitle>Layout</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-4 pb-5 pt-1">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Content alignment</div>
                    <VBtnToggle
                      :model-value="p.contentAlignment ?? 'center'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      @update:model-value="
                        v => update('contentAlignment', v as HeroProps['contentAlignment'])
                      "
                    >
                      <VBtn
                        v-for="a in ['left', 'center', 'right']"
                        :key="a"
                        :value="a"
                        class="flex-1"
                      >
                        <AppIcon
                          :icon="
                            a === 'left'
                              ? 'format_align_left'
                              : a === 'center'
                                ? 'format_align_center'
                                : 'format_align_right'
                          "
                          class="text-[13px]"
                        />
                      </VBtn>
                    </VBtnToggle>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Min height</div>
                    <VTextField
                      :model-value="(p.minHeight as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="300px"
                      @update:model-value="v => update('minHeight', v)"
                    />
                  </div>

                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Width</div>
                      <VTextField
                        :model-value="styleVal('width')"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="100%"
                        @update:model-value="v => updateStyle('width', v)"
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
                        placeholder="auto"
                        @update:model-value="v => updateStyle('height', v)"
                      />
                    </div>
                  </div>

                  <!-- Border -->
                  <div class="space-y-3">
                    <div
                      class="text-[10px] font-bold text-gray-400 uppercase tracking-widest pt-1 border-t border-gray-100"
                    >
                      Border
                    </div>
                    <div class="grid grid-cols-2 gap-3">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Width</div>
                        <VTextField
                          :model-value="(p.borderWidth as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('borderWidth', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Style</div>
                        <VSelect
                          :model-value="(p.borderStyle as string) || 'solid'"
                          :items="BORDER_STYLE_OPTIONS"
                          item-title="label"
                          item-value="value"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          @update:model-value="v => update('borderStyle', v)"
                        />
                      </div>
                      <div class="col-span-2">
                        <div class="text-[11px] text-gray-500 mb-1">Color</div>
                        <ColorAlphaPicker
                          :model-value="(p.borderColor as string) ?? ''"
                          placeholder="#000000"
                          @update:model-value="v => update('borderColor', v)"
                        />
                      </div>
                      <div class="col-span-2">
                        <div class="text-[11px] text-gray-500 mb-1">Border radius</div>
                        <VTextField
                          :model-value="(p.borderRadius as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="1rem"
                          @update:model-value="v => update('borderRadius', v)"
                        />
                      </div>
                    </div>
                  </div>

                  <!-- Padding -->
                  <div class="space-y-2">
                    <div class="flex items-center justify-between">
                      <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                        Padding
                      </div>
                      <VBtn
                        variant="plain"
                        size="x-small"
                        :color="wrapPadLinked ? 'primary' : undefined"
                        @click="wrapPadLinked ? unlinkWrapPad() : linkWrapPad()"
                        >{{ wrapPadLinked ? 'All' : 'Individual' }}</VBtn
                      >
                    </div>
                    <VTextField
                      v-if="wrapPadLinked"
                      :model-value="(p.wrapperPadding as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="0px"
                      @update:model-value="v => update('wrapperPadding', v)"
                    />
                    <div v-else class="grid grid-cols-2 gap-2">
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                        <VTextField
                          :model-value="(p.wrapperPaddingTop as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperPaddingTop', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                        <VTextField
                          :model-value="(p.wrapperPaddingRight as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperPaddingRight', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                        <VTextField
                          :model-value="(p.wrapperPaddingBottom as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperPaddingBottom', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                        <VTextField
                          :model-value="(p.wrapperPaddingLeft as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperPaddingLeft', v)"
                        />
                      </div>
                    </div>
                  </div>

                  <!-- Margin -->
                  <div class="space-y-2">
                    <div class="flex items-center justify-between">
                      <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                        Margin
                      </div>
                      <VBtn
                        variant="plain"
                        size="x-small"
                        :color="wrapMarLinked ? 'primary' : undefined"
                        @click="wrapMarLinked ? unlinkWrapMar() : linkWrapMar()"
                        >{{ wrapMarLinked ? 'All' : 'Individual' }}</VBtn
                      >
                    </div>
                    <VTextField
                      v-if="wrapMarLinked"
                      :model-value="(p.wrapperMargin as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="0px"
                      @update:model-value="v => update('wrapperMargin', v)"
                    />
                    <div v-else class="grid grid-cols-2 gap-2">
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                        <VTextField
                          :model-value="(p.wrapperMarginTop as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperMarginTop', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                        <VTextField
                          :model-value="(p.wrapperMarginRight as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperMarginRight', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                        <VTextField
                          :model-value="(p.wrapperMarginBottom as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperMarginBottom', v)"
                        />
                      </div>
                      <div>
                        <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                        <VTextField
                          :model-value="(p.wrapperMarginLeft as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="0px"
                          @update:model-value="v => update('wrapperMarginLeft', v)"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Side Image -->
            <VExpansionPanel value="c-sideimage">
              <VExpansionPanelTitle>Side Image</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-4 pb-5 pt-1">
                  <div v-if="p.sideImageAssetId" class="side-thumb-wrap">
                    <img :src="`/media/${p.sideImageAssetId}`" class="side-thumb-img" />
                    <div class="side-thumb-overlay">
                      <button class="side-thumb-change" @click="assetPickerOpen = true">
                        Change
                      </button>
                      <button class="side-thumb-remove" @click="update('sideImageAssetId', '')">
                        Remove
                      </button>
                    </div>
                  </div>
                  <button v-else class="pick-img-btn" @click="assetPickerOpen = true">
                    <AppIcon icon="photo_library" class="text-[16px]" />
                    Choose from library
                  </button>

                  <AssetPickerDialog
                    v-model="assetPickerOpen"
                    :types="['image']"
                    :current-value="(p.sideImageAssetId as string) || undefined"
                    :tutorial-id="builder.tutorialId ?? undefined"
                    :block-id="block.id"
                    @select="id => update('sideImageAssetId', id)"
                  />

                  <div v-if="p.sideImageAssetId" class="space-y-4">
                    <div class="grid grid-cols-2 gap-3">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Position</div>
                        <VBtnToggle
                          :model-value="(p.sideImagePosition as string) ?? 'right'"
                          mandatory
                          density="compact"
                          variant="outlined"
                          divided
                          rounded="lg"
                          class="w-full"
                          @update:model-value="
                            v => update('sideImagePosition', v as HeroProps['sideImagePosition'])
                          "
                        >
                          <VBtn
                            v-for="pos in ['left', 'right']"
                            :key="pos"
                            :value="pos"
                            class="flex-1 capitalize"
                            >{{ pos }}</VBtn
                          >
                        </VBtnToggle>
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Width</div>
                        <VTextField
                          :model-value="(p.sideImageSize as string) ?? ''"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="45%"
                          @update:model-value="v => update('sideImageSize', v)"
                        />
                      </div>
                    </div>

                    <div class="space-y-3">
                      <div
                        class="text-[10px] font-bold text-gray-400 uppercase tracking-widest pt-1 border-t border-gray-100"
                      >
                        Content column
                      </div>
                      <div class="grid grid-cols-2 gap-3">
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Padding</div>
                          <VTextField
                            :model-value="(p.contentColPadding as string) ?? '0px'"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="0px"
                            @update:model-value="v => update('contentColPadding', v)"
                          />
                        </div>
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Margin</div>
                          <VTextField
                            :model-value="(p.contentColMargin as string) ?? '0px'"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="0px"
                            @update:model-value="v => update('contentColMargin', v)"
                          />
                        </div>
                      </div>
                    </div>

                    <div class="space-y-3">
                      <div
                        class="text-[10px] font-bold text-gray-400 uppercase tracking-widest pt-1 border-t border-gray-100"
                      >
                        Image column
                      </div>
                      <div class="grid grid-cols-2 gap-3">
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Padding</div>
                          <VTextField
                            :model-value="(p.sideImagePadding as string) ?? '0px'"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="0px"
                            @update:model-value="v => update('sideImagePadding', v)"
                          />
                        </div>
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Margin</div>
                          <VTextField
                            :model-value="(p.sideImageMargin as string) ?? '0px'"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="0px"
                            @update:model-value="v => update('sideImageMargin', v)"
                          />
                        </div>
                      </div>
                    </div>

                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Scale</div>
                      <VBtnToggle
                        :model-value="
                          ['cover', 'contain', 'auto'].includes(
                            (p.sideImageScale as string) ?? 'cover',
                          )
                            ? ((p.sideImageScale as string) ?? 'cover')
                            : ''
                        "
                        density="compact"
                        variant="outlined"
                        divided
                        rounded="lg"
                        class="w-full mb-2"
                        @update:model-value="v => v && update('sideImageScale', v)"
                      >
                        <VBtn
                          v-for="s in ['cover', 'contain', 'auto']"
                          :key="s"
                          :value="s"
                          class="flex-1 capitalize"
                          >{{ s }}</VBtn
                        >
                      </VBtnToggle>
                      <VTextField
                        v-if="
                          !['cover', 'contain', 'auto'].includes(
                            (p.sideImageScale as string) ?? 'cover',
                          )
                        "
                        :model-value="(p.sideImageScale as string) ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="e.g. 80%"
                        @update:model-value="v => update('sideImageScale', v)"
                      />
                    </div>

                    <!-- Image position -->
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Image Position</div>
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
                            ((p.sideImageObjectPosition as string) ?? 'center') === pos
                              ? 'border-blue-500 bg-blue-50 text-blue-600'
                              : 'border-gray-200 text-gray-400 hover:bg-gray-50 hover:text-gray-600'
                          "
                          :title="pos"
                          @click="update('sideImageObjectPosition', pos)"
                          v-html="posIcon(pos)"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Content Layout -->
            <VExpansionPanel value="c-flex">
              <VExpansionPanelTitle>Content Layout</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-4 pb-4">
                  <p class="text-[10px] text-gray-400">
                    Controls the flex column containing title, subtitle &amp; buttons
                  </p>

                  <div class="flex flex-col gap-1">
                    <div class="text-[11px] text-gray-500 mb-1">Justify content</div>
                    <VBtnToggle
                      :model-value="(p.contentJustifyContent as string) || 'flex-start'"
                      mandatory
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      style="flex-wrap: wrap"
                      @update:model-value="v => update('contentJustifyContent', v)"
                    >
                      <VBtn
                        v-for="j in ['flex-start', 'center', 'flex-end']"
                        :key="j"
                        :value="j"
                        density="compact"
                      >
                        {{ flexLabel(j) }}
                      </VBtn>
                    </VBtnToggle>

                    <VBtnToggle
                      :model-value="(p.contentJustifyContent as string) || 'flex-start'"
                      mandatory
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      style="flex-wrap: wrap"
                      @update:model-value="v => update('contentJustifyContent', v)"
                    >
                      <VBtn
                        v-for="j in ['space-between', 'space-around', 'space-evenly']"
                        :key="j"
                        :value="j"
                        density="compact"
                      >
                        {{ flexLabel(j) }}
                      </VBtn>
                    </VBtnToggle>
                  </div>

                  <div class="flex flex-col gap-1">
                    <div class="text-[11px] text-gray-500 mb-1">Align items</div>
                    <VBtnToggle
                      :model-value="(p.contentAlignItems as string) || 'flex-start'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      style="flex-wrap: wrap"
                      @update:model-value="v => update('contentAlignItems', v)"
                    >
                      <VBtn
                        v-for="a in ['flex-start', 'center']"
                        :key="a"
                        :value="a"
                        class="text-[9px]!"
                        style="width: 33.33%; flex: 0 0 33.33%"
                      >
                        {{ flexLabel(a) }}
                      </VBtn>
                    </VBtnToggle>

                    <VBtnToggle
                      :model-value="(p.contentAlignItems as string) || 'flex-start'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      style="flex-wrap: wrap"
                      @update:model-value="v => update('contentAlignItems', v)"
                    >
                      <VBtn
                        v-for="a in ['flex-end', 'stretch', 'baseline']"
                        :key="a"
                        :value="a"
                        class="text-[9px]!"
                        style="width: 33.33%; flex: 0 0 33.33%"
                      >
                        {{ flexLabel(a) }}
                      </VBtn>
                    </VBtnToggle>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Wrap</div>
                    <VBtnToggle
                      :model-value="(p.contentFlexWrap as string) || 'nowrap'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      @update:model-value="v => update('contentFlexWrap', v)"
                    >
                      <VBtn
                        v-for="w in ['nowrap', 'wrap', 'wrap-reverse']"
                        :key="w"
                        :value="w"
                        class="flex-1 text-[9px]!"
                        >{{ w }}</VBtn
                      >
                    </VBtnToggle>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Gap</div>
                    <VTextField
                      :model-value="(p.contentGap as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="0.75rem"
                      @update:model-value="v => update('contentGap', v)"
                    />
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>
          </VExpansionPanels>
        </VSheet>
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { HeroBlock, ElementStyle, BlockStyle } from '@/types/tutorial'
import type { HeroProps } from '@/types/blocks/hero'
import { FONT_OPTIONS, WEIGHT_OPTIONS } from '@/composables/useBlockPanel'

const BORDER_STYLE_OPTIONS = [
  { label: 'Solid', value: 'solid' },
  { label: 'Dashed', value: 'dashed' },
  { label: 'Dotted', value: 'dotted' },
  { label: 'Double', value: 'double' },
  { label: 'None', value: 'none' },
]
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'
import TitleConfigPanel from './TitleConfigPanel.vue'
import AddressWarning from './AddressWarning.vue'

const assetPickerOpen = ref(false)
const bgImagePickerOpen = ref(false)
const bgVideoPickerOpen = ref(false)
const bgVideoPosterPickerOpen = ref(false)
const gradientRawOpen = ref(false)
const tab = ref('component')

// 3×3 compass grid: top-left→bottom-right order, null = center cell
const BG_ANIMATIONS = [
  {
    value: 'ken-burns-in',
    label: 'Ken Burns In',
    desc: 'Slow zoom in',
    icon: '<svg viewBox="0 0 20 20" fill="none"><rect x="3" y="3" width="14" height="14" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="M10 10m-2 0a2 2 0 1 0 4 0a2 2 0 1 0 -4 0" fill="currentColor" opacity=".3"/><path d="M7 7l2 2M13 7l-2 2M7 13l2-2M13 13l-2-2" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>',
  },
  {
    value: 'ken-burns-out',
    label: 'Ken Burns Out',
    desc: 'Slow zoom out',
    icon: '<svg viewBox="0 0 20 20" fill="none"><rect x="3" y="3" width="14" height="14" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="M10 10m-3.5 0a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0 -7 0" fill="currentColor" opacity=".3"/><path d="M8.5 8.5l-2-2M11.5 8.5l2-2M8.5 11.5l-2 2M11.5 11.5l2 2" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>',
  },
  {
    value: 'drift',
    label: 'Drift',
    desc: 'Pan left ↔ right',
    icon: '<svg viewBox="0 0 20 20" fill="none"><rect x="3" y="3" width="14" height="14" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="M6 10h8M6 10l2-2M6 10l2 2M14 10l-2-2M14 10l-2 2" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  },
  {
    value: 'pulse',
    label: 'Pulse',
    desc: 'Gentle brightness',
    icon: '<svg viewBox="0 0 20 20" fill="none"><rect x="3" y="3" width="14" height="14" rx="2" stroke="currentColor" stroke-width="1.4"/><circle cx="10" cy="10" r="3" fill="currentColor" opacity=".25"/><circle cx="10" cy="10" r="5.5" stroke="currentColor" stroke-width="1.2" opacity=".4" stroke-dasharray="2 2"/></svg>',
  },
] as const

const ANGLE_PRESETS_GRID: Array<{ angle: number } | null> = [
  { angle: 315 },
  { angle: 0 },
  { angle: 45 },
  { angle: 270 },
  null,
  { angle: 90 },
  { angle: 225 },
  { angle: 180 },
  { angle: 135 },
]

const props = defineProps<{ block: HeroBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as HeroProps)

// Button labels for the flexbox options (justify-content / align-items)
const FLEX_LABELS: Record<string, string> = {
  'flex-start': 'start',
  'flex-end': 'end',
  'space-between': 'between',
  'space-around': 'around',
  'space-evenly': 'evenly',
}
const flexLabel = (v: string) => FLEX_LABELS[v] ?? v

function update(key: keyof HeroProps, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

// ── Background type ────────────────────────────────────────────────────────
function setBgType(type: 'solid' | 'gradient' | 'image' | 'video') {
  update('bgType', type)
  if (type === 'gradient') {
    const pp = p.value as Record<string, any>
    const stops =
      (pp.bgGradientStops as Array<{ color: string; position: number }> | undefined) ??
      DEFAULT_STOPS
    const angle = (pp.bgGradientAngle as number) ?? 135
    if (!pp.bgGradientStops) update('bgGradientStops', stops)
    rebuildGradient(stops, angle)
  }
}

// ── Gradient builder ───────────────────────────────────────────────────────
const DEFAULT_STOPS = [
  { color: '#1e1b4b', position: 0 },
  { color: '#4c1d95', position: 100 },
]

const gradientStops = computed(
  () =>
    (p.value.bgGradientStops as Array<{ color: string; position: number }> | undefined) ??
    DEFAULT_STOPS,
)

function setStop(index: number, key: 'color' | 'position', value: string | number) {
  const stops = gradientStops.value.map((s, i) => (i === index ? { ...s, [key]: value } : { ...s }))
  update('bgGradientStops', stops)
  rebuildGradient(stops, (p.value.bgGradientAngle as number) ?? 135)
}

function addStop() {
  const stops = gradientStops.value
  if (stops.length >= 4) return
  const mid = Math.round((stops[stops.length - 2].position + stops[stops.length - 1].position) / 2)
  const newStops = [
    ...stops.slice(0, -1),
    { color: '#ffffff', position: mid },
    stops[stops.length - 1],
  ]
  update('bgGradientStops', newStops)
  rebuildGradient(newStops, (p.value.bgGradientAngle as number) ?? 135)
}

function removeStop(index: number) {
  const stops = gradientStops.value
  if (stops.length <= 2) return
  const newStops = stops.filter((_, i) => i !== index)
  update('bgGradientStops', newStops)
  rebuildGradient(newStops, (p.value.bgGradientAngle as number) ?? 135)
}

function setAngle(angle: number) {
  update('bgGradientAngle', angle)
  rebuildGradient(gradientStops.value, angle)
}

function rebuildGradient(stops: Array<{ color: string; position: number }>, angle: number) {
  const stopStr = stops.map(s => `${s.color} ${s.position}%`).join(', ')
  update('bgGradient', `linear-gradient(${angle}deg, ${stopStr})`)
}

const gradientCss = computed(() => {
  const pp = p.value as Record<string, any>
  const stops =
    (pp.bgGradientStops as Array<{ color: string; position: number }> | undefined) ?? DEFAULT_STOPS
  const angle = (pp.bgGradientAngle as number) ?? 135
  return `linear-gradient(${angle}deg, ${stops.map((s: any) => `${s.color} ${s.position}%`).join(', ')})`
})

function styleVal(key: keyof BlockStyle): string {
  return (props.block.style?.[key] as string) ?? ''
}
function updateStyle(key: keyof BlockStyle, value: string) {
  builder.updateStyle(props.block.id, key, value)
}
function elStyleVal(el: keyof HeroProps, key: keyof ElementStyle): string {
  const s = p.value[el] as ElementStyle | undefined
  return (s?.[key] as string) ?? ''
}
function updateElStyle(el: keyof HeroProps, key: keyof ElementStyle, value: string) {
  const current = (p.value[el] as ElementStyle) ?? {}
  update(el, { ...current, [key]: value })
}

// ── Wrapper padding / margin ───────────────────────────────────────────────
// Derived from props so state persists across drawer open/close
const wrapPadLinked = computed(
  () =>
    !(
      p.value.wrapperPaddingTop ||
      p.value.wrapperPaddingRight ||
      p.value.wrapperPaddingBottom ||
      p.value.wrapperPaddingLeft
    ),
)
const wrapMarLinked = computed(
  () =>
    !(
      p.value.wrapperMarginTop ||
      p.value.wrapperMarginRight ||
      p.value.wrapperMarginBottom ||
      p.value.wrapperMarginLeft
    ),
)

function unlinkWrapPad() {
  const v = (p.value.wrapperPadding as string) || ''
  update('wrapperPaddingTop', v)
  update('wrapperPaddingRight', v)
  update('wrapperPaddingBottom', v)
  update('wrapperPaddingLeft', v)
  update('wrapperPadding', '')
}
function linkWrapPad() {
  const v = (p.value.wrapperPaddingTop as string) || (p.value.wrapperPadding as string) || ''
  update('wrapperPaddingTop', '')
  update('wrapperPaddingRight', '')
  update('wrapperPaddingBottom', '')
  update('wrapperPaddingLeft', '')
  update('wrapperPadding', v)
}
function unlinkWrapMar() {
  const v = (p.value.wrapperMargin as string) || ''
  update('wrapperMarginTop', v)
  update('wrapperMarginRight', v)
  update('wrapperMarginBottom', v)
  update('wrapperMarginLeft', v)
  update('wrapperMargin', '')
}
function linkWrapMar() {
  const v = (p.value.wrapperMarginTop as string) || (p.value.wrapperMargin as string) || ''
  update('wrapperMarginTop', '')
  update('wrapperMarginRight', '')
  update('wrapperMarginBottom', '')
  update('wrapperMarginLeft', '')
  update('wrapperMargin', v)
}

// ── Per-element linked spacing ─────────────────────────────────────────────
// All derived from props so they persist across drawer open/close
function elPadLinked(el: keyof HeroProps) {
  const s = p.value[el] as Record<string, string> | undefined
  return !(s?.paddingTop || s?.paddingRight || s?.paddingBottom || s?.paddingLeft)
}
function elMarLinked(el: keyof HeroProps) {
  const s = p.value[el] as Record<string, string> | undefined
  return !(s?.marginTop || s?.marginRight || s?.marginBottom || s?.marginLeft)
}

const ctaPadLinked = computed(() => elPadLinked('ctaStyle'))
const ctaMarLinked = computed(() => elMarLinked('ctaStyle'))
const cta2PadLinked = computed(() => elPadLinked('cta2Style'))
const cta2MarLinked = computed(() => elMarLinked('cta2Style'))

function unlinkElPad(el: keyof HeroProps) {
  const v = elStyleVal(el, 'padding')
  if (v) {
    updateElStyle(el, 'paddingTop', v)
    updateElStyle(el, 'paddingRight', v)
    updateElStyle(el, 'paddingBottom', v)
    updateElStyle(el, 'paddingLeft', v)
  }
  updateElStyle(el, 'padding', '')
}
function linkElPad(el: keyof HeroProps) {
  const v = elStyleVal(el, 'paddingTop') || elStyleVal(el, 'padding')
  updateElStyle(el, 'paddingTop', '')
  updateElStyle(el, 'paddingRight', '')
  updateElStyle(el, 'paddingBottom', '')
  updateElStyle(el, 'paddingLeft', '')
  updateElStyle(el, 'padding', v)
}
function unlinkElMar(el: keyof HeroProps) {
  const v = elStyleVal(el, 'margin')
  if (v) {
    updateElStyle(el, 'marginTop', v)
    updateElStyle(el, 'marginRight', v)
    updateElStyle(el, 'marginBottom', v)
    updateElStyle(el, 'marginLeft', v)
  }
  updateElStyle(el, 'margin', '')
}
function linkElMar(el: keyof HeroProps) {
  const v = elStyleVal(el, 'marginTop') || elStyleVal(el, 'margin')
  updateElStyle(el, 'marginTop', '')
  updateElStyle(el, 'marginRight', '')
  updateElStyle(el, 'marginBottom', '')
  updateElStyle(el, 'marginLeft', '')
  updateElStyle(el, 'margin', v)
}

// ── Accordion default open (single-open per tab) ───────────────────────────
const openSections = ref<string | undefined>('badge')
const openCtaSections = ref<string | undefined>(undefined)
const openContainerSections = ref<string | undefined>('c-bg')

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

<style scoped>
.sid-input {
  width: 100%;
  padding: 0.375rem 0.625rem;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  font-size: 0.75rem;
  outline: none;
  transition: border-color 0.15s;
  background: white;
}
.sid-input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px #dbeafe;
}
.field-label {
  display: block;
  font-size: 0.75rem;
  color: #4b5563;
  margin-bottom: 0.25rem;
}
.hint-label {
  font-size: 0.625rem;
  color: #9ca3af;
  margin-top: 0.25rem;
}
.quick-btn {
  font-size: 0.625rem;
  font-weight: 600;
  padding: 0.125rem 0.5rem;
  border-radius: var(--chip-radius);
  background: #f3f4f6;
  color: #374151;
  border: 1px solid #e5e7eb;
  cursor: pointer;
  transition: background 0.12s;
}
.quick-btn:hover {
  background: #e5e7eb;
}
.section-label {
  font-size: 0.625rem;
  font-weight: 700;
  color: #9ca3af;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.sub-label {
  font-size: 0.625rem;
  font-weight: 700;
  color: #9ca3af;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.corner-label {
  display: block;
  font-size: 0.625rem;
  color: #6b7280;
  margin-bottom: 0.125rem;
}
.linked-btn {
  font-size: 0.625rem;
  padding: 0.125rem 0.375rem;
  border-radius: var(--chip-radius);
  transition: colors 0.15s;
  cursor: pointer;
  border: none;
}
.linked-btn--on {
  background: #dbeafe;
  color: #2563eb;
}
.linked-btn--off {
  background: #f3f4f6;
  color: #6b7280;
}

/* Background type switcher */
.bg-pill-group {
  display: flex;
  background: #f3f4f6;
  border-radius: var(--brand-radius);
  padding: 2px;
  gap: 1px;
}
.bg-pill {
  flex: 1;
  padding: 5px 0;
  border: none;
  border-radius: var(--brand-radius);
  font-size: 11px;
  font-weight: 500;
  color: #6b7280;
  cursor: pointer;
  background: transparent;
  transition: all 0.12s;
}
.bg-pill:hover {
  color: #374151;
  background: #e9eaec;
}
.bg-pill--on {
  background: #fff;
  color: #1d4ed8;
  font-weight: 700;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

/* Gradient preview bar */
.grad-preview {
  width: 100%;
  height: 44px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  flex-shrink: 0;
}

/* Angle row */
.grad-angle-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Compass grid */
.grad-compass {
  display: grid;
  grid-template-columns: repeat(3, 26px);
  gap: 2px;
  background: #f1f5f9;
  border-radius: var(--brand-radius);
  padding: 2px;
  flex-shrink: 0;
}
.grad-dir-btn {
  width: 26px;
  height: 26px;
  border: none;
  border-radius: var(--brand-radius);
  background: transparent;
  cursor: pointer;
  color: #94a3b8;
  transition: all 0.1s;
  display: flex;
  align-items: center;
  justify-content: center;
}
.grad-dir-btn:hover {
  background: #e2e8f0;
  color: #374151;
}
.grad-dir-btn--on {
  background: #fff;
  color: #2563eb;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12);
}
.grad-arrow {
  width: 13px;
  height: 13px;
}
.grad-compass-center {
  width: 26px;
  height: 26px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.grad-compass-val {
  font-size: 8px;
  font-weight: 600;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
  line-height: 1;
}

/* Numeric input */
.grad-angle-input-wrap {
  position: relative;
  flex: 1;
  min-width: 0;
}
.grad-angle-input-wrap .sid-input {
  padding-right: 14px;
  width: 100%;
  font-size: 11px;
}
.grad-deg-unit {
  position: absolute;
  right: 5px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 10px;
  color: #9ca3af;
  pointer-events: none;
}

/* Gradient preview bar */
.grad-bar {
  width: 100%;
  height: 16px;
  border-radius: var(--brand-radius);
  position: relative;
  margin-bottom: 8px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.06);
}
.grad-pip {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.2);
  pointer-events: none;
}

/* Stop list */
.grad-stop-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.grad-stop-card {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: var(--brand-radius);
  padding: 5px 7px;
}

/* Swatch */
.grad-swatch {
  position: relative;
  width: 22px;
  height: 22px;
  border-radius: var(--brand-radius);
  border: 2px solid #e2e8f0;
  flex-shrink: 0;
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.12s;
}
.grad-swatch:hover {
  border-color: #93c5fd;
}
.grad-swatch-color {
  width: 100%;
  height: 100%;
}
.grad-swatch-picker {
  position: absolute;
  inset: -4px;
  width: calc(100% + 8px);
  height: calc(100% + 8px);
  opacity: 0;
  cursor: pointer;
}

/* Hex input */
.grad-hex {
  width: 74px;
  flex-shrink: 0;
  padding: 3px 6px;
  border-radius: var(--brand-radius);
  border: 1px solid #e2e8f0;
  background: #fff;
  font-size: 11px;
  font-family: var(--font-mono);
  outline: none;
  transition: border-color 0.15s;
}
.grad-hex:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px #dbeafe;
}

/* Position slider + value */
.grad-pos {
  display: flex;
  align-items: center;
  gap: 5px;
  flex: 1;
  min-width: 0;
}
.grad-slider {
  flex: 1;
  -webkit-appearance: none;
  appearance: none;
  height: 3px;
  border-radius: 2px;
  background: #e2e8f0;
  outline: none;
  cursor: pointer;
}
.grad-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px #3b82f6;
  cursor: pointer;
}
.grad-slider::-moz-range-thumb {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2px solid #fff;
  cursor: pointer;
}
.grad-pos-val {
  width: 30px;
  text-align: right;
  flex-shrink: 0;
  font-size: 10px;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

/* Remove stop */
.grad-remove {
  background: none;
  border: none;
  cursor: pointer;
  flex-shrink: 0;
  color: #cbd5e1;
  padding: 2px;
  display: flex;
  align-items: center;
  transition: color 0.1s;
}
.grad-remove:hover {
  color: #ef4444;
}

/* Add stop */
.grad-add-stop {
  font-size: 10px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: var(--brand-radius);
  border: 1px solid #bfdbfe;
  background: #eff6ff;
  color: #2563eb;
  cursor: pointer;
  transition: all 0.12s;
}
.grad-add-stop:hover {
  background: #dbeafe;
}

/* Background image animation */
.bg-anim-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 10px;
  border-radius: var(--brand-radius);
  background: #f8fafc;
  border: 1px solid #f1f5f9;
}
.bg-anim-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}
.bg-anim-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: 8px 10px;
  border-radius: var(--brand-radius);
  cursor: pointer;
  border: 1.5px solid #e2e8f0;
  background: #fff;
  text-align: left;
  transition: all 0.15s;
}
.bg-anim-card:hover {
  border-color: #93c5fd;
  background: #f0f9ff;
}
.bg-anim-card--on {
  border-color: #3b82f6;
  background: #eff6ff;
}
.bg-anim-icon {
  color: #64748b;
  display: block;
  width: 20px;
  height: 20px;
  margin-bottom: 2px;
}
.bg-anim-card--on .bg-anim-icon {
  color: #2563eb;
}
.bg-anim-name {
  font-size: 11px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.2;
}
.bg-anim-card--on .bg-anim-name {
  color: #1d4ed8;
}
.bg-anim-desc {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.2;
}

/* Raw CSS */
.grad-raw-wrap {
  border-top: 1px solid #f3f4f6;
  padding-top: 8px;
}
.grad-raw-toggle {
  display: flex;
  align-items: center;
  gap: 4px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 10px;
  color: #9ca3af;
  transition: color 0.1s;
  padding: 0;
}
.grad-raw-toggle:hover {
  color: #6b7280;
}
.grad-raw-chevron {
  font-size: 9px;
}

/* Background image thumbnail */
.bg-img-thumb {
  position: relative;
  width: 100%;
  aspect-ratio: 16/9;
  border-radius: var(--brand-radius);
  overflow: hidden;
  background: #111827;
}
.bg-img-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.bg-img-thumb-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  transition: background 0.15s;
}
.bg-img-thumb:hover .bg-img-thumb-overlay {
  background: rgba(0, 0, 0, 0.5);
}
.bg-img-thumb:hover .side-thumb-change,
.bg-img-thumb:hover .side-thumb-remove {
  opacity: 1;
  transform: translateY(0);
}

/* Side image — empty state button */
.pick-img-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px;
  border-radius: var(--brand-radius);
  border: 1.5px dashed #d1d5db;
  background: #f9fafb;
  font-size: 12px;
  font-weight: 500;
  color: #6b7280;
  cursor: pointer;
  transition: all 0.15s;
}
.pick-img-btn:hover {
  border-color: #93c5fd;
  color: #3b82f6;
  background: #eff6ff;
}

/* Side image thumbnail */
.side-thumb-wrap {
  position: relative;
  width: 100%;
  aspect-ratio: 16/9;
  border-radius: var(--brand-radius);
  overflow: hidden;
  background: #111827;
  margin-bottom: 0.5rem;
}
.side-thumb-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.side-thumb-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  transition: background 0.15s;
}
.side-thumb-wrap:hover .side-thumb-overlay {
  background: rgba(0, 0, 0, 0.5);
}
.side-thumb-change,
.side-thumb-remove {
  opacity: 0;
  transform: translateY(4px);
  transition:
    opacity 0.15s,
    transform 0.15s;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: var(--brand-radius);
  cursor: pointer;
  border: none;
}
.side-thumb-wrap:hover .side-thumb-change,
.side-thumb-wrap:hover .side-thumb-remove {
  opacity: 1;
  transform: translateY(0);
}
.side-thumb-change {
  background: #3b82f6;
  color: white;
}
.side-thumb-change:hover {
  background: #2563eb;
}
.side-thumb-remove {
  background: rgba(255, 255, 255, 0.15);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.25);
}
.side-thumb-remove:hover {
  background: #ef4444;
  border-color: #ef4444;
}

/* Compact PrimeVue overrides for the narrow panel */
:deep(.panel-tabs .p-tabs-nav) {
  padding: 0;
}
:deep(.panel-tabs .p-tab) {
  padding: 0.5rem 0.75rem;
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
:deep(.panel-tabs .p-tabpanels) {
  padding: 0;
}

:deep(.panel-select .p-select-label) {
  font-size: 0.75rem;
  padding: 0.35rem 0.5rem;
}
:deep(.panel-select .p-select) {
  border-radius: var(--brand-radius);
}
:deep(.panel-select) {
  font-size: 0.75rem;
}
</style>
