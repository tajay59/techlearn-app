# Planned Tutorial Platform Components

Proposed additions for dynamic, interactive, visual tutorials targeting Electronics and Computer Science.

---

## High Impact — Core Learning

### 1. Flashcard Deck
Flip-card Q&A with progress tracking. Front = question, back = answer. Keyboard navigable.
Great for terminology, component definitions, pin functions.

### 2. Step-by-Step Procedure
Numbered steps with completion checkboxes. Each step can have a title, description, warning callout, and optional image. State persists per-user.
Perfect for lab procedures, soldering steps, wiring guides.

### 3. Interactive Diagram / Image Hotspot
An image with clickable hotspot pins that pop up labels/descriptions. Author places pins on an image at x/y coordinates.
Essential for PCB diagrams, chip pinouts, circuit photos.

### 4. Code Playground (embedded REPL)
Embedded iframe to a sandboxed runner (e.g. Pyodide for Python, or a custom JS sandbox). Author pre-fills starter code, student edits and runs.
Direct upgrade from the static code block.

### 5. Schematic / Circuit Embed
Embed a KiCad, Falstad, or Wokwi circuit URL in a sandboxed iframe with a title and description wrapper. Wokwi supports live simulation.

---

## Interactive Assessment

### 6. Fill-in-the-Blank (Cloze)
Paragraph text with `___` gaps replaced by input fields. On submit, checks answers with optional tolerance for numbers (e.g. resistance values).
Complements the quiz block.

### 7. Matching / Drag-and-Drop
Two columns — drag items from the right to match definitions on the left.
Great for matching components to symbols, terms to definitions.

### 8. Truth Table Builder
Author defines input columns + expected output. Student fills in output cells. Auto-grades.
Directly relevant to logic gates, Boolean algebra.

---

## Visual / Data

### 9. Comparison Table / Spec Sheet
Side-by-side comparison of components (e.g. ATmega328 vs ESP32). Author-defined rows and columns with highlight on best/worst values.
More visual than the raw table block.

### 10. Waveform Viewer
Static or animated waveform display (PWM, clock, I²C, SPI signals). Author defines signal names and high/low timing. Rendered via canvas or SVG — no library needed.

### 11. Pin Diagram
A standardised component showing a chip/module with labelled pins on each side. Author fills in pin names, functions, and voltage levels.
Purpose-built for IC datasheets.

### 12. Colour-coded Syntax Annotation
Like the code block but with inline callout bubbles pointing at specific lines. Different from highlight lines — it is fully annotated with descriptions per line.

---

## Simulation / Live Data

### 13. Serial Monitor Simulator
A fake terminal that replays a pre-recorded serial output sequence. Student can see what `Serial.print()` would output.
Pairs with code blocks.

### 14. Component Datasheet Card
Structured display: component name, package, key specs (Vcc, Imax, frequency), pinout summary, and a link to the full datasheet. Standardised layout across tutorials.

### 15. Logic Gate Simulator
Drag-and-drop AND/OR/NOT/NAND/NOR/XOR gates, connect inputs/outputs, toggle input switches, see output light up. Self-contained, no iframe needed.

---

## Engagement

### 16. Progress Checkpoint
A visual milestone marker mid-tutorial — "You've completed the theory section. Ready to build?" with a confirm button that logs progress. Connects to the existing progress API.

### 17. Callout with Embedded Media (upgrade)
Extend the existing callout block to accept an image or short video clip inside it, not just text.

---

## Recommended Priority Order

| Priority | Block                      | Why                                                   |
|----------|----------------------------|-------------------------------------------------------|
| 1        | Image Hotspot              | Unique, no equivalent exists, huge for electronics    |
| 2        | Step-by-Step Procedure     | Every lab tutorial needs this                         |
| 3        | Flashcard Deck             | High reuse across all CS/EE content                   |
| 4        | Fill-in-the-Blank          | Fills the gap between quiz and reading                |
| 5        | Pin Diagram                | Directly domain-specific, high value                  |
| 6        | Waveform Viewer            | Visual, relevant, buildable without libraries         |
| 7        | Truth Table Builder        | Perfect for digital logic units                       |
| 8        | Matching / Drag-and-Drop   | Engaging assessment, broad applicability              |
| 9        | Logic Gate Simulator       | Self-contained, high CS/EE relevance                  |
| 10       | Serial Monitor Simulator   | Pairs directly with existing code block               |
| 11       | Code Playground            | High impact but requires sandboxed runner setup       |
| 12       | Schematic / Circuit Embed  | Wokwi integration, live simulation                    |
| 13       | Component Datasheet Card   | Standardised, reusable across all EE tutorials        |
| 14       | Comparison Table           | Enhances existing table block                         |
| 15       | Waveform Viewer            | Visual signals, no library needed                     |
| 16       | Progress Checkpoint        | Engagement + connects to progress API                 |
| 17       | Callout Media Upgrade      | Low effort, enhances existing block                   |
