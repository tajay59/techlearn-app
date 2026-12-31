# Test cases: authoring in the builder

Cases for PRD section 6.4 (BLD-1 to BLD-11). Cases for each block type are in [blocks.md](blocks.md). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## BLD-1 Create a tutorial

### TC-BLD-01 Create a tutorial from the Dashboard

*Proves* BLD-1 · *Run* auto, J-4 · *As* author · *Today* pass

1. As the seed author, open `/dashboard` and choose New tutorial.
2. Enter a title, a track and a description; create.

**Expected:** The builder opens at `/builder/<id>` with the new tutorial loaded, status draft, and the author holding its editing lock. The Dashboard lists it afterwards with its title and status. Its web address is made from the title.

### TC-BLD-02 Create a tutorial from the other "New tutorial" links

*Proves* BLD-1 · *Run* auto, J-4 · *As* author, admin · *Today* pass since PR #60

1. As the seed author, choose New tutorial on the home page (or Learn; as an admin, Admin › Tutorials). Enter a title and description; create.
2. Add a block and choose Save. Reload the page.

**Expected:** The builder loads the new tutorial with its lock, and the block is still there after the reload.

### TC-BLD-03 Set difficulty, tags and the web address

*Proves* BLD-1 · *Run* auto, J-4 · *As* author · *Today* pass since PR #60

1. As the seed author, open a draft in the builder and set its difficulty, two tags and its web address; change its title, track and description.
2. Open it as a reader after publishing.

**Expected:** Each field can be set and changed, and the reader sees them: the difficulty and tags on cards and in search filters, the new address working.

### TC-BLD-04 Two tutorials with the same title

*Proves* BLD-1 · *Run* auto, API tests · *As* author · *Today* pass

1. Create two tutorials with the same title.

**Expected:** Both are created, with different web addresses; each address opens its own tutorial once published.

## BLD-2 Blocks on a page grid

### TC-BLD-05 Add blocks to the page

*Proves* BLD-2 · *Run* auto, J-4 · *As* author · *Today* pass

1. In the builder, click a paragraph in the palette, then a callout.
2. Open the callout's settings with its Edit block button.
3. Close them. Select the paragraph and click a note in the palette.

**Expected:** Each block appears after the selected one, or at the end of the page, at full width, with its default text; it is selected and in view. Step 2 opens the settings of the callout. The note comes between the two.

### TC-BLD-06 Resize and move blocks

*Proves* BLD-2 · *Run* auto, J-4 · *As* author · *Today* fail for the width (TPF-8); the order passes

1. Drag the second paragraph above the first. Save with Ctrl+S (⌘S on a Mac) while the cursor is in a text field, then preview. While dragging down, the line is under the block that the dragged one will follow.
2. Resize the first block to half the width (6 of 12 columns).
3. Without the mouse: Tab to a block's bar and use Move up and Move down, then Alt+Up and Alt+Down.
4. Press Enter on Edit block, Tab through the settings, then Escape.
5. Remove a block with its button.

**Expected:** The grid shows the new sizes and order; the preview and the reader page show the same layout on a wide screen, and one column on a phone (TC-READ-12). In step 3 the focus stays on the block, and a screen reader is told its new place. In step 4 the focus goes into the settings, stays there, and comes back to Edit block. After step 5 it is on the next block.

### TC-BLD-07 Remove and hide blocks

*Proves* BLD-2 · *Run* auto, J-4 · *As* author · *Today* pass

1. Delete one block. Hide another (switch off its visibility), and one inside a tab. Save and preview.

**Expected:** The deleted block is gone. The hidden blocks stay in the builder, marked hidden, and aren't shown in the preview or to readers. Neither the reader's page nor its page tree has their text, and once the tutorial is published a search for a word that only they have doesn't find it.

### TC-BLD-29 Duplicate a block

*Proves* BLD-2 · *Run* auto, `keyboard.spec.ts`, `blockCopy.spec.ts` · *As* author · *Today* pass

