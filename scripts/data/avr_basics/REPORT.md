# AVR Basics series: report

Seven tutorials that teach an AVR ATtiny2313 microcontroller from number systems to a seven-segment display. They are written, checked, and loaded on the local stack as drafts. They wait for Series (PRD 6.5) before going to production.

This report has three parts:

1. The series page text, ready to paste when SER-6 is built.
2. The steps to publish, for later.
3. A note on sample tutorials seeded before release 0.4.0.

## 1. Series page (SER-6)

| Field | Value |
|---|---|
| Title | AVR Basics: Programming the ATtiny2313 in C |
| Web address | `avr-basics` |
| Summary | Learn how a microcontroller works by programming one. Start with binary and hexadecimal, learn the registers that control the pins, then build a circuit on a breadboard and write C programs that flash LEDs, read buttons and drive a seven-segment display. |
| What you'll build | An ATtiny2313 on a breadboard with eight LEDs, two buttons and a seven-segment display. Your programs make the LEDs blink and run back and forth, let the buttons choose the pattern, and count on the display. |
| Difficulty | Beginner |
| Track | Microcontrollers |
| Cover image | Not made yet. `figures/segments.png` would do as a stand-in; a photo of the finished breadboard would be better. |
| Total time | 5 hours. This is added up from the tutorials, not stored. |

The slug is fixed once the series is published, which is why it has no number or year in it.

### Tutorials, in order

| Part | Title | Slug | Time | Needs hardware |
|---|---|---|---|---|
| 1 | Binary and Hexadecimal for Microcontrollers | `binary-and-hexadecimal-for-microcontrollers` | 30 min | No |
| 2 | AVR Input and Output Ports: DDR, PORT and PIN | `avr-input-and-output-ports-ddr-port-and-pin` | 35 min | No |
| 3 | Reading Your First Embedded C Program | `reading-your-first-embedded-c-program` | 30 min | No |
| 4 | Build an LED Array and Program an ATtiny2313 | `build-an-led-array-and-program-an-attiny2313` | 60 min | Yes |
| 5 | A Running Light in Embedded C | `a-running-light-in-embedded-c` | 45 min | Yes |
| 6 | Reading Push Buttons: Inputs and Pull-up Resistors | `reading-push-buttons-inputs-and-pull-up-resistors` | 50 min | Yes |
| 7 | Driving a Seven-Segment Display | `driving-a-seven-segment-display` | 50 min | Yes |

The slugs are the ones the local stack made from the titles. Production makes its own from the same titles, so they should come out the same.

### Hardware for the whole series (SER-14)

| Item | Quantity | Used in |
|---|---|---|
| ATtiny2313, ATtiny2313A or ATtiny4313 (DIP-20) | 1 | 4 to 7 |
| LED, 3 mm or 5 mm | 8 | 4 to 6 |
| 220 Ω resistor | 8 | 4 to 7 |
| 10 kΩ resistor | 1 | 4 to 7 |
| Push button (tactile, 6 mm) | 3 | 4 to 7 (S1 is reset; S2 and S3 are added in 6) |
| Seven-segment display, single digit, common cathode | 1 | 7 |
| Breadboard with a 5 V supply | 1 | 4 to 7 |
| Jumper wires | 1 set | 4 to 7 |
| AVR ISP programmer (Pololu USB AVR Programmer v2.1, Atmel-ICE or USBasp) | 1 | 4 to 7 |
| 100 nF capacitor (optional) | 1 | 4 to 7 |

## 2. Publishing to production, later

### Before you load anything

1. **Ship the platform changes first.** The tutorials depend on fixes that are only in the CHANGELOG's *Unreleased* section, on branch `feat/avr-basics-series`:
   - pictures stored as `asset_id`
   - quizzes open to signed-out readers
   - the reading measure
   - the contrast fixes
   - code shown without ligatures
   - the phone fixes for tables, code titles and accordions

   Without them, the figures don't show and the quizzes ask readers to sign in.
2. **Series (SER-1 to SER-10) is live.**

### Load and publish

3. **Check without saving.** From `scripts/data/avr_basics`:

   ```
   python load.py --base https://tutorials.yanacreations.com --email <author's e-mail>
   ```

   This builds all seven tutorials and runs the server's checks. It sends nothing.
4. **Load when you are ready to submit.** Add `--apply`. An admin also adds `--create-track` on the first run. The loader:
   - uploads the 6 figures
   - creates the 7 tutorials as drafts, linked to each other
   - saves each page as a version labelled "AVR Basics loader"

   It never submits or publishes. What it made is recorded in `state-tutorials.yanacreations.com.json`, so a second run updates the same drafts.

   The loader stops if the Microcontrollers track doesn't exist. A track lists only published tutorials, so make the track right before the first tutorial goes for review, not earlier.
5. **Create the series page** with the text in part 1, and add the 7 drafts in order. Submit the page for review (SER-8). Once it is approved, the unpublished parts show as "coming soon".
6. **Review each tutorial** (PUB-1 to PUB-5), then publish all seven in one sitting. Wait until every part is approved: the parts link to each other, and a link to an unpublished part opens "Page not found".
7. **Read each one on production** once it is published:
   - a phone and a desktop
   - every "Show solution" panel open
   - the quiz answered while signed out
   - every figure open

### After publishing

8. **Decide about the "Next:" lines.** Each tutorial except the last ends with "**Next:** …", a link to the following part. Once SER-2 shows previous and next links on each tutorial, these lines say the same thing twice. Leave them in, since they also say what comes next, or take them out in the content files, run the loader again and push each tutorial live. Don't rename a quiz, a procedure or a step when you edit: readers' saved results are kept under those titles.

### Local drafts now

| Part | Tutorial id |
|---|---|
| 1 | 6b28765f08e64bd2eab1bbda |
| 2 | 6b28765f08e64bd2eab1bbdb |
| 3 | 6b28765f08e64bd2eab1bbdc |
| 4 | 6b286584829f5dcccca615fe |
| 5 | 6b292a5d8257d999e1439d43 |
| 6 | 6b292a5d8257d999e1439d44 |
| 7 | 6b292a5d8257d999e1439d45 |

## 3. Tutorials seeded before 0.4.0

`seed_tutorials.py` used to write field names the viewer doesn't read, so its sample tutorials lost pictures, callout headings and section numbers. Release 0.4.0 fixed the script (see `CHANGELOG.md`). Tutorials it had already added to a site are not changed by that fix.

I haven't checked whether production has any. This query should count the saved page trees with the old fields; I haven't run it:

```
db.versions.countDocuments({"page_tree.layout.props.url": /^\/images\//})
```

`versions` holds every saved page tree (data schema 5.5), so this also counts old versions. Check the published ones through `tutorials.published_version_id`.

Nothing in this series depends on this.
