/** The site's theme as settings-svc stores it (the fields the app reads). */
export interface ThemeConfig {
  /** The brand colour in light mode, #rrggbb. */
  brand_primary: string
  /** The brand colour in dark mode, only if an admin chose one; else it is derived. */
  brand_primary_dark?: string
  /** A CSS font-family value, one of SITE_FONTS (utils/brandTheme.ts). */
  font_family: string
  /** A CSS length, one of RADII: "6px". */
  border_radius: string
}
