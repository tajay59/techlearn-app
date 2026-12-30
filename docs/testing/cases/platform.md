# Test cases: product qualities

Cases for PRD section 6.13 (PLT-1 to PLT-4), and the browser checks of TRD CMP-1 to CMP-3. Speed and capacity (TRD PERF and CAP) are measured by the load tests in the [Test Strategy](../../TEST_STRATEGY.md), not by these cases. The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## PLT-1 Reading is free

### TC-PLT-01 Nothing a reader needs is behind an account

*Proves* PLT-1, READ-1, LIVE-4 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, open every published seed tutorial, the home page, Learn, search and the shop.

**Expected:** Every page and every block's content is readable. Quizzes can be answered. The only prompts to sign in are to save a quiz score and to vote in a poll (TC-LRN-12, TC-LRN-13); progress is still kept on the device (TC-LRN-01). No page mentions a price for reading, a trial or a subscription.

## PLT-2 Embedded content can't act as TechLearn

### TC-PLT-02 An HTML embed can't reach the reader's account

*Proves* PLT-2, BLK-1 · *Run* auto, J-4 (security checks) · *As* author, student · *Today* pass

1. As the seed author, add an HTML embed whose script tries, and prints the result of each: reading `document.cookie`, `localStorage` and `parent.document`; calling `fetch('/api/v1/auth/me')` and `fetch('/api/v1/progress')`; setting `top.location`; and, for another site, calling `fetch`, loading a picture, opening a link and setting `location.href`. Add a second embed with a `#section` link and a picture from TechLearn's media.
2. Publish it. As the seed student, signed in, open it.
3. Inspect the frame's attributes.

**Expected:** Every attempt fails: the frame has an opaque origin, so no TechLearn cookie, storage or page is reachable, and the API calls carry no session (`401`). The page doesn't navigate. The frame has `sandbox="allow-scripts"` and nothing else, and the builder offers no way to change it. Nothing reaches the other site, and it never opens in the frame (Security SD-3). In the second embed the link scrolls and the picture shows. Test the built site behind nginx, whose policies do this; last checked by hand on 2026-12-21 in Chromium, Firefox and WebKit, with the shipped pages and `nginx.conf`.

### TC-PLT-03 A simulation frame is held to the same limits

*Proves* PLT-2, BLK-1 · *Run* auto, J-4 (security checks) · *As* author, anonymous · *Today* pass

1. Save simulation blocks pointing at an `https` page on a site that isn't on the admin's list, at an `http` page, and at a TechLearn page.
2. Add the first site to the list, save the block again, and take the site off the list.
3. Publish; open the tutorial as a reader and inspect the frame.

