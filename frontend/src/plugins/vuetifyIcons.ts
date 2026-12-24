// The icons Vuetify's own components draw (a select's arrow, a chip's cross, an
// alert's sign) and those named in their icon props, from Material Symbols like
// every other icon (design brief 3.7), so there is no icon font to download.

import { h, type FunctionalComponent } from 'vue'
import type { IconAliases, IconProps, IconSet } from 'vuetify'
import AppIcon from '@/components/AppIcon.vue'

export const aliases: IconAliases = {
  collapse: 'keyboard_arrow_up',
  complete: 'check',
  cancel: 'cancel',
  close: 'close',
  delete: 'cancel',
  clear: 'cancel',
  success: 'check_circle',
  info: 'info',
  warning: 'warning',
  error: 'error',
  prev: 'chevron_left',
  next: 'chevron_right',
  checkboxOn: 'check_box',
  checkboxOff: 'check_box_outline_blank',
  checkboxIndeterminate: 'indeterminate_check_box',
  delimiter: 'circle',
  sortAsc: 'arrow_upward',
  sortDesc: 'arrow_downward',
  expand: 'keyboard_arrow_down',
  menu: 'menu',
  subgroup: 'arrow_drop_down',
  dropdown: 'arrow_drop_down',
  radioOn: 'radio_button_checked',
  radioOff: 'radio_button_unchecked',
  edit: 'edit',
  ratingEmpty: 'star_outline',
  ratingFull: 'star',
  ratingHalf: 'star_half',
  loading: 'progress_activity',
  first: 'first_page',
  last: 'last_page',
  unfold: 'unfold_more',
  file: 'attach_file',
  plus: 'add',
  minus: 'remove',
  calendar: 'calendar_today',
  clock: 'schedule',
  treeviewCollapse: 'arrow_drop_down',
  treeviewExpand: 'arrow_right',
  tableGroupCollapse: 'keyboard_arrow_down',
  tableGroupExpand: 'chevron_right',
  eyeDropper: 'colorize',
  upload: 'cloud_upload',
  color: 'palette',
  command: 'keyboard_command_key',
  ctrl: 'keyboard_control_key',
  space: 'space_bar',
  shift: 'shift',
  alt: 'keyboard_option_key',
  enter: 'keyboard_return',
  arrowup: 'arrow_upward',
  arrowdown: 'arrow_downward',
  arrowleft: 'arrow_back',
  arrowright: 'arrow_forward',
  backspace: 'backspace',
  play: 'play_arrow',
  pause: 'pause',
  fullscreen: 'fullscreen',
  fullscreenExit: 'fullscreen_exit',
  volumeHigh: 'volume_up',
  volumeMedium: 'volume_down',
  volumeLow: 'volume_mute',
  volumeOff: 'volume_off',
  search: 'search',
  eye: 'visibility',
  eyeOff: 'visibility_off',
}

// Vuetify gives the icon's size, colour, role and click as attributes
const SymbolIcon: FunctionalComponent<IconProps> = (props, { attrs }) =>
  h(props.tag, attrs, [h(AppIcon, { icon: String(props.icon) })])
SymbolIcon.props = ['icon', 'tag']
SymbolIcon.inheritAttrs = false

/** Icons by their Material Symbols names, as AppIcon takes them. */
export const symbols: IconSet = { component: SymbolIcon }
