### Changed

- The settings of a heading, section heading and paragraph no longer offer what never worked: animations, "Position" and "Z-index" (the hero's title and subtitle lose the last two as well), and a free-text role. A paragraph has no ARIA label, as screen readers read its text.
- "Video" is gone from the background of a block's container. Nothing ever played it. Section headings and the hero keep theirs.

### Fixed

- A heading, section heading and paragraph follow their sizes for tablet and mobile, "Hide on Desktop", "Hide on Tablet" and "Hide on Mobile", and their other text and layout settings. A heading has its ARIA label.
- Opacity in the text settings works: 50% was shown as 100%.
- A block's background colour shows on every kind of block, in the builder as well. Before, 22 kinds ignored it. The overlay over a background picture shows, and "Remove" takes the picture away.
