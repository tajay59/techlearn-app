# Test cases: media

Cases for PRD section 6.7 (MED-1 to MED-6). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

Authors upload through the builder's Assets panel; editors and admins also use Admin › Asset library.

## MED-1 Images

### TC-MED-01 An uploaded image is optimised for the web

*Proves* MED-1, TRD PERF-9 · *Run* auto, J-11 · *As* author · *Today* pass

1. In the builder's Assets panel, upload a large JPEG photo (several MB), taken with a phone held upright, and the seed PNG.
2. Place the photo in an image block, save and preview; open the reader page and look at the image request.

**Expected:** Both upload and show a thumbnail. The panel marks them "Optimized"; Admin › Asset library shows each one's dimensions. Readers receive a WebP version, smaller than the original, upright, at the original's proportions and no larger than 1920 × 1920.

### TC-MED-02 A file of a type that isn't allowed

*Proves* MED-1, MED-5 · *Run* auto, J-11 and API tests · *As* author · *Today* pass

1. Upload an SVG file, a ZIP file, and a text file renamed to `.png`.

**Expected:** Each is refused with "Unsupported file type" (`415`) and nothing is added to the library. Allowed: JPEG, PNG, GIF and WebP images; MP4, MOV, AVI, MKV and WebM videos; PDF.

## MED-2 Videos

### TC-MED-03 A video is converted in the background

*Proves* MED-2, NTF-6 · *Run* auto, J-11 · *As* author · *Today* pass, with FLOW-1

1. Upload the seed MP4 (5 seconds) and place it in a video block.
2. Keep working; wait for it to be ready.
3. Save, publish and play it as a reader.

**Expected:** The upload returns at once and the library shows the video as processing; the builder stays usable. Within a few minutes it shows as ready, and the uploader gets a "video ready" notification (TC-NTF-08). The reader's player plays the converted MP4 with sound, and seeking works. A reader who comes before it is ready is told to try again in a few minutes. The converted file says nothing of where or when it was filmed.

### TC-MED-04 A video that fails, and its retry

*Proves* MED-2, NTF-6 · *Run* auto, J-11; the stopped worker: auto, API tests · *As* author, admin · *Today* pass, with FLOW-1

1. Upload a damaged video (a few random bytes renamed `.mp4`).
2. When it shows as failed, choose Retry in Admin › Asset library. As the author who uploaded it, do so in the builder's file picker.

**Expected:** The video ends as failed, not stuck in processing, and the uploader gets a "video failed" notification. The library says in a sentence what to do. Retry starts processing again and ends as failed again (the file is still damaged). A video whose processing stopped (the worker restarted) is picked up again within 45 minutes.

### TC-MED-05 A file over the size limit

*Proves* MED-2, MED-3 · *Run* auto, API tests · *As* author · *Today* pass

1. Upload a video just over the limit (500 MB unless an admin changed it; the test lowers it to keep the file small).
2. Do the same with a picture (20 MB) and a PDF (50 MB).

**Expected:** Refused with "File exceeds *n*MB limit" (`413`); nothing is stored.

### TC-MED-06 Videos play in every supported browser

*Proves* MED-2, TRD CMP-1 · *Run* manual · *As* anonymous · *Today* pass

1. Before a major release, play the seed video and a phone-recorded video (MOV from an iPhone) after conversion, in Chrome, Firefox and Safari on a computer, and on an iPhone and an Android phone.

**Expected:** Each plays with sound, inline on phones, and seeking works.

### TC-MED-16 Captions on an uploaded video

*Proves* MED-2, TRD CMP-3 · *Run* auto, `ViewerVideo.captions.spec.ts`, `CaptionsField.spec.ts` · *As* author · *Today* pass

1. Place an uploaded video and open its settings. Under Captions, choose a text file without captions, then a SubRip (`.srt`) file.
2. Set the language, save, and play the video as a reader.
3. Remove the captions.

**Expected:** The first file is refused with the reason. With the second, the settings say how many captions there are, and the player shows them from the start, with a button to turn them off. Without captions the player has no such button.

