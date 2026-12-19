export interface ThemeConfig {
  brand_primary:    string
  brand_secondary:  string
  brand_accent:     string
  background:       string
  surface:          string
  text_primary:     string
  text_secondary:   string
  font_family:      string
  font_key:         string   // geist | inter-tight | source-serif | jetbrains-mono
  border_radius:    string   // css value e.g. "6px"
  border_radius_px: number   // numeric for slider / quick-pick
  hero_bg:          string
  code_theme:       string
}
