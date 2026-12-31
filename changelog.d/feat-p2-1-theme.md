### Upgrade

- The site's theme may look different after the update, because settings that had no effect now have one. If an admin once chose a corner radius or a site font on the Theme page, the site takes it. `Inter` and `8px`, which every site had stored without anyone choosing them, are read as the defaults (Geist and 6 px). A page background, surface, text or hero colour set under *Settings* is no longer used.

### Added

- The Theme page measures a brand colour's contrast as you choose it. One that is too light to read can't be saved, and the page offers the nearest shade of the same colour that can. The server checks the same. (DES-1)
- The Theme page shows the brand colour that dark mode will use, made from the light one, and an admin can choose another. The site itself has no dark mode yet.
- A *Navy* preset: the default colour of new sites.

### Changed

- The corner radius and the site font chosen on the Theme page now apply to the whole site: cards, buttons, fields, panels, the builder, the admin pages and the sign-in pages. The radius is one of 0, 3, 6, 10, 16 and 24 px; the font is Geist, Inter, IBM Plex Sans, Source Sans 3 or Public Sans. (DES-2)
- Buttons, cards, fields and chips made with Vuetify have the site's shape and colours instead of Vuetify's pills and purple, and charts take their colours and type from the theme. (DES-3)
- The theme is set in one place: the *Theme* tab of *Settings* is now *Site*, and links to the Theme page.

### Fixed

- A tutorial's button with *pill* or another corner choice has the corners the author chose.
- Small text that was too pale to read, such as the search box's placeholder, is darker. (DES-1)
