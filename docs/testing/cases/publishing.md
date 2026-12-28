# Test cases: review and publishing

Cases for PRD section 6.8 (PUB-1 to PUB-7). The workflow is `draft → in_review → approved → published`; request changes and unpublish go back to draft, archive works from any status, and an archived tutorial can come back as a draft ([Data Schema](../../DATA_SCHEMA.md), `publishing.py`). Notifications that these steps send are in [notifications.md](notifications.md). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## PUB-1 Submit for review

### TC-PUB-01 An author submits a saved draft

*Proves* PUB-1 · *Run* auto, J-5 · *As* author · *Today* pass

1. As the seed author, open the seed draft in the builder, change a block and save.
2. Choose Submit for review.

**Expected:** The status becomes in review, in the builder and on the Dashboard. The version under review is the one just saved; the review page shows its number. With unsaved changes, Submit saves them first.

### TC-PUB-02 Submitting a tutorial that was never saved

*Proves* PUB-1 · *Run* auto, API tests · *As* author · *Today* pass

1. Create a tutorial and submit it without saving.

**Expected:** Refused with "Save the tutorial before submitting it for review"; the status stays draft.

### TC-PUB-03 Changes requested, then resubmitted

*Proves* PUB-1, PUB-2 · *Run* auto, J-5 · *As* author, editor · *Today* pass, with FLOW-7

1. After TC-PUB-01, as the seed editor, open the tutorial's review page and choose Request changes.
2. As the author, open it in the builder, change it, save and submit again.

**Expected:** Step 1 sets the status to draft. In step 2 the author can edit and resubmit, and the new version is the one under review. *Changes with* APD F-5: the editor must give a reason, the author is notified (TC-NTF-05), and the builder shows the reason until the next submit.

### TC-PUB-04 Only the author submits

*Proves* PUB-1, PUB-6 · *Run* auto, API tests · *As* editor, admin, other author · *Today* pass, with FLOW-11

1. As the editor, then an admin, then a second author, submit the seed author's draft (through the API; the editor and admin also see a Submit button: FLOW-11).

**Expected:** Each is refused (`403`); the status stays draft.

### TC-PUB-19 An admin submits a deleted author's tutorial

*Proves* PUB-1 · *Run* auto, API tests · *As* editor, admin · *Today* pass

1. As an admin, unpublish a tutorial, correct it and save. Submit it while its author's account exists, then while that account is deactivated.
2. Delete the author's account. Submit the tutorial as the editor, then as the admin.
3. As the admin, approve and publish it.

**Expected:** Step 1 and the editor are refused (`403`). The admin's submit in step 2 puts the corrected version under review, and step 3 publishes it.

### TC-PUB-20 Editors and admins submit their own, and someone else approves

*Proves* PUB-1, PUB-2 · *Run* auto, API tests · *As* editor, admin · *Today* pass

1. As an editor, write a tutorial, save it and submit it. Approve it as yourself, then as another editor.
2. As an admin, do the same while a second admin is active, then once that account is deactivated.

**Expected:** The submits work. Approving your own is refused (`403`) and says that someone else has to; the only active admin may, and the tutorial records it (`workflow.approved_own`).

## PUB-2 Review

### TC-PUB-05 An editor reviews and approves

*Proves* PUB-2 · *Run* auto, J-5 · *As* editor · *Today* pass

1. As the seed editor, find the tutorial under review on the Dashboard (or Admin › Tutorials › In review) and choose Review.
2. Read it, then choose Approve this version.

**Expected:** The review page shows the pinned version read-only, with its number, and can't be edited. After step 2 the status is approved.

### TC-PUB-06 An action on a tutorial in the wrong status

*Proves* PUB-2, PUB-3 · *Run* auto, J-5 and API tests · *As* editor · *Today* pass

1. As two editors in two browsers, open the same review page. One requests changes; then the other approves.

**Expected:** The second action is refused, and its toast shows the server's reason ("Tutorial must be 'in_review' to perform 'approve'"); nothing changes. *Changes with* API 1.0.0 (A-8): a wrong-state action gets `409` with the problem type `invalid-transition`, instead of `422`.

### TC-PUB-07 Authors and learners can't review

*Proves* PUB-2, PUB-3 · *Run* auto, API tests · *As* author, student · *Today* pass

1. As the seed author, then the seed student, call approve, request changes, publish, unpublish and archive on a tutorial in a status that allows each.
2. As the author, open `/review/<id>`.

**Expected:** Every call is refused (`403`). Step 2 opens Home instead of the review page (APD section 8; *changes with* F-3: the "You don't have access" page).

### TC-PUB-22 Send back an approved tutorial

*Proves* PUB-2 · *Run* auto, API tests · *As* editor, admin · *Today* pass

1. As an editor, request changes to a tutorial that is approved but not published. As an admin, publish it.

**Expected:** Step 1 makes it a draft without an approved version. The publish is refused (`409`) until it has been reviewed again.

### TC-PUB-23 The author takes back what they submitted

*Proves* PUB-1 · *Run* auto, API tests · *As* author, editor · *Today* pass

1. As the author, submit a tutorial, then choose Take back on the Dashboard. Correct it, save it and submit it again.
2. As an editor, approve it. As the author, take it back again (through the API).

