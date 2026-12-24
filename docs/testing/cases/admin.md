# Test cases: administration

Cases for PRD section 6.12 (ADM-1 to ADM-6). Invitations and sign-up settings are in [accounts.md](accounts.md); the workflow record (PUB-7) is in [publishing.md](publishing.md). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## ADM-1 People and roles

### TC-ADM-01 List and find people

*Proves* ADM-1 · *Run* auto, J-15 · *As* admin · *Today* pass

1. As an admin, open Admin › Users. Filter by each role; search for the seed student by name and by e-mail.

**Expected:** Every seed user is listed with role, status and when last seen; the counts per role match. Each filter and search shows only matching people; a search with no match says "No users found".

### TC-ADM-02 Change a role

*Proves* ADM-1 · *Run* auto, J-15 · *As* admin, student · *Today* pass

1. Change the seed student's role to author and confirm.
2. As that person, reload the site, sign in again, and open `/dashboard`.

**Expected:** "Role updated"; the list shows the new role. The change signs the person out everywhere: at once on a reload, within 15 minutes on an open page. After signing in again they can open the Dashboard and create a tutorial.

### TC-ADM-03 Deactivate someone

*Proves* ADM-1, ACC-3 · *Run* auto, J-15 · *As* admin, student · *Today* pass, with FLOW-12 and FLOW-14

1. Deactivate the seed student, confirming "Deactivate user?".
2. As the student, try to sign in; in a browser where they were already signed in, reload, or wait up to 15 minutes.

**Expected:** "User deactivated"; the list shows them as inactive. The student can't sign in (the page shows "Invalid email or password": FLOW-12) and their open session is over (silently today: FLOW-14).

### TC-ADM-04 Delete someone

*Proves* ADM-1 · *Run* auto, J-15 · *As* admin · *Today* pass, with DATA-7

1. Delete an author who wrote a published tutorial, confirming "Delete user?".
2. As a signed-out reader, open that tutorial.

**Expected:** "User deleted". Their personal data is erased; their tutorials stay published under a minimal byline, and their progress, notifications and votes are removed (Data Schema D-2). Today the whole account record goes, so the byline is empty (DATA-7); polls don't store votes yet. `services/tutorial-svc/tests/api/test_deleted_account.py` and its namesakes in user-svc and notif-svc check the records.

### TC-ADM-05 Only admins manage people

*Proves* ADM-1, ADM-2 to ADM-6 · *Run* auto, API tests · *As* editor, author, student · *Today* pass, with FLOW-4

1. As the seed editor, the author and the student, call the user, settings, theme, track, lock and analytics admin routes, and open `/admin/users`.

**Expected:** Every call is refused (`403`), and the pages send the person to Home (APD section 8). The editor still sees links to admin-only pages in the sidebar today (FLOW-4).

## ADM-2 Theme and fonts

### TC-ADM-06 Change the brand colour

*Proves* ADM-2 · *Run* auto, J-15 · *As* admin, anonymous · *Today* pass

1. As an admin, in Admin › Theme, choose another brand colour (a preset, then a custom one) and save.
2. Type a colour that is too light, such as `#3b82f6`, then use the shade offered.
3. As a signed-out reader, reload the home page, Learn and a tutorial.

**Expected:** The new colour is used for links, buttons and accents across the site, Vuetify's components and charts included. A colour under 4.5:1 against white or the page can't be saved (`422` from the API too), and the page offers the nearest shade that passes. The unit and API tests of the rules are `frontend/src/utils/brandTheme.spec.ts` and `services/settings-svc/tests/api/test_settings.py`.

### TC-ADM-07 Change the corner radius and the site font

*Proves* ADM-2 · *Run* auto, J-15 · *As* admin, anonymous · *Today* pass

1. In Admin › Theme, set a larger corner radius and another site font; save.
2. As a reader, reload the home page and a tutorial.

**Expected:** Cards, buttons and inputs use the new radius, and text uses the new font. Chips and tags are never rounder than 4 px. Headings stay in Inter Tight, and a tutorial with fonts of its own keeps them.

### TC-ADM-08 Manage font pairings

