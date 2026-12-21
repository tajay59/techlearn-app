# Test cases: reading

Cases for PRD section 6.1 (READ-1 to READ-6). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## READ-1 Read without an account

### TC-READ-01 Read a published tutorial without an account

*Proves* READ-1, PLT-1 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, open `/learn` and open the seed's published tutorial.
2. Scroll to the end.

**Expected:** The tutorial opens at `/tutorial/<slug>` and every block is shown, in order. Nothing asks the reader to sign in except quizzes and polls. No error toast. The tutorial's own bar shows Back to Learn and a progress bar, and no Edit button.

### TC-READ-02 Every block type renders for a reader

*Proves* READ-1, BLK-1 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, open the seed's every-block tutorial.
2. Scroll through it.

**Expected:** Each block shows its content: text, images, the video player, the table, code with highlighting, the formula, the diagram, the embed and simulation frames, the quiz and poll, tabs, accordion, timeline, procedure, and the live-data blocks ("Waiting for data…" or a value). No block is blank or shows a raw error. The browser console has no uncaught errors.

### TC-READ-03 An unpublished tutorial is never shown

*Proves* READ-1, PUB-4 · *Run* auto, J-5 · *As* anonymous · *Today* pass, with FLOW-5

1. Signed out, open `/tutorial/<slug>` for the seed's draft, in-review, approved and archived tutorials, and for a slug that doesn't exist.

**Expected:** None of their content is shown. Today the reader lands on `/learn` without a message (FLOW-5). *Changes with* APD F-3: a "Page not found" page with search, Learn and Home.

## READ-2 Home page

### TC-READ-04 The home page shows banners, featured tutorials and tracks

*Proves* READ-2 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, open `/`.

**Expected:** The banner area shows the five slides set in Admin › Settings and moves between them. A section lists published tutorials, each card with its title and a link to the tutorial. The tracks section shows the seed's tracks with their names and colours. Only published tutorials appear anywhere on the page.

### TC-READ-05 Home links lead where they say

*Proves* READ-2, READ-3 · *Run* auto, J-1 · *As* anonymous · *Today* pass since 2026-12-20 (FLOW-16)

1. Open `/`. Choose a banner's link, then go back.
2. Choose a tutorial card, then go back.
3. Choose a track card.

**Expected:** The banner opens its target; the card opens its tutorial; the track card shows that track's tutorials only. A track with nothing published says so.

## READ-3 Browse by track

### TC-READ-06 Learn filters by track and shows difficulty

*Proves* READ-3 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Open `/learn`.
2. Choose a track in the track filter.
3. Choose "All" again.

**Expected:** Step 2 lists only that track's published tutorials, under the track's name, and says how many; the count beside "All" stays the whole library's. Reloading the page, or opening a tutorial and going back, keeps the track. Each card shows its difficulty where the tutorial has one. Step 3 lists every published tutorial again.

### TC-READ-07 Learn pages through long lists

*Proves* READ-3 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. With more published tutorials than fit on one page (the larger seed, or create them through the API), open `/learn` and move to the next page.

**Expected:** The next page shows the following tutorials, with no repeats and none missing between pages.

## READ-4 Search

### TC-READ-08 Search by words in the title, description and tags

*Proves* READ-4 · *Run* auto, J-13 · *As* anonymous · *Today* pass

1. Press `Ctrl`+`K` (`⌘`+`K` on a Mac) on any page.
2. Search for a word from the seed's published tutorial's title; then one from its description; then one of its tags.

**Expected:** Step 1 opens Search. Each search lists the tutorial; choosing it opens the tutorial. Unpublished tutorials never appear. Search speed (TRD PERF-5) is measured by the load tests.

### TC-READ-09 Search finds text inside the tutorial

*Proves* READ-4 · *Run* auto, J-13 · *As* anonymous · *Today* fail (READ-4 partial)

1. Search for a word that appears only in the every-block tutorial's paragraph block. Then one only in its callout, note, table, tab and accordion blocks, one at a time.

**Expected:** Every search lists the tutorial. Today only text in the hero, headings, paragraphs, code, quizzes and timelines is found (PRD READ-4 note).

### TC-READ-10 Filter by category, difficulty and tags, and share the search

*Proves* READ-4 · *Run* auto, J-13 · *As* anonymous · *Today* pass

1. On `/search`, choose a category, then a difficulty, then a tag.
2. Copy the address and open it in a new private window.
3. Clear the filters.

**Expected:** Each filter narrows the results to tutorials that match all chosen filters. The address carries the filters, and step 2 shows the same results. Step 3 returns to the prompt shown before any search.

### TC-READ-11 Search with nothing to match

*Proves* READ-4 · *Run* auto, J-13 · *As* anonymous · *Today* pass

1. Open `/search` with no words or filters.
2. Search for a made-up word.

**Expected:** Step 1 shows a prompt, not a result list. Step 2 says "No results".

## READ-5 Phones

### TC-READ-12 A tutorial becomes one column on a phone

*Proves* READ-5, TRD CMP-2 · *Run* auto, J-1 (phone profile) · *As* anonymous · *Today* pass

1. At 360 × 800, open the every-block tutorial.
2. Repeat at 1280 × 800.

**Expected:** At 360 px every block takes the full width, in reading order, and the page never scrolls sideways (wide tables and code scroll inside their own block). At 1280 px blocks sit side by side as the author placed them.

### TC-READ-13 Reading on a real phone

*Proves* READ-5, TRD CMP-1, CMP-2 · *Run* manual · *As* anonymous · *Today* pass

1. On a real phone (an iPhone with Safari and an Android phone with Chrome, alternately), open the home page, Learn and the every-block tutorial.
2. Scroll, open tabs and accordions, play the video, zoom an image, rotate the phone.

**Expected:** Text is readable without zooming; buttons are big enough to tap; nothing is cut off or overlaps; the video plays inline; rotating keeps the reading position.

## READ-6 Search engines and shared links

### TC-READ-14 Each page has its own title

*Proves* READ-6 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Open the home page, Learn, the shop and a tutorial.

**Expected:** The browser tab shows a title for each page; a tutorial's title includes its own title.

### TC-READ-15 A shared link shows a title, summary and image

*Proves* READ-6, TRD PERF-2 · *Run* manual · *As* anonymous · *Today* not built (PRD READ-6 decision of 2026-12-15)

1. Fetch a published tutorial's address without running scripts: `curl -s https://<site>/tutorial/<slug>`.
2. Paste the address into a chat app that shows link previews.
3. Fetch `/sitemap.xml`.

**Expected:** The HTML already contains the tutorial's title, description, a preview image (`og:title`, `og:description`, `og:image`) and its text. The preview shows them. The sitemap lists every published tutorial. Today the HTML is the empty app shell and there is no sitemap.