## MED-3 Video size limit

### TC-MED-07 An admin changes the largest video size

*Proves* MED-3 · *Run* auto, J-11 · *As* admin, author · *Today* pass

1. As an admin, set the maximum video upload to 1 MB in Admin › Settings and save.
2. As an author, upload a 2 MB video, then a 500 KB one.
3. Set the limit back.

**Expected:** The 2 MB video is refused with the new limit in the message; the 500 KB one is accepted.

## MED-4 YouTube and Vimeo

### TC-MED-08 Embed a YouTube or Vimeo video

*Proves* MED-4 · *Run* auto, J-11 (frame address); manual (playback) · *As* author, anonymous · *Today* pass since PR #60

1. In a video block, enter a YouTube watch address (`youtube.com/watch?v=…`), then a short address (`youtu.be/…`), then a Vimeo page address. Save and preview each.
2. As a reader, play each.
3. Enter the address of a page on another site.

**Expected:** Steps 1 and 2: each shows the provider's player, pointing at the provider's embed address, and plays. Step 3 is refused in the panel.

## MED-5 PDFs and downloads

### TC-MED-09 Show a PDF in the page

*Proves* MED-5 · *Run* auto, J-11 · *As* author, anonymous · *Today* pass

1. Upload the seed PDF and place it in a PDF viewer block. Save and read it as a reader, on a computer and a phone.

**Expected:** The PDF's pages are shown inside the page. With downloads allowed in the block's settings, the reader can also download it; with them turned off, no download button is shown.

### TC-MED-10 Offer a file to download

*Proves* MED-5 · *Run* auto, J-11 · *As* author, anonymous · *Today* pass

1. Place the seed PDF in a download block with a label. As a reader, choose it.

**Expected:** The file downloads with a sensible file name, and its contents match the upload.

## MED-6 The asset library

### TC-MED-11 Tag, search and sort files

*Proves* MED-6 · *Run* auto, J-11 · *As* admin · *Today* pass

1. In Admin › Asset library, add the tag `wiring` to two files.
2. Filter by the tag; search for a word of a file name; sort by Newest first, Oldest first and Largest first.

**Expected:** The filter shows exactly the two files; the search shows matching files; each sort orders the list as named.

### TC-MED-12 See where a file is used

*Proves* MED-6 · *Run* auto, J-11 · *As* admin · *Today* pass

1. Open the details of an image used in two tutorials and of one used nowhere.

**Expected:** The first lists both tutorials, each linking to it; the second says it isn't used.

### TC-MED-13 Move to trash and restore

*Proves* MED-6 · *Run* auto, J-11 · *As* admin, anonymous · *Today* pass

1. Move an unused file to the trash. Open its `/media/` address.
2. Restore it from the trash. Open its address again.

**Expected:** Step 1 says "Asset moved to trash", the file is listed only in the trash, and its address no longer serves it. Step 2 says "Asset restored" and the file is served again.

### TC-MED-14 A file in use needs confirmation

*Proves* MED-6 · *Run* auto, J-11 · *As* admin, author · *Today* pass

1. As an admin, move an image used by a published tutorial to the trash.
2. As an author, open the file picker in the builder. Delete one of your own files that a saved draft uses, then one that nothing uses.

**Expected:** Step 1: the library refuses at first (`409`), lists where the file is used, and offers "Delete anyway". Only that moves it. Step 2: the first is refused, with the draft's title and no way to go on; the second goes to the trash.

### TC-MED-15 Delete for good

*Proves* MED-6 · *Run* auto, J-11; API tests for the purge · *As* admin · *Today* pass

1. In the trash, choose Delete forever on a file.
2. Leave another file in the trash for more than 7 days (clock control; the clean-up runs daily at 03:00).

**Expected:** Step 1 says "Asset permanently deleted"; the file and its optimised copies are gone from storage. In step 2 the file is removed the same way by the daily clean-up. A file whose stored copy is shared by another upload keeps the shared copy (fix of PR #22).