*Proves* ADM-2, BLD-5 · *Run* auto, J-15 · *As* admin, author · *Today* pass

1. As an admin, in Admin › Settings › Font pairings, add a pairing (a heading and a body font) and edit an existing one.
2. As the seed author, open Fonts in the builder.

**Expected:** The new and edited pairings are offered to the author and apply as in TC-BLD-11. A pairing with a font TechLearn no longer offers is marked in the list and not offered.

## ADM-3 Site name, description and banners

### TC-ADM-09 Change the site name and description

*Proves* ADM-3 · *Run* auto, J-15 · *As* admin, anonymous · *Today* fail (TPF-5)

1. As an admin, in Admin › Settings, change the site name and description; save.
2. As a signed-out reader, reload the home page; look at the browser tab and a link preview.

**Expected:** The new name appears in the header, the footer and the browser tab, and the description in the home page's search description. Today they are saved, but nothing in the app shows them (TPF-5).

### TC-ADM-10 Change the home-page banners

*Proves* ADM-3, READ-2 · *Run* auto, J-15 · *As* admin, anonymous · *Today* pass

1. In Admin › Settings › Banners, change one slide's title, image and link (one pointing to a tutorial, one to a product); save.
2. Try to save with one slide removed.
3. As a signed-out reader, reload the home page.

**Expected:** Step 1 saves. Step 2 is refused ("Exactly 5 banner slides required"). In step 3 the home page shows the new slide, and its link opens its target.

## ADM-4 Tracks

### TC-ADM-11 Create, edit, order and delete tracks

*Proves* ADM-4, READ-2 · *Run* auto, J-15 · *As* admin, anonymous · *Today* pass, with TPF-1

1. As an admin, in Admin › Tutorials › Tracks, add a track with a name, colour and description; edit another; move one up; delete one with no tutorials.
2. As a signed-out reader, reload the home page.

**Expected:** The home page's tracks section shows the tracks in the new order, with the new names and colours, and without the deleted one. A tutorial's track is typed as free text when it is created and isn't chosen from these tracks (TPF-1), so a new track only gathers tutorials whose track text matches.

## ADM-5 Editing locks

### TC-ADM-12 See and force-release editing locks

*Proves* ADM-5, BLD-9 · *Run* auto, J-7 · *As* admin, author, editor · *Today* fail (FLOW-20)

1. As the seed author, open a draft in the builder.
2. As an admin, open Admin › Overview (and Admin › Tutorials › Locks).
3. Choose Force release. Then, as the seed editor, open the tutorial in the builder.
4. Wait until the author's builder renews the lock (up to 5 minutes; clock control in the test).

**Expected:** Step 2 lists the lock with the tutorial, who holds it and since when. After step 3 the lock is gone from the list and the editor gets it. In step 4 the author's builder says it lost the lock and stops editing, and the author is notified (TC-NTF-06). Today, if the editor hasn't taken the lock first, the author's builder silently takes it back at its next renewal (FLOW-20).

## ADM-6 How tutorials are used

### TC-ADM-13 See readers, progress, completions and time

*Proves* ADM-6 · *Run* auto, J-15 · *As* admin · *Today* pass, for signed-in learners

1. After the learning cases (TC-LRN-04 to TC-LRN-07), as an admin, open Admin › Analytics. Switch the range between 7, 30, 90 and 365 days.

**Expected:** "Learning analytics" shows the completion rate and total reading hours, and the "Tutorial performance" table lists each tutorial with its track, status, readers, average progress, completions and hours, matching what the seed students did. A range with no reading says "No data for this range".

### TC-ADM-14 Anonymous reading is counted

*Proves* ADM-6, PRD M-4 · *Run* auto, J-15 · *As* anonymous, admin · *Today* not built (ADM-6 partial)

1. In three fresh browsers, accept the visitor-counting consent and read a tutorial signed out; in a fourth, decline it and read.
2. As an admin, open Admin › Analytics.

**Expected:** Three more readers are counted for the tutorial, and the declined visit is counted as a visit only (Data Schema D-10; Security SD-13). Today anonymous reading isn't counted.