**Expected:** Step 1 is refused each time (422, Security SD-7). In step 3 the page loads with `sandbox="allow-scripts allow-forms"` and `referrerpolicy="no-referrer"`, never `allow-same-origin`: a tutorial saved while its site was allowed keeps showing it until it is next saved. (The PRD's PLT-2 note describes an older build; this case is the current behaviour.)

### TC-PLT-04 Text from authors can't run scripts in the page

*Proves* PLT-2 · *Run* auto, API tests and J-4 · *As* author, anonymous · *Today* pass since PR #60

1. As the seed author, put `<img src=x onerror=alert(1)>` and `<script>alert(1)</script>` into a paragraph, a callout, a table cell, a quiz question, a heading and the tutorial's title.
2. Open the tutorial as a reader; then again with requests to `cdn.jsdelivr.net` blocked.

**Expected:** The markup is shown as text or removed; no script runs, either time.

## PLT-3 Accessibility

### TC-PLT-05 No serious accessibility faults on any page

*Proves* PLT-3, TRD CMP-3 · *Run* auto, every journey (axe) · *As* every role · *Today* fail (DES-18)

1. Every page the end-to-end suite visits is checked with axe-core for WCAG 2.1 AA.

**Expected:** No serious or critical violation that isn't on the committed list of known problems (Test Strategy TD-3); the list only shrinks. Today the list has one rule on two pages: the links of the tutorial cards on Home and Learn (DES-18).

### TC-PLT-06 Everything can be done with the keyboard

*Proves* PLT-3, TRD CMP-3 · *Run* manual (before a major release) · *As* anonymous, student, author · *Today* fail (TPF-25)

1. Without a mouse: sign up, sign in, search, open a tutorial, open its tabs and accordion, answer its quiz, and sign out.
2. As an author: create a tutorial, add and move a block, change its text, save and submit.

**Expected:** Every control can be reached with `Tab` in a sensible order, shows a visible focus ring, and works with `Enter` or `Space`; dialogs keep the focus inside and give it back when closed; nothing traps the focus. Today moving a block needs a mouse (TPF-25).

### TC-PLT-07 A screen reader can read a tutorial and take a quiz

*Proves* PLT-3, TRD CMP-3 · *Run* manual (before a major release) · *As* anonymous, student · *Today* not yet checked

1. With NVDA and Firefox (or VoiceOver on an iPhone), open the home page and the every-block tutorial; move by headings; read the table, the image's alt text and the code; answer the quiz.

**Expected:** The page has one main heading and headings in order; images are announced by their alt text; the table is read as a table; buttons and fields have names; the quiz's result is announced when it appears; live values don't interrupt continuously.

### TC-PLT-08 Motion can be reduced

*Proves* PLT-3 · *Run* auto, J-1 (reduced-motion setting) · *As* anonymous · *Today* pass since 2026-12-20

1. With the browser's "reduce motion" setting on, open the home page and a tutorial with a hero block.

**Expected:** The banner doesn't advance by itself (or can be paused with the keyboard), and entrance animations are off.

## PLT-4 Our own server

### TC-PLT-09 Pages load nothing from other sites by default

*Proves* PLT-4 · *Run* auto, J-1 (network log) · *As* anonymous · *Today* pass since #51

1. Signed out, with no optional extras configured (no R2 or CDN), open the home page, Learn, search, the shop, and a tutorial with live-data blocks but no embeds, videos from other sites or simulations. Record every network request.

**Expected:** Every request goes to TechLearn's own address. Fonts and icons come from TechLearn too, since #51 (Design Brief DES-5; checked on 2026-12-21 against the local stack: the home page, Learn, search, the shop, sign-in and 12 tutorials made no request to another site).

### TC-PLT-12 The API reference is public and loads nothing from other sites

*Proves* PLT-4 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, follow "API" at the foot of the home page. Open a service, the events, the guide and the changelog.
2. On the service's page, use "Skip to content" with the keyboard. Then click a text further down.
3. Open `/developers` and `/developers/`.

**Expected:** Each page opens without an account and names the contract's version. The service's page lists its operations and who may use each; the events page lists the topics. The skip link moves the focus to the content, which stays as it was; the click doesn't, so Tab goes on from the text. Both short addresses lead to the overview. No request goes to another site, and the browser reports nothing that the page's policy refused.

### TC-PLT-10 Readers' data stays on the server

*Proves* PLT-4 · *Run* manual (with each change to storage or e-mail) · *As* admin · *Today* pass

1. On the production server, list where personal data is stored and sent: MongoDB, Redis, the uploads volume, the backups, the SMTP provider, and any optional extra configured.

**Expected:** Personal data is stored only on the server and in its encrypted backups; it is sent only to the services the Privacy Policy names (the e-mail provider; R2 only when configured).

## When a part is down

### TC-PLT-14 Readers go on reading while a part is down

*Proves* TRD AVL-5 · *Run* auto, fault test (`e2e/tests/faults.spec.ts`) · *As* anonymous, student · *Today* pass

Once for each part of the stack that reading doesn't need: Kafka, mqtt-svc, notif-svc, search-svc and the Celery worker; and Redis, the cache, the accounts, assets, settings and shop services, the Celery timer and Mosquitto.

1. Stop the part. As someone without an account and as a signed-in student, open a published tutorial with a picture, a live value and a quiz; read it and answer the quiz.
2. Do something that needs the part, where that is possible: submit a tutorial for review, upload a video.
3. Start the part again, and use what it does.

**Expected:** Step 1 works as if nothing were wrong, without a wait of five seconds or more (three without the cache); only what the part itself does is missing. After step 3 everything works again without anyone's help: what was done in step 2 is made up for (the editor is notified, the video converted), and nobody was signed out.

**Results of 2026-12-25:** all fourteen parts pass, after the fixes of TPF-22 and TPF-23. The longest wait for a page was 2.4 seconds without auth-svc, 1.0 without the cache and half a second without any other part. Before the fixes it was about 12 seconds without auth-svc, and up to 16 without the cache on a busy computer.

## Browsers and devices

### TC-PLT-11 The supported browsers

*Proves* TRD CMP-1, CMP-2 · *Run* auto (Chromium on pull requests; Firefox and WebKit on `main`); manual before a major release · *As* every role · *Today* pass

1. Run the end-to-end suite in Chromium, Firefox and WebKit (Test Strategy TD-7).
2. Before a major release, run the manual pass (Test Strategy section 9.4) once in each browser family: Chrome or Edge, Firefox, Safari on a Mac, Safari on an iPhone, and Samsung Internet or Chrome on Android.

**Expected:** The suite passes in all three engines. In the manual pass nothing is broken or unusable in any family, from 360 px wide up.

## Updates of the site

### TC-PLT-13 An open tab says when it needs a reload

*Proves* TRD AVL-5 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. With a page open, have the browser fail to load a part of the app, as it does after an update of the site.
2. Look at the notice at 1,280, 390 and 320 px wide. Choose "Not now", then let it happen again and choose "Reload".

**Expected:** A notice at the bottom says that part of the page couldn't be loaded and offers a reload. It fits every width, and its buttons are at least 44 px high. "Not now" closes it; "Reload" loads the page again.