1. Duplicate a paragraph with the button in its bar, then change the copy's text.
2. Duplicate a block inside a tab, then the tabs block itself.
3. Undo each step.

**Expected:** The copy stands right after the first block, is selected and has the keyboard focus; changing it leaves the first one alone. Inside a tab the copy goes into the same tab. A copy of the tabs block has its own copies of what is inside. Undo takes each away.

## BLD-3 Settings without code

### TC-BLD-08 Every block is set up through its settings panel

*Proves* BLD-3 · *Run* auto, J-4 · *As* author · *Today* pass

1. For each block type in the palette, add it and change its main settings in the drawer's Component tab (the per-block steps are in [blocks.md](blocks.md)).

**Expected:** Every setting is a form control (text field, list, switch, colour picker, file picker); no setting asks for code except the HTML embed's and code block's own content. Each change shows on the page at once.

## BLD-4 Block styles

### TC-BLD-09 Style a block

*Proves* BLD-4 · *Run* auto, J-10 · *As* author · *Today* pass

1. Select a callout. In the drawer's Container tab, set a background colour, a border, a corner radius and padding. Select a heading and set its text colour and font in the Component tab (a callout has neither).
2. Save, preview, and view it as a reader after publishing.
3. Give a quiz a background colour, and a paragraph a background picture with an overlay.
4. Give a heading one size for the desktop and another for the mobile, and hide a paragraph on mobile. Preview both views.

**Expected:** Each block shows its changes in the builder, the preview and the reader page alike. Other blocks are unchanged. In step 4 the paragraph stays on the page while it is edited, and is gone in the mobile preview.

### TC-BLD-10 The site theme is the default

*Proves* BLD-4, ADM-2 · *Run* auto, J-10 · *As* author, admin · *Today* pass

1. Add a block and change nothing in its style.
2. As an admin, change the brand colour in Admin › Theme.
3. Reload the tutorial.
4. Clear the overrides set in TC-BLD-09.

**Expected:** The unstyled block follows the theme and shows the new brand colour after step 3. A block with its own colour keeps it. After step 4 the block follows the theme again.

### TC-BLD-30 Take a look to other blocks

*Proves* BLD-4 · *Run* auto, `blockLook.spec.ts`, `LookRow.spec.ts` · *As* author · *Today* pass

1. Give a callout a background, a border and an accent at the top. In its settings, choose Copy beside Look.
2. Open another callout, of another variant, and choose Paste. Do the same on a picture.
3. Choose Reset on the second callout, then undo.
4. Press each of the three buttons with the keyboard.

**Expected:** The second callout looks like the first and keeps its variant, label and text. The picture takes the background, border and space only, and the row says so. Reset gives the look of a new block, and one Undo brings the look back. The focus stays on the button that was pressed.

## BLD-5 A tutorial's own theme

### TC-BLD-11 Give one tutorial its own fonts

*Proves* BLD-5 · *Run* auto, J-10 · *As* author · *Today* pass, with PUB-4 gap

1. In the builder, open Fonts and choose a heading and body font pairing.
2. Open another tutorial as a reader.

**Expected:** The tutorial's headings and text use the chosen fonts in the builder, the preview and the reader page; other tutorials keep the site's fonts. On a published tutorial the change reaches readers at once, without review (TC-PUB-11).

## BLD-6 Undo and redo

### TC-BLD-12 Undo and redo with buttons and keys

*Proves* BLD-6 · *Run* auto, J-9 · *As* author · *Today* pass

1. Add a block, move it, and change its text.
2. Choose Undo three times, then Redo twice.
3. Repeat with `Ctrl`+`Z`, `Ctrl`+`Shift`+`Z` and `Ctrl`+`Y` (`⌘` on a Mac), with the focus on the page grid.
4. Type in a text field and press `Ctrl`+`Z`.

