# Test cases: series

Cases for PRD section 6.5, SER-1 to SER-10, as built in #83. A series is stored as `series` and `series_versions` (Data Schema 5.20) and follows the tutorial workflow on pinned versions; its rules are in `services/tutorial-svc/utils/series.py`. SER-11 to SER-16 get their cases when they are built. The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue).

The cases need one addition to the seed: a published series, "the seed series", by the seed author, whose parts are the seed published tutorial and the seed draft.

## SER-1 The series page

### TC-SER-01 A reader opens a published series page

*Proves* SER-1 · *Run* auto, J-18 · *As* anonymous · *Today* pass

1. Signed out, open `/series/<address>` of the seed series.

**Expected:** The page shows the series' title, summary, "What you’ll build", the number of parts, the total time added up from the tutorials' reading times, the difficulty and the track (a link to the track's search), and the cover image if it has one. The parts are listed in the order of the published version. An address that isn't a published series shows "There’s no page at this address."

## SER-2 Place in the series, previous and next

### TC-SER-02 A tutorial in a series shows its place and its neighbours

*Proves* SER-2 · *Run* auto, J-18 · *As* anonymous · *Today* pass

1. Open the second published tutorial of a series whose third part is published and fourth is not.
2. Open the third part from the link at the end of the page.

**Expected:** Above the tutorial: "Part 2 of n" and the series' title, linking to the series page. At the end: "← Previous · part 1" with part 1's title and "Next · part 3 →" with part 3's title, both links. On part 3, the next part reads "Next · part 4 · coming soon" and isn't a link. On the last part, the second link reads "Last part · back to the series". A tutorial in no published series shows none of this.

## SER-3 Opening any part directly

### TC-SER-04 A reader arriving at a later part is told what came before

*Proves* SER-3 · *Run* auto, J-18 · *As* anonymous, student · *Today* pass

1. On a device that has read part 1 of the seed series to the end, open part 3 from a shared link.
2. Signed in as the seed student who finished part 2 on another device, open part 3.

**Expected:** Part 3 opens in both cases; nothing is locked. In step 1 the bar says "You haven’t finished part 2 yet. You can still read on here.", with "part 2" linking to it. In step 2 it says the same for part 1 only, because the account's progress counts too. A part counts as finished when it has been read to the end (LRN-1, LRN-2).

## SER-4 Series in lists

### TC-SER-13 Search lists matching series above the tutorials

*Proves* SER-4 · *Run* auto, API tests and J-18 · *As* anonymous · *Today* pass

1. Search for a word in the seed series' title.
2. Open the series' track from the home page.
3. Search again with a tag filter, then go to page 2 of a search with many results.

**Expected:** Steps 1 and 2 show a "Series" heading with the series' card, marked "Series" and with its number of parts, above the tutorials; each tutorial of the series is still listed on its own. In step 3 no series is listed. Search still answers when the series' text index doesn't exist yet.

### TC-SER-14 The home page shows published series

*Proves* SER-4 · *Run* auto, J-18 · *As* anonymous · *Today* pass

1. Open the home page.

**Expected:** "Build a project, part by part" lists up to four published series, newest first, each card linking to its series page. Without any published series the section isn't shown.

## SER-5 Coming soon

### TC-SER-03 Unpublished parts show as "coming soon" under the reviewed title

*Proves* SER-5 · *Run* auto, API tests and J-18 · *As* anonymous · *Today* pass

1. Publish a series whose second part is a draft.
2. As the part's author, rename the draft tutorial.
3. Open the series page.
4. Archive the third part, and delete a fourth (admin), then open the page again.

**Expected:** The draft part is listed with "Coming soon" and no link, under the title it had when the series version was saved, not the new one. Published parts link to their tutorial. After step 4 the archived and deleted parts are gone and the parts are numbered without them.

## SER-6 Creating a series

### TC-SER-05 The AVR Basics series page fits the fields

*Proves* SER-6 · *Run* auto, API tests · *As* author · *Today* pass

1. Create a series with the text of `scripts/data/avr_basics/REPORT.md` section 1: title, address `avr-basics`, summary, what you'll build, beginner, Microcontrollers, no cover image, seven tutorials.

**Expected:** The series is created as a draft with version 1. The address is used as given and can't be changed afterwards. Without an address, one is made from the title.

### TC-SER-06 An author adds their own tutorials, drafts included

*Proves* SER-6 · *Run* auto, API tests and J-18 · *As* author · *Today* pass

1. On the Dashboard, choose New series, fill in the title and add two of your tutorials, one published and one a draft.
2. Choose Create the series.

**Expected:** "Add a tutorial" offers only your own tutorials. Both are added, the draft marked "readers see “coming soon”". The series opens in the editor as version 1.

## SER-7 Adding, removing and ordering

### TC-SER-07 A tutorial is in one series at most

*Proves* SER-7 · *Run* auto, API tests · *As* author · *Today* pass

1. Add a tutorial that is in another series, through the API.
2. Add the same tutorial twice to one series.

**Expected:** Step 1 is refused with "“<title>” is already in another series" (409); in the editor such a tutorial is listed with "in another series" and its Add button is disabled. Step 2 is refused (422).

### TC-SER-08 Two series claiming one tutorial at once

*Proves* SER-7 · *Run* auto, API tests · *As* author · *Today* pass

1. Save two series at the same moment, both adding the same free tutorial, and one of them also another free tutorial.

**Expected:** One save wins. The other is refused (409) and keeps no tutorial it claimed during that save.

### TC-SER-16 Reorder and take out, from the keyboard

*Proves* SER-7 · *Run* auto, J-18 · *As* author · *Today* pass

1. In the series editor, with the keyboard only, move part 2 up, then take part 3 out, then save.
2. Take a part out of a series that is under review, and save.

**Expected:** After each move a screen reader hears where the part went ("… is now part 1 of 7"), and focus stays on a move button of the moved part. The save makes a new version in the new order. In step 2 the tutorial stays in the series (it can't be added elsewhere) until neither the latest version nor the version under review, approved or published lists it.

### TC-SER-17 A save made from an older version is refused

*Proves* SER-6, SER-7 · *Run* auto, API tests · *As* author, editor · *Today* pass

1. Open the same series in two browsers. Save in the first; change the title in the second and save.
2. In the second, choose "Load version 2", then Cancel. Then choose "Save mine on top".

**Expected:** The second save is refused, the message names the version someone else saved, and the changed title stays in the form. Loading the newer version asks first. "Save mine on top" makes a new version; the first save stays as a version of its own.

## SER-8 Review of the series page

### TC-SER-09 A series needs a title, a summary and a tutorial before review

*Proves* SER-8 · *Run* auto, API tests · *As* author · *Today* pass

1. Submit a series with no summary and no tutorials.

**Expected:** Refused (422) with "Add a summary and at least one tutorial before submitting the series". The cover image, what readers will build, the difficulty and the track aren't needed.

### TC-SER-10 Only the series' author submits it

*Proves* SER-8 · *Run* auto, API tests · *As* author, editor · *Today* pass

1. As the seed editor, submit the seed author's draft series.
2. As an editor, create a series and submit it.

**Expected:** Step 1 is refused (403, "Only the series' author can submit it"). Step 2 succeeds: the series' own author submits it, whatever their role.

### TC-SER-18 An admin submits a deleted author's series

*Proves* SER-8 · *Run* auto, API tests · *As* editor, admin · *Today* pass

1. As an admin, open an author's draft series and submit it (through the API: no Submit button is shown). Do the same while the author's account is deactivated.
2. Delete the author's account. Submit the series as the editor (through the API), then as the admin in the series editor.
3. As the admin, approve and publish it.

**Expected:** Step 1 and the editor are refused (`403`). In step 2 the admin sees Submit for review and it succeeds; step 3 publishes the series.

### TC-SER-11 Readers see a series only once approved and published

*Proves* SER-8, SER-10 · *Run* auto, API tests and J-18 · *As* author, editor, admin, anonymous · *Today* pass

1. As the author, submit a series. As a reader, open its address.
2. As the author, approve it; then as the seed editor, approve it.
3. As the editor, publish it; then as an admin, publish it. Open it as a reader.
4. As the author, change the summary and save. As a reader, reload.
5. As the editor, push the latest version live. As a reader, reload.

**Expected:** Step 1: "There’s no page at this address." Step 2: the author is refused (403); the editor's approval succeeds. Step 3: the editor is refused (403); after the admin's, readers see the version that was submitted. Step 4: readers still see the old summary; the editor says changes reach readers when an editor or admin pushes them live. Step 5: readers see the new summary.

### TC-SER-19 An archived series comes back

*Proves* SER-7, SER-8 · *Run* auto, API tests · *As* admin, editor · *Today* pass

1. As an admin, archive a series of two tutorials and put one of them in another series. Bring the first series back, as an editor and then as an admin.
2. Submit it. Then take the tutorial out of the other series and submit again.

**Expected:** The editor is refused (`403`). The series becomes a draft with the tutorial that was still free. The first submit is refused (409) and names the other one; the second works.

### TC-SER-20 Nobody approves their own series

*Proves* SER-8 · *Run* auto, API tests · *As* editor, admin · *Today* pass

1. As an editor, create a series, submit it and approve it. Approve it as another editor.
2. As an admin, do the same while a second admin is active, then once that account is deactivated.

**Expected:** Approving your own is refused (`403`) and says that someone else has to; the only active admin may, and the series records it (`workflow.approved_own`).

## SER-9 Tutorials still published one by one

### TC-SER-21 The author takes back a series page they submitted

*Proves* SER-8 · *Run* auto, unit tests · *As* author, another author, admin · *Today* pass

1. As the series' author, submit it and choose Take it back. Do the same as somebody else, then as the author once it is approved.

**Expected:** It becomes a draft again. Somebody else is refused (`403`), and so is the author after the approval (`409`); an editor or admin can then send it back.

### TC-SER-15 Approving and publishing a series publishes none of its tutorials

*Proves* SER-9 · *Run* auto, API tests and J-18 · *As* editor, admin · *Today* pass

1. Approve and publish a series whose parts are drafts.
2. Submit, approve and publish one of the parts as an ordinary tutorial.

**Expected:** After step 1 every part is still a draft, and readers see them as "coming soon". After step 2 that part links from the series page; the others are unchanged.

## SER-10 Editors

### TC-SER-12 Editors and admins add another author's tutorial

*Proves* SER-10 · *Run* auto, API tests · *As* author, editor · *Today* pass

1. As the seed author, add the second author's tutorial to your series.
2. As the seed editor, add it.
3. As the seed author, reorder the series and save.

**Expected:** Step 1 is refused (403) with "Only an editor or admin can add “<title>”, another author's tutorial". Step 2 succeeds; the tutorial keeps its own author. In step 3 the author can keep it in the series.