**Expected:** Step 1 makes it a draft, and the corrected version is the one under review. In step 2 the second attempt is refused (`409`): once it is approved, an editor or admin sends it back. Nobody but the author can take it back (`403`).

## PUB-3 Publish, unpublish, archive

### TC-PUB-08 An admin publishes an approved tutorial

*Proves* PUB-3, PUB-4 · *Run* auto, J-5 · *As* admin, anonymous · *Today* pass

1. As an admin, open the approved tutorial's review page and choose Publish this version.
2. As a signed-out reader, find it on Learn and in search, and open it.

**Expected:** The status is published. Readers see exactly the approved version.

### TC-PUB-09 Editors can't publish

*Proves* PUB-3 · *Run* auto, API tests · *As* editor · *Today* pass

1. As the seed editor, publish an approved tutorial and unpublish a published one (through the API).

**Expected:** Both refused (`403`). The editor's screens offer neither action.

### TC-PUB-10 Unpublish

*Proves* PUB-3, PUB-4 · *Run* auto, J-5 · *As* admin, anonymous · *Today* pass, with FLOW-5

1. As an admin, unpublish the tutorial from TC-PUB-08 (Admin › Tutorials or the Dashboard).
2. As a signed-out reader, reload it; search for it.

**Expected:** The status is draft. Readers no longer find it on Learn, and its address shows "That tutorial isn't available." A search made in the last minute may still list it: search keeps its answers that long.

### TC-PUB-11 Archive from any status

*Proves* PUB-3 · *Run* auto, J-5 · *As* admin · *Today* pass

1. As an admin, archive one tutorial in each status: draft, in review, approved, published.

**Expected:** Admin › Tutorials asks before each. Each becomes archived and leaves readers' view. An archived tutorial can't be submitted, approved or published.

### TC-PUB-21 Bring an archived tutorial back

*Proves* PUB-3, PUB-4 · *Run* auto, API tests · *As* admin, editor · *Today* pass

1. As an editor, then an admin, bring back a tutorial that was published when it was archived.

**Expected:** The editor is refused (`403`). It becomes a draft; readers get it again only after a new review.

## PUB-4 Only reviewed content reaches readers

### TC-PUB-12 Saving during review doesn't change what readers get

*Proves* PUB-4 · *Run* auto, J-5 · *As* author, editor, admin, anonymous · *Today* pass

1. The author submits version *n*. While it's in review, the author saves again (version *n*+1).
2. The editor approves; the admin publishes.
3. A signed-out reader opens it and searches for a word that is only in version *n*+1.

**Expected:** The reader sees version *n*, and the search doesn't find the word from *n*+1 (ADR-0009).

### TC-PUB-13 Settings outside the page tree on a published tutorial

*Proves* PUB-4 · *Run* auto, J-10 · *As* author, anonymous · *Today* pass since PR #60

1. On a published tutorial, as its author, change its fonts (Fonts in the builder).
2. As a signed-out reader, reload it.

**Expected:** The change is refused, and the reader still sees the reviewed fonts. Once a tutorial is submitted, only editors and admins change its fonts and details, live at once (decided 2026-12-18).

## PUB-5 Push fixes live

### TC-PUB-14 An editor pushes a fix live

*Proves* PUB-5 · *Run* auto, J-6 · *As* editor, anonymous · *Today* pass

1. As the seed editor, open a published tutorial in the builder, fix a typo and save.
2. Choose Push live.
3. As a signed-out reader, reload it.

**Expected:** The status stays published, and readers and search get the fixed version at once.

### TC-PUB-15 Authors can't push live

*Proves* PUB-5 · *Run* auto, J-6 and API tests · *As* author · *Today* pass, with FLOW-11

1. As the seed author, open their own published tutorial, save a change and choose Push live (the button is shown to authors today: FLOW-11).

**Expected:** Refused (`403`); readers keep the reviewed version. *Changes with* APD default C-3: the button isn't shown to authors.

## PUB-6 Who may edit

### TC-PUB-16 An author edits only their own tutorials

*Proves* PUB-6 · *Run* auto, J-5 · *As* author · *Today* pass, with FLOW-11

1. As an admin, create a tutorial. As the seed author, open `/dashboard`.
2. Open the admin's tutorial in the builder by its address (or Edit on its published page).

**Expected:** The Dashboard lists only the author's own tutorials. Step 2 ends on the Dashboard with "Could not open builder", and nothing can be saved to that tutorial (`403` from the API). *Changes with* APD default C-3: Edit isn't shown on others' tutorials.

### TC-PUB-17 Editors and admins edit any tutorial

*Proves* PUB-6 · *Run* auto, J-5 · *As* editor, admin · *Today* pass

1. As the seed editor, open the seed author's draft in the builder, change it and save. Repeat as an admin.

**Expected:** Both can open, change and save it.

## PUB-7 Workflow record

### TC-PUB-18 See who did what

*Proves* PUB-7 · *Run* auto, J-15 · *As* admin · *Today* fail (DATA-11)

1. After TC-PUB-01 to TC-PUB-14, as an admin, open Admin › Audit log.

**Expected:** Every step is listed with who did it, when, the tutorial, and the change of status (from → to) with the version, newest first. Today the page reads the notifications collection, which records no actor and only submissions, approvals, publishing and unpublishing; request changes, archive and push live are missing (Data Schema DATA-11; decided by D-3: an `audit_log` collection).