**Expected:** Each Undo reverses one change in turn and each Redo reapplies it. In step 4 the shortcut undoes the typing in the field only, not a builder change. Up to 50 steps can be undone.

## BLD-7 Saving and recovery

### TC-BLD-13 Save makes a new version

*Proves* BLD-7, BLD-8 · *Run* auto, J-4 · *As* author · *Today* pass

1. Change a block and choose Save. Reload the page.

**Expected:** "Saving…" then "Saved"; a new version appears at the top of Versions; the change is there after the reload.

### TC-BLD-14 Name a version when saving

*Proves* BLD-7 · *Run* auto, J-8 · *As* author · *Today* fail (TPF-2)

1. Save with a name such as "Before restructuring".
2. Open Versions.

**Expected:** The version shows its name. Named versions are kept for good (Data Schema D-1). Today Save never sends a name and nothing else can set one (TPF-2).

### TC-BLD-15 Unsaved changes are visible

*Proves* BLD-7 · *Run* auto, J-9 · *As* author · *Today* fail (FLOW-9)

1. Save, then change a block.
2. Try to leave the builder.

**Expected:** After step 1 the indicator says "Unsaved". Step 2 warns that there are unsaved changes kept only on this device. Today there is no warning (FLOW-9; decided by APD F-7).

### TC-BLD-16 A failed save is reported

*Proves* BLD-7 · *Run* auto, J-9 · *As* author · *Today* fail (FLOW-9)

1. Change a block, take the browser offline, and choose Save.

**Expected:** An error says the save failed and the changes are still on this device, and the indicator says "Save failed: try again" until a save succeeds; going back online and saving works. Today the message says "Not saved" and the reason, but not that the changes are still on this device (FLOW-9).

### TC-BLD-17 Get unsaved work back after a crash

*Proves* BLD-7 · *Run* auto, J-9 · *As* author · *Today* pass

1. Change a block and don't save. Close the tab (in the test, close the page without unload handlers).
2. Open the same tutorial in the builder in the same browser. Choose "Resume local edits".
3. Repeat, choosing "Discard & load server version".

**Expected:** Step 2 shows "Unsaved local changes found" with when they were made; resuming brings back the change, marked unsaved; Save sends it to the server. Discarding loads the last saved version and the local copy is gone.

### TC-BLD-18 Recovery is per browser and person

*Proves* BLD-7 · *Run* auto, unit tests for step 2; step 1 by hand · *As* author · *Today* pass

1. Make an unsaved change in one browser; open the tutorial in another browser or device.
2. In the first browser, sign out, sign in as an editor and open the tutorial. Then sign in as the author again.

**Expected:** The other browser shows the last saved version with no recovery dialog; the first browser still offers recovery. This is as decided (APD F-7) and the builder says so. In step 2 the editor isn't offered the author's unsaved work; the author is.

### TC-BLD-28 A newer version isn't replaced without asking

*Proves* BLD-7, BLD-9 · *Run* auto, unit and API tests; the steps by hand · *As* author, editor · *Today* pass

1. As the author, open a draft in the builder and change a block. Open the same draft in a second window, change it there and save.
2. In the first window, choose Save. Choose Not now, then Save again and Save mine on top.
3. Change a block without saving and close the window. As an editor, change the draft and save. As the author, open it again.

**Expected:** In step 2 a question says which version is newer, who saved it and when. Not now saves nothing; Save mine on top makes a new version, and the other one is still under Versions. In step 3 the recovery dialog says that there is a newer version on the server.

## BLD-8 Version history

### TC-BLD-19 Compare two versions

*Proves* BLD-8 · *Run* auto, J-8 · *As* author · *Today* pass

1. Save three versions: add a block, change a block, delete a block.
2. In Versions, choose Compare and pick the first and the last.

**Expected:** The comparison shows the numbers of blocks added, removed and changed, and which blocks they are.

### TC-BLD-20 Restore an earlier version

