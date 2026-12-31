# Test cases: blocks

Cases for PRD section 6.6 (BLK-1): each block type can be added, set up, saved and read. Behaviour that belongs to one requirement is in that requirement's file: quizzes and polls in [learning.md](learning.md), video and files in [media.md](media.md), live data in [live-data.md](live-data.md), frames in [platform.md](platform.md). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

Every case below follows the same steps, with the block-specific settings named in the case:

1. As the seed author, in a draft, click the block in the palette, open its settings with Edit block, and fill in the ones named.
2. Save, and reload the builder.
3. Submit, approve and publish it (or push it live), then open it as a signed-out reader, on a computer and at 360 px.

**Expected, unless the case says otherwise:** step 2 saves (`200`) and the block is still there after the reload, with its settings; step 3 shows the block with that content, and the reader page has no console errors.

## BLK-1 Content blocks

### TC-BLK-01 Text and layout blocks

*Proves* BLK-1 · *Run* auto, J-4 · *As* author, anonymous · *Today* pass

- Hero: title, subtitle, a background image.
- Section heading and heading: text and level.
- Paragraph: two paragraphs of formatted text with a link.
- Callout: each callout kind, with text. Note: text.
- Table: 3 columns and 4 rows, with a header row.
- Button: a label and a link to another tutorial.

**Expected:** As above. The button opens its link; headings keep their levels in the page's structure.

### TC-BLK-02 Media and file blocks

*Proves* BLK-1, MED-1, MED-4, MED-5 · *Run* auto, J-4 · *As* author, anonymous · *Today* pass

- Image: the seed PNG, with alt text and a caption.
- Video: the seed MP4 once ready; then a YouTube embed address (`youtube.com/embed/…`).
- PDF viewer: the seed PDF. Download: the seed PDF with a label.

**Expected:** As above. The details of each are in [media.md](media.md).

### TC-BLK-03 Carousel

*Proves* BLK-1 · *Run* auto, J-4 · *As* author · *Today* pass since PR #60

- Carousel: three images.

**Expected:** As above.

## BLK-1 Technical blocks

### TC-BLK-04 Code, maths, diagrams, serial monitor and HTML embed

*Proves* BLK-1 · *Run* auto, J-4 · *As* author, anonymous · *Today* pass

- Code block: a Python snippet with the language set.
- Maths: a formula such as a fraction with a square root.
- Diagram: a small flowchart in Mermaid.
- Serial monitor: its default settings.
- HTML embed: HTML, CSS and a script that writes text into its own page.

**Expected:** As above. The code is highlighted for its language; the formula and the diagram are drawn, not shown as source; the embed's script runs inside its frame (its limits are TC-PLT-02).

### TC-BLK-05 Annotated code

*Proves* BLK-1 · *Run* auto, J-4 · *As* author · *Today* pass since PR #60

- Annotated code: a snippet with two notes on lines.

**Expected:** As above. The notes stand beside the code on a computer and under it on a phone, where the code has the whole width.

## BLK-1 Interactive blocks

### TC-BLK-06 Quiz, poll, tabs, accordion, timeline and procedure

*Proves* BLK-1 · *Run* auto, J-4 · *As* author, anonymous · *Today* pass

- Quiz: a question with one right answer and one with two ("Multi"), a pass mark.
- Button: one that downloads a file from the library, one that scrolls to the quiz.
- Poll: a question and three options.
- Tabs: three tabs with text. Accordion: three sections.
- Timeline: four dated events.
- Step-by-step procedure: five steps.

**Expected:** As above. Tabs switch, accordion sections open and close, and each works with the keyboard. A block hidden inside a tab or a section stays in the builder, marked, and isn't shown in the preview or to readers. The question with two right answers says "Choose all that apply" and is right only with both and no other. The buttons save the file and go to the quiz. The learner's side of quizzes, polls and procedures is in [learning.md](learning.md).

### TC-BLK-07 Flashcard deck, image hotspot and comparison table

*Proves* BLK-1 · *Run* auto, J-4 · *As* author · *Today* pass since PR #60

- Flashcard deck: three cards. Image hotspot: an image with two hotspots, one near its edge. Comparison table: two columns and three rows.

**Expected:** As above, one block at a time. A hotspot's card opens with the mouse, a tap and the keyboard, stays within the picture's sides, and closes with Escape.

## BLK-1 Live data and simulations

### TC-BLK-08 Live-data blocks

*Proves* BLK-1, LIVE-2 · *Run* auto, J-14 · *As* author, anonymous · *Today* pass, with FLOW-6

- MQTT chart, value, gauge and sensor feed: the test broker, the test topic and, for JSON messages, the key.

**Expected:** As above. Readers see "Waiting for data…" until a value arrives, then the value. The details are in [live-data.md](live-data.md).

### TC-BLK-09 Simulation blocks

*Proves* BLK-1, PLT-2 · *Run* auto, J-4 · *As* author, anonymous · *Today* fail to add one in the builder (TPF-12); the rest passes

- Electronics, physics, embedded, signal, weather and control simulations: an `https` address on another site for each (for example a Falstad, Wokwi or PhET page).

**Expected:** As above. Each frame shows the other site's simulation. Only sites on the admin's list of simulation sites (Settings, Simulation sites) are accepted: the builder warns as the address is typed, and saving answers 422 for any other site, for an `http` address and for TechLearn's own (Security SD-7).

## BLK-1 Older tutorials

### TC-BLK-10 A tutorial saved by an older version still opens

*Proves* BLK-1 · *Run* auto, frontend unit tests and J-4 · *As* author, anonymous · *Today* fail for readers (TPF-7); pass in the builder

1. Load a page tree saved at each older `schema_version` (fixtures for `utils/blockMigrations.ts`) into the seed.
2. Open it in the builder and as a reader; save it from the builder.

**Expected:** Both open with every block shown. After saving, the page tree is at the current schema version (1.8) and still reads the same.