*Proves* BLD-8 · *Run* auto, J-8 · *As* author · *Today* pass

1. In Versions, restore the first of the three versions.
2. Change a block without saving, and restore another version. Choose Cancel, then restore again and choose Save and restore.

**Expected:** "Restored to v*n*"; the page shows that version's content; a new version is added on top, and every earlier version is still listed. In step 2 a question says that there are unsaved changes. Cancel changes nothing; Save and restore lists them first as "Before restoring v*n*", and no recovery dialog follows.

## BLD-9 Editing locks

### TC-BLD-21 A second editor sees who holds the lock

*Proves* BLD-9 · *Run* auto, J-7 · *As* author, editor · *Today* pass

1. As the seed author, open a draft in the builder.
2. As the seed editor, in another browser, open the same tutorial in the builder.
3. The other way round: the editor has a draft open, and its author opens it.

**Expected:** The second person sees "Tutorial is locked: currently being edited by *name*, since *time*" with Back to Dashboard, and can't change anything.

### TC-BLD-22 The lock lasts while the builder is open

*Proves* BLD-9 · *Run* auto, API tests (clock control) · *As* author · *Today* pass

1. Keep the builder open for more than 10 minutes without editing.
2. As the editor, try to open it.
3. As the author, take the browser offline for a minute when the lock is due to be renewed, then online again.

**Expected:** The author still holds the lock (it is renewed every 5 minutes); the editor still sees the locked screen. In step 3 the author can go on editing: the renewal is tried again every 30 seconds.

### TC-BLD-23 Leaving the builder releases the lock

*Proves* BLD-9 · *Run* auto, J-7 · *As* author, editor · *Today* pass

1. As the author, leave the builder (go to the Dashboard); open it again and close the tab.
2. Each time, as the editor, open the tutorial.

**Expected:** Both times the editor gets the lock straight away.

### TC-BLD-24 A lock left behind expires after 10 minutes

*Proves* BLD-9 · *Run* auto, API tests (clock control) · *As* author, editor · *Today* pass

1. Take the lock and stop renewing it without releasing it (the browser is killed).
2. As the editor, try before and after 10 minutes.

**Expected:** Before 10 minutes the editor sees the locked screen; after, the editor gets the lock.

## BLD-10 Preview

### TC-BLD-25 Preview on a computer and a phone

*Proves* BLD-10 · *Run* auto, J-4 · *As* author · *Today* pass

1. In the builder, choose Preview, then switch to the mobile preview.
2. Go back to editing, and make the window 1,280, 1,366, 1,536, 768, 390 and 320 px wide.

**Expected:** The preview matches what readers will see on a computer and on a phone, with the builder's handles and outlines gone; hidden blocks aren't shown. Closing the preview returns to editing with nothing changed. At every width the top bar fits the window, and shows the title and the whole of "Submit for Review".

## BLD-11 Accessibility warnings

### TC-BLD-26 Poor text contrast is flagged

*Proves* BLD-11 · *Run* auto, J-10 · *As* author · *Today* pass, for title blocks only

1. On a heading, set light grey text on a white background.
2. On a hero, set a dark blue background, then black text, then white. Then set a picture without and with an overlay.
3. Set light grey text on a callout.

**Expected:** Each panel warns under the colour that the text is hard to read, with the ratio; a colour that can be read clears the warning. The hero's black text fails and its white text passes. For a picture alone the Accessibility section says that nobody can tell; with an overlay it gives the ratio at the worst place. Today only the hero, section heading, heading and paragraph panels check contrast (Design Brief DES-10; decided by DD-6).

### TC-BLD-27 Missing alt text and skipped heading levels are flagged

*Proves* BLD-11 · *Run* auto, J-10 · *As* author · *Today* not built (BLD-11 partial)

1. Add an image with no alt text. Add a level-4 heading straight after a level-2.

**Expected:** The builder warns about both, and the editor sees the warnings in review. Today neither is checked.
