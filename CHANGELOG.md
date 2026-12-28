# Changelog

Every release of TechLearn that has reached production, newest first, and the changes waiting for the next one. The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). Version numbers follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html), with the rules in [Versions](#versions) at the end of this file.

- **Release notes.** Each release opens with a short paragraph for authors, editors and admins, saying what changed for them. When a release changes something people will notice, an admin can post that paragraph as a site banner.
- **Changes waiting for the next release** are in [changelog.d/](changelog.d/), a file per pull request; the release joins them in under *Unreleased* first.
- **The lists** below the paragraph are for developers and for whoever deploys. *Upgrade* says what to do on the server for that release; the other headings are Keep a Changelog's.
- **A release** is a git tag `vX.Y.Z`. Its images are `ghcr.io/tajay59/techlearn-<name>:X.Y.Z`: the `sha-<commit>` images that CI built and tested, re-tagged. The server's `TECHLEARN_TAG` names the release it runs. How to make one: deployment.md, "Release".
- **The API and the events** have their own contract version. Changes to the contract are also listed in [docs/api/CHANGELOG.md](docs/api/CHANGELOG.md).

## [Unreleased]

## [0.15.1] - 2026-12-28

Images `0.15.1` · [app#139], [app#141] · API and events: contract 0.12.0

**Release notes.** Older pages can be edited in the builder again: accordions, pictures and videos stay as they were. A request that is too large is refused at once, with a sentence that says what to do.

### Upgrade

- **From 0.15.0**, which production runs: nothing to add to `.env`, and Kong needs no restart. Deploy as usual, `git fetch -q --tags && bash <(git show v0.15.1:scripts/deploy/deploy.sh) 0.15.1`. From an older version, do the *Upgrade* steps of the versions in between too.
- The database doesn't change, so going back with `deploy.sh --rollback` works. Don't edit older pages in the builder while 0.15.0 runs again.
- A page to save may be 2 MB from now on, any other request 1 MB, and uploads keep their limits. To see whether a stored page is larger, run this from `/opt/techlearn` before the deploy; it only reads, and should print nothing:

  ```sh
  docker exec techlearn-mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin techlearn --eval "db.versions.aggregate([{ \$project: { tutorial_id: 1, version_number: 1, bytes: { \$bsonSize: \"\$page_tree\" } } }, { \$match: { bytes: { \$gt: 1800000 } } }]).forEach(v => print(v.tutorial_id, v.version_number, v.bytes))"'
  ```

### Changed

- A request's body may be at most 1 MB, and a page to save 2 MB. A larger one gets a 413 with a sentence that says so, before a service reads it. Uploads keep the limits of their kind of file.

### Fixed

- Opening a page made with an older version number in the builder no longer empties its accordions or loses its pictures' and videos' addresses. Opening a page that was saved like that puts its pictures, videos and code blocks right; publish it again for readers to see it. Pages that readers see were never changed by opening them.

## [0.15.0] - 2026-12-26

Images `0.15.0` · [app#132], [app#133], [app#134], [app#135] · API and events: contract 0.11.0

**Release notes.** My Learning lists the tutorials you have started and finished again. Saving in the builder no longer fails now and then with "The site is busy". Developers can read about the API at the foot of every page, under "API".

### Upgrade

- **From 0.14.0**, which production runs: nothing to run before the deploy, and nothing to add to `.env`. Deploy as usual, `git fetch -q --tags && bash <(git show v0.15.0:scripts/deploy/deploy.sh) 0.15.0`. From an older version, do the *Upgrade* steps of the versions in between too.
- Kong's settings didn't change since 0.14.0, so it needs no restart.
- The database doesn't change, so going back with `deploy.sh --rollback` works. My Learning is then empty again until the next deploy; nothing is lost.

### Added

- The API reference is public, at `/developers/api/`, linked from the foot of the pages: every service's operations with who may use them, the events, a guide to signing in, errors and paging, the change policy and the changelog. (P1-23)

### Fixed

- API reference: "Skip to content" goes to the content on the services' and events pages, `/developers/` leads to the reference, and the texts name only what the pages show. (P1-23)
- A save or another change no longer fails now and then with "The site is busy" when it comes about 5 seconds after the one before: the services keep their idle connections open longer than the gateway uses them.
- The message for an e-mail address that isn't valid says what is wrong in one sentence, such as "An email address must have an @-sign."
- Leaving a page while its PDF is still loading no longer logs an error.
- My Learning lists the tutorials you have started and finished again. It said "No tutorials started yet" to everyone. When the list can't be loaded, the page now says that instead.

## [0.14.0] - 2026-12-24

Images `0.14.0` · [app#125], [app#126], [app#127], [app#130] · API and events: contract 0.10.0

**Release notes.** Error messages now say what is wrong, field by field, and who is editing a tutorial that is locked. Admin > Users, Admin > Tutorials and the Dashboard show everything, not only the first 200. Annotated code can be read on a phone, and the builder's top bar fits a small laptop's screen. The Learn page lists the tracks, so a category without a track no longer shows there. Admins: the welcome e-mail is gone; only accounts made with a password got it, and people are invited instead. Pages that were open during the update need to be reloaded.

### Upgrade

- **From 0.13.0**, which production runs: nothing to run before the deploy, and nothing to add to `.env`. Deploy as usual, `git fetch -q --tags && bash <(git show v0.14.0:scripts/deploy/deploy.sh) 0.14.0`, then restart Kong (the next bullet). From an older version, do the *Upgrade* steps of the versions in between too.
- **After the deploy, restart Kong** so that it reads the new `kong/kong.yml`: from `/opt/techlearn`, `docker compose restart kong` (plain `docker compose`, no `-f`). `deploy.sh` recreates only containers whose definition changed, and Kong's didn't. Until then the gateway's own errors, such as "too many requests", keep the old format, and the site shows a general message for them. Do the same after a rollback.
- The site and the services change together. A page that was open before the deploy still speaks the old API: some of its lists and messages fail until it is reloaded. Work in the builder is kept on the device meanwhile.
- The database doesn't change, so going back with `deploy.sh --rollback` works.
- Anything outside TechLearn that uses the API must follow docs/api/CHANGELOG.md, contract 0.10.0: errors, lists and some addresses are different.

### Changed

- Error messages say what is wrong, field by field, and who is editing a locked tutorial. The services and the gateway answer every error in one standard format (problem details). (P1-23)
- Every list of the API comes in pages of the same shape. (P1-23)

### Removed

- API routes and events that nothing used: `POST /users`, `GET /users/me`, `GET /tutorials/categories`, `GET /mqtt/latest`, and the events about uploads and shop products. (P1-23)
- The welcome e-mail. Only accounts that an admin made with a password got one, and admins invite people instead. (P1-23)

### Fixed

- Annotated code can be read on a phone: the notes are under the code, where they used to stand beside it and leave it no room. (BLK-1)
- The builder's top bar fits a 1,280 px window, with the whole of "Submit for Review" and the tutorial's title in sight. On smaller windows Edit, Preview and Mobile are icons, whose names show when you point at them. (Design Brief DES-19)
- Asset library in the builder:
  - Cancel can be seen in the message that a file is in use, and in the list view; it was white on white.
  - The question before a delete says that the file goes to the trash and an admin can restore it for 7 days, where it said it couldn't be undone.
- The settings of the MQTT value and gauge blocks show the number of decimals that readers get. For a new value block they said 1 where readers got 2.
- Admin > Users, Admin > Tutorials and the Dashboard show everything, not only the first 200, and the version history the newest 500 versions, not 50. (P1-23)
- The admin home page counts files, and counts past 200. (P1-23)

## [0.13.0] - 2026-12-23

Images `0.13.0` · [app#104], [app#105], [app#106], [app#107], [app#108], [app#109], [app#110], [app#111], [app#112], [app#113], [app#114], [app#115], [app#116], [app#117], [app#118], [app#119], [app#120], [app#121], [app#124], [app#128] · API and events: contract 0.9.0

**Release notes.** TechLearn now has **Terms of Use** and a **Privacy Policy**, linked from the site's footer and where people sign up. Authors can see their own tutorials on the Dashboard, move their own unused files to the trash, and see who is editing a tutorial that is locked. The builder is safer with unsaved work: a block added, moved or removed just before a crash, or a change made while a save is under way, is no longer lost. Photos taken with the phone held upright show the right way up, new PDFs get a picture of their first page, and searching the asset library by name works again. Admins: deleting an account now also deletes the person's progress, notifications and e-mail records, and leaves their published tutorials online.

### Upgrade

- **From 0.12.0**, which production runs: nothing to run before the deploy, and nothing to add to `.env`. Deploy as usual, `git fetch -q --tags && bash <(git show v0.13.0:scripts/deploy/deploy.sh) 0.13.0`. Kong's settings in the Compose file changed, so the deploy starts it again by itself; nothing needs a restart afterwards. From an older version, do the *Upgrade* steps of the versions in between too.
- When they start, the services make their new indexes. From then on MongoDB deletes notifications older than 12 months and records of sent e-mails older than 90 days.
- After the deploy, turn the photos that were uploaded before and lie on their side. From `/opt/techlearn`, see which they are, then turn them:

  ```sh
  docker exec -i -u 10001 techlearn-asset-svc python - < scripts/migrations/0003-photo-rotation.py
  docker exec -i -u 10001 techlearn-asset-svc python - --apply < scripts/migrations/0003-photo-rotation.py
  ```

  It makes the copies shown on pages again from the file as uploaded, which it never changes. It can be run again at any time. Someone who has seen a photo before may keep seeing the old copy until their browser's cache is cleared.
- Every service's log has a new format (under *Changed*): anything that searches the logs for the old text needs the new event names.
- Going back with `deploy.sh --rollback` works, with one exception: once a deleted product's part number has been used again, 0.12.0's shop-svc can't start, because it wants every number to be unique, deleted products included. Before going back, change one of the two numbers.

### Added

- An admin can submit a tutorial or a series for review when its author's account has been deleted, so it can still be corrected and published again. Until now such work could never leave draft. (Data Schema 13.3)
- A Terms of Use page (`/terms`): who can have an account (16 or older, younger learners by invitation), the licences of the tutorials, what authors agree to, safety and contact. The footer links to it, and the sign-up and invitation pages say that joining means agreeing to it. (P1-10, Security SD-12; PRD PLT-7's wording)
- A Privacy Policy page (`/privacy`): what is stored about readers and account holders, why, for how long, who receives it, and how to get a copy or have it deleted. The footer, the sign-up page and the invitation page link to it. (Security SD-4; PRD PLT-5)
- Authors can move their own files to the trash when nothing uses them. The file is looked for in every saved version, cover, series, track and shop product and in the site's settings; if it is in use, they are told where. An admin can take it out of the trash for 7 days.
- New PDF uploads get a picture of their first page.
- Browser tests of the first seven journeys: reading, signing up, resetting a password, building with every block, publishing, pushing a fix live, and the editing locks. They run in Chromium, on a computer's and a phone's screen, for every pull request, and in Firefox and WebKit too before a release's images are promoted. Every page they visit is checked for accessibility. `e2e/README.md` says how to run them. (P1-22)
- A test layer for the stack, `docker-compose.test.yml` (a mail catcher, a test broker, HTTPS), and one set of test data, `tests/seed/seed.py`, for the browser tests and the manual pass before a release. (P1-22)
- Read-only tests of the live site, for after a deploy: `npm run test:prod` in `e2e/`. And an issue template, *Release test*, with the manual pass as a checklist. (P1-22)

### Changed

- The frontend is laid out by Prettier (no semicolons, single quotes, 100 columns): run `npm run format` before you push a frontend change; CI and pre-commit check it. ESLint gets `eslint-config-prettier`. Event handlers with more than one statement are arrow functions now, as Vue can't compile them once Prettier drops their semicolons. `.git-blame-ignore-revs` lists the reformatting commits, starting with the Python one. The built site is unchanged but for whitespace that isn't displayed. (CON-2 fixed; CONTRIBUTING CD-1, P1-24 steps 1 and 6)
- ruff also checks for likely bugs (`B`, bugbear) and for a chosen set of security problems (`S`: hard-coded passwords, temp files, `pickle`, `eval`, weak hashes, `verify=False`, unsafe YAML loading, subprocess and shell calls); CI and pre-commit run both. In new code, a `raise` inside an `except` names its cause (`raise ... from exc`) and `zip()` says `strict=`. Ignore a false alarm on its own line, with the reason: `# noqa: S603 - why this call is safe`. Test files are exempt from `S105`, `S106` (a password in the code) and `S603`. Nothing changes in what the services do. `.git-blame-ignore-revs` lists the Prettier commit too. (CONTRIBUTING CC-2, amended; P1-24 step 8)
- Deleting an account in Admin › Users also deletes the person's reading progress, notifications and the records of e-mails sent to them. The tutorials they wrote keep their status, so published ones stay with readers, where they used to be archived. The confirmation says so. (Data Schema 13.3, D-2)
- Notifications are deleted after 12 months, and the records of sent e-mails after 90 days. MongoDB does both by itself from the first start of this release. (Data Schema D-4)
- tutorial-svc's critical files (publishing, versions, locks, page trees and who may edit) are tested to 99%, and CI now holds them at 90% or more. (P1-21 step 1)
- The start-up seeding of settings-svc and shop-svc is tested with many workers racing, restarts and data already in place, and so are both services' routes. CI now holds their critical files at 90% coverage or more. (P1-21 step 3)
- The builder's store is tested to 99% of its branches, and CI now holds it at 90% or more. (P1-21 step 4)
- The sign-in and notification stores have unit tests.
- Typing in the builder is lighter on a large page: its undo history is copied faster.
- asset-svc's critical files (uploads, the library, serving and deleting files) are tested to 99%, and CI now holds them at 90% or more. (P1-21 step 2)
- Every service writes its log as one JSON object per line, where six wrote plain text: `timestamp`, `level`, `logger`, `event`, then the event's own fields, with a traceback in `exception`. The lines of uvicorn, the Celery worker and beat have the same format. `docker compose logs <service>` still shows them; to pick lines out, add `--no-log-prefix` and pipe them through `jq`, for example the warnings and errors of the last day (CON-4, P1-4):

  ```sh
  docker compose logs --no-log-prefix --since 24h tutorial-svc | jq -R 'fromjson? | select(.level != "info")'
  ```

  Without `jq`, `| grep -v '"level": "info"'` does the same, unformatted. Anything that searched the log for the old text needs the new event names, such as `email_sent` or `mqtt_connected`.
- Log lines leave out the query strings of requests, one-time codes, tokens, passwords and e-mail addresses.
- mqtt-svc connects to MongoDB with PyMongo's own async driver, as the other services do, instead of Motor, which MongoDB has deprecated (DEP-7).
- pyright checks the critical Python modules (Test Strategy section 5) in strict mode, everything else in standard mode as before. Such a module's first line is `# pyright: strict`; CI fails if a file listed in `tests/coverage-critical.toml` lacks it, or has a new error. Their 965 strict errors are fixed with real types, and the baseline of known errors falls from 262 to 81, none of them in a critical module. The shared package is marked as typed and has two new names for types, `Database` and `Document` (`techlearn_common.mongo`), and two checks for data of unknown shape, `is_dict` and `is_list` (`techlearn_common.narrow`). Nothing changes in what the services do. (CONTRIBUTING CD-6 and CC-15, amended; P1-21 step 5, P1-24)
- Pictures on public pages are always the web copies. The file as uploaded is for its uploader, editors and admins.
- A JPEG photo of more than 51 million pixels, or another picture of more than 20 million, is refused with the reason.
- The warning before deleting a file in use also names a shop product, a series, a track or the site's settings.
- Events between the services carry an ID, a time and a version, and a service drops an event it has already handled: a slow moment in Kafka no longer sends an e-mail or a notification twice. (P1-23)

### Removed

- Sentry, the error reporting that was built in 0.5.0 and never switched on. Nothing was ever sent to it. `SENTRY_DSN`, `SENTRY_ENVIRONMENT` and the repository variable `SENTRY_DSN_BROWSER` no longer do anything, and the Privacy Policy no longer names it. Errors stay in the containers' logs. (TRD OPS-2 and TQ-1, dropped; P1-19)

### Fixed

- Saving a page that is nested too deeply or is larger than 16 MB is refused with the reason (`422`), where it used to fail as a server error. (Test Strategy section 5)
- Opening a tutorial in the builder at the moment its editing lock ends takes the lock, where it could fail as a server error.
- Adding a font pairing twice at the same moment is refused the second time with "Pairing already exists" (`409`), where it could fail as a server error.
- `PUT /shop/products/{id}` refuses `null` for a detail every product has, such as its name (`422`). It used to be stored, and the shop's list then failed for everyone. The admin page never sends it.
- Home-page banners an admin saves in the moment settings-svc restarts are no longer overwritten when old picture addresses are updated.
- Builder, unsaved work kept on the device (BLD-7):
  - A block that was just added, removed, moved or hidden is in the local copy at once. It used to be missing until the next change, so a crash straight after it lost it.
  - A change made while a save is under way stays unsaved, on the screen and in the local copy. It used to count as saved, so leaving the page lost it without a word.
  - Discarding local edits opens the builder only when the saved version has loaded, and keeps the edits if it doesn't. It could open an empty page, which Save would have stored as the newest version.
  - A save the server accepted is reported as saved in a browser that keeps nothing on the device, where it used to say "Not saved".
  - Typing just before Save no longer turns the page back to unsaved a moment later.
  - Recovered work of an older format is upgraded with its undo history, not only the page.
- Builder, undo (BLD-6): typing followed straight away by another change is a step of its own, and the canvas width can be undone.
- Builder, blocks (BLD-2):
  - Delete in the settings drawer removes a block inside tabs or an accordion. It used to close the drawer and leave the block.
  - A block added after others were removed comes last for readers too, as it does in the builder.
  - Two tabs blocks added in one visit no longer write into each other's settings.
- Builder, editing lock (BLD-9): leaving a tutorial while its lock is being taken or renewed gives the lock back. It could stay taken for 10 minutes, or be reported lost in the tutorial opened next.
- Searching the asset library by name works again; it failed with a server error on MongoDB 9.
- The asset library's total stays the same from page to page, and files of the same size or name are each listed once when sorted by size or name.
- "Where is this file used" and the warning before deleting a file in use name the tutorials. (DATA-3)
- Uploading a video again while the first copy is still being converted, or after that failed, converts it; the new copy used to stay unfinished for good.
- After a retry, the uploader is told whether the video is ready or has failed. (API-21, NTF-6)
- A damaged picture is refused with the reason, where it used to fail as a server error and leave its file behind. A file with a very long extension can be uploaded.
- Browsing the library no longer uses up the 20 uploads a minute.
- A tag of only spaces is refused.
- The part number of a deleted product can be used again.
- A file that couldn't be deleted from the picker says so.
- The storage a trashed file took is free at once, not after a minute.
- A photo taken with the phone held upright is no longer shown on its side. This counts for new uploads; photos uploaded before are turned by the step under *Upgrade*.
- A tutorial opened for the first time no longer says "Resuming at 5%" while it is being read. The label is shown only when an earlier visit stopped part of the way. (LRN-1)
- Authors see their own tutorials on the Dashboard. `GET /api/v1/tutorials` answered them 403, so the list was always empty; it now returns the tutorials they wrote. (PUB-1)
- A message that a page shows while it is still opening, such as "Could not open builder", is no longer lost on a slow connection.
- Builder:
  - The list of components no longer covers the back arrow, the title and the status in the top bar.
  - The preview leaves out hidden blocks, as the reader's page does.
  - Code, annotated code, Mermaid, serial monitor and quiz blocks show a change to their settings at once. They kept showing the old ones until the page was reloaded.
  - Closing the tab gives the editing lock back in Safari too. The tutorial stayed locked for others for up to ten minutes.
  - "Add block" in a tabs block opens the choice of blocks once. From the second tab on, it opened one for every tab visited.
- After a deploy, the API no longer answers 502 for up to ten minutes when a service came back at another internal address. Kong now asks for the addresses again after ten seconds, as nginx does.
- An author who opens a tutorial that an editor or admin is editing sees who has it and since when, instead of "Could not open builder".
- Save can't be pressed again while a save is under way.
- When an earlier version can't be restored, the builder says why.
- An address or request with an ID that isn't well formed gets "not found" everywhere, instead of a server error in some places. (P1-23)
- Times show in the reader's own time zone everywhere. Some were hours off, such as when a version was saved. (P1-23)

## [0.12.0] - 2026-12-22

Images `0.12.0` · [app#98], [app#99], [app#100], [app#101], [app#102] · API and events: contract 0.8.0

**Release notes.** Deleting a tutorial now also deletes its versions, its readers' progress, the notifications about it and its editing lock. In the builder, the block palette stays covered until the tutorial is open, so a block can no longer be added and then lost. On the MQTT admin page, a broker whose sensors are quiet no longer shows as disconnected.

### Upgrade

- **From 0.11.0**, which production runs: nothing to run before the deploy. Deploy as usual, `git fetch -q --tags && bash <(git show v0.12.0:scripts/deploy/deploy.sh) 0.12.0`. Kong, nginx and the Compose files are unchanged, so nothing needs a restart afterwards. From 0.10.0, restart Kong after this deploy too, as 0.11.0's Upgrade says.
- After the deploy, remove what earlier deletions of tutorials left behind. From `/opt/techlearn`, see what would go, then remove it:

  ```sh
  docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0002-tutorial-orphans.py
  docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0002-tutorial-orphans.py
  ```

  It removes only versions, progress and notifications whose tutorial no longer exists, and it can be run again at any time. Run it again whenever tutorial-svc logs `tutorial_cleanup_failed`, which means a delete's clean-up stopped part way. A lock left behind expires by itself.

  `--apply` changes figures people see: Admin › Analytics stops counting the readers of deleted tutorials (its "Unknown" rows go), and readers' profiles leave deleted tutorials out of their totals. Each delete from now on does the same. If the current figures matter, note them first.
- Going back with `deploy.sh --rollback` works: what the clean-up removed belonged to tutorials that no longer exist, and 0.11.0 doesn't need it. A tutorial deleted while 0.11.0 runs leaves its data behind again; run the clean-up again once 0.12.0 is back.

### Changed

- Every Python file is laid out by `ruff format`, and ruff now also sorts imports (`I`) and asks for the current Python's syntax (`UP`, target Python 3.15); CI and pre-commit check both. Before you push a Python change, run `ruff check --fix` and `ruff format`. (CON-3 fixed; CONTRIBUTING CD-1, P1-24 steps 5 and 8)

### Removed

- **gridstack and interact.js**, which nothing in the frontend used. The builder keeps its blocks in one column and moves them with the browser's own drag and drop. The 0.10.0 notes said the builder's grid came from gridstack 14 ([app#2]); it never did, so their grid check tested that block list, which is what authors use.

### Fixed

- **The builder takes no blocks until the tutorial is open.** The palette stayed clickable above the "Opening builder…" screen and the "Tutorial is locked" notice: a block added before the tutorial's page arrived disappeared when it did, and one added under the locked notice went into this browser's unsaved copy. Both screens now cover the palette, and the builder underneath takes no clicks or keys until the tutorial is open.
- **Deleting a tutorial no longer leaves its versions, progress and notifications behind.** They stayed in the database, pointing at nothing, although both delete dialogs say the versions and progress go. They are now deleted with the tutorial, and so is its editing lock, as DATA_SCHEMA 13.4 (D-5) decided. A reader who still has the tutorial open no longer brings their progress back by reading on, and a late event about it no longer brings a notification back. Still to come from D-5: deleting only archived tutorials, removing its asset references, an audit entry and a `tutorial.deleted` event.
- **A broker whose sensors are quiet no longer shows as disconnected** on the MQTT admin page. Its state stayed `connected` only while messages arrived, and lapsed two minutes after the last one; mqtt-svc now keeps it while the connection is open. A lost connection shows `reconnecting` while mqtt-svc keeps trying, as before. (Found in the review of [app#71])

## [0.11.0] - 2026-12-22

Images `0.11.0` · [app#83], [app#90], [app#91], [app#93], [app#94], [app#95], [app#96] · API and events: contract 0.7.0

**Release notes.** Authors can now join tutorials that build one project into a **series**, with a page of its own: a title, a summary, what readers will build, and the parts in order. A series page is reviewed like a tutorial: its author submits it, an editor or admin approves it, and an admin publishes it. Readers find published series on the home page and in search, and each part of a series shows where it stands among the others. The builder, admin and profile pages show their colours again: sliders, switches, tabs, selected buttons and the admin avatar were grey, black or missing.

### Upgrade

- **From 0.10.0**, which production runs: deploy as usual, `git fetch -q --tags && bash <(git show v0.11.0:scripts/deploy/deploy.sh) 0.11.0`, then restart Kong (the last bullet here). If 0.10.0's step 3 isn't finished (MongoDB's feature compatibility version is still `8.0`), finish it after this deploy: do its checks, open the Dashboard's Series list too, and only then raise the version. Until it is raised, `deploy.sh --rollback` can still go back. From 0.9.0, follow 0.10.0's Upgrade steps 1 to 3 (below) with this deploy command instead, restarting Kong straight after it; there is no need to deploy 0.10.0 first.
- **Series:** nothing to run before the deploy. tutorial-svc creates the indexes of the new `series` and `series_versions` collections, and one on `tutorials.series_id`, when it starts. The previous version ignores them, so `deploy.sh --rollback` still works; series made meanwhile are kept but not shown.
- **After the deploy, restart Kong** so it reads the new `/api/v1/series` routes in `kong/kong.yml`: from `/opt/techlearn`, `docker compose restart kong` (plain `docker compose`, no `-f`). `deploy.sh` recreates only containers whose definition changed, and Kong's didn't, so it keeps the old routes until restarted; until then series pages answer "Page not found". Do the same after a rollback.

### Added

- **Series** (PRD section 6.5, SER-1 to SER-10): one project in several tutorials, with a page of its own. Authors create a series from the Dashboard, give it a title, web address, summary, what readers will build, difficulty, track and cover image, and add their tutorials in the order they choose, drafts included; editors and admins can add any author's tutorial. A tutorial is in one series at most.
- A series page is reviewed like a tutorial: its author submits it, an editor or admin approves it or sends it back, and an admin publishes it. Approving it publishes no tutorial: each tutorial is still reviewed and published on its own. Once a series is published, later changes reach readers when an editor or admin pushes them live.
- Readers get a series page at `/series/<address>` listing the parts in order, with the total time; parts not published yet show as "coming soon" and can't be opened. Each published tutorial in a series shows "Part 2 of 7", a link to the series page, links to the previous and next parts, and the earlier parts the reader hasn't finished on this device or account.
- Published series appear on the home page and above the results in search, including a track's search; each of their tutorials is still listed on its own.
- ESLint for the frontend (`npm run lint`, `frontend/eslint.config.mjs`): `eslint-plugin-vue`'s essential rules and typescript-eslint's recommended ones, in CI. It starts at zero errors; the 146 uses of `any` are warnings to replace with real types. [P1-24, CD-1]
- pyright type checks in CI for every service and the shared package, in standard mode. Today's 290 errors are a baseline (`tests/pyright-baseline.json`) that may only shrink: a change that adds one fails. [P1-24, CD-6]

### Changed

- The release tag can be pushed as soon as the release pull request merges: the tag run waits, up to 45 minutes, for `main`'s release run of the same commit to pass, then re-tags its images. Before, it failed if that run hadn't finished.
- `main` is protected: a pull request merges only when its 18 checks have passed, and auto-merge (`gh pr merge --auto --squash`) is on. See CONTRIBUTING CD-2. (CON-1)
- A pull request's changelog entry goes in a file of its own, `changelog.d/<branch>.md`, instead of CHANGELOG.md, so pull requests no longer conflict on it; the release pull request joins them into CHANGELOG.md (`scripts/ci/changelog_fragments.py collect`), and its CI fails if one is left behind. Entries already under *Unreleased* stay. (CONTRIBUTING 4.4, 4.8)
- CI starts the API tests' MongoDB and Redis a second time if the first start fails, after printing their logs.

### Fixed

- The MQTT admin page's latest messages were empty until a topic was picked: the list was always filtered, by no topic. It now shows every topic's messages until one is picked. (Found by ESLint)
- **The builder, admin and account pages show their colours.** Sliders, switches, tabs, selected buttons, progress and `type="warning"` alerts in the block panels, the admin sidebar's selected item and avatar, and the profile page's buttons were grey or black, or (the admin avatar) not there at all. They now take the theme's brand and status colours: Vuetify's theme colour classes are switched on. A switch that is on is now a different colour from one that is off (3.84:1 on the panel; both were the same grey). In the reader, only the flashcard deck's arrow buttons change, from ink to the brand colour (13.13:1). The few Vuetify palette names in these pages (`blue-darken-2`, `grey`, `grey-lighten-5`, `purple`) became tokens.

### Security

- A saved page tree keeps only `schema_version`, `canvas_max_width` and `layout`; any other top-level key a client sends is dropped instead of stored. A save's `_save_type` must be `autosave` or `manual` (a client could store `published` before), and its `_label` is at most 200 characters. (TH-65)
- The builder opens a tutorial only when the ID in its address is a tutorial ID (24 hex digits). An address such as `/builder/..%2F<id>%2Fapprove` says there is no such tutorial and sends nothing, instead of building request addresses from it. (TH-65)

## [0.10.0] - 2026-12-22

Images `0.10.0` · [app#2], [app#48], [app#59], [app#77], [app#82], [app#85], [app#87], [app#88] · API and events: contract 0.6.0 (unchanged)

**Release notes.** Colours that authors choose now show in tutorials: procedure step dots and the step callouts have their colours again, and a colour typed into a timeline, a procedure or a button, such as `red` or `transparent`, is shown as given. Text on a coloured card, button or badge is always dark or light enough to read. Diagrams are drawn by a new version of Mermaid and look a little different: a plain font, lighter gantt bars, and labels shown exactly as written; a link in a diagram works only if it is `https:` or on this site. Behind the scenes, the database moves to MongoDB 9.0.

### Upgrade

- **Production must run 0.9.0 first**, with its own Upgrade steps: 0.9.0 adds `MFA_ENCRYPTION_KEY`, without which the services don't start, so don't jump to this release from an earlier one. (MongoDB 8.0, which step 2 below checks for, has been in place since 0.5.0.) **Deploy at a quiet time**, and do the builder check in step 3 straight after the deploy: a layout an author saves before it passes may need fixing by hand if you then roll back.
- MongoDB moves from 8.0 to 9.0, the second step. **Deploy this only once production runs the previous step with feature compatibility version 8.0**; `deploy.sh` stops otherwise, changing nothing. Then, as for 8.0:
  1. **Before the deploy, make a backup and check that it restores** (`systemctl start techlearn-backup.service` on the server, then "To check a backup" in `scripts/backup/README.md` on your own machine).
  2. **Check that MongoDB is ready, then deploy.** From `/opt/techlearn`, `docker compose exec mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --eval "db.adminCommand({ getParameter: 1, featureCompatibilityVersion: 1 }).featureCompatibilityVersion.version"'` must print `8.0`. Then deploy: `git fetch -q --tags && bash <(git show v0.10.0:scripts/deploy/deploy.sh) 0.10.0`. `deploy.sh` checks this too, and stops, changing nothing, if MongoDB isn't ready. MongoDB restarts once, on 9.0, and keeps its data.
  3. **Check the app, then raise the feature compatibility version.** Sign in, open a tutorial, search, and save a draft. Check the builder's grid too, which now comes from gridstack 14 ([app#2]) and hasn't been tried in the builder yet: create a new tutorial just for this check (not an author's draft: a rollback doesn't undo a layout that was saved wrong), add a few blocks, drag and resize them, save and reload; the layout must come back as it was. Delete that tutorial afterwards. If anything is wrong, delete it, roll back now (`deploy.sh --rollback`), before raising the version, and report it. Then, from `/opt/techlearn`: `docker compose exec mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --eval "db.adminCommand({ setFeatureCompatibilityVersion: \"9.0\", confirm: true })"'` answers `{ ok: 1 }`.
- Going back: until step 3, `deploy.sh --rollback` starts MongoDB 8.0 on the same data, with a warning (it worked when tried). After step 3 only the backup from step 1 can, as for 8.0: copy the `mongodb_data` volume aside, remove the MongoDB container and that volume, roll back with `deploy.sh --rollback --no-backup`, and restore the backup ("Restore" in `scripts/backup/README.md`).
- Development: a database still at feature compatibility version 7.0 stops 9.0 from starting ("UPGRADE PROBLEM" in `docker compose logs mongodb`). Raise it to 8.0 on the previous version first, or start from an empty database.

### Added

- pre-commit (`.pre-commit-config.yaml`): ruff check, LF line endings and no file over 1 MB on each commit, and gitleaks over what is staged. CI runs the same hooks over every file. Install once per clone: `uv tool install pre-commit`, then `pre-commit install`. [P1-24, CD-7]
- The `main-red` report (`.github/workflows/main-red.yml`): when the Release run on `main` fails, an issue labelled `main-red` is opened, or commented on, naming the run and the commit; it is closed when `main` is green again. [P1-24, CC-10]

### Changed

- MongoDB 9.0, from 8.0: the second and last step (TRD DEP-8, ADR-0024). PyMongo 4.20 supports 9.0, and `deploy.sh` checks the step as it did for 8.0.
- Diagrams are drawn by Mermaid 13. They look a little different: a plain sans font, lighter gantt bars, and edge labels in small boxes. Text in a label that looks like HTML is shown as written instead of being removed, and `$$…$$` math in a label shows as text. A link in a label is clickable if it is `https:` or on this site.
- The builder's grid uses gridstack 14, from 10. ([app#2])
- The frontend is type-checked with TypeScript 6, from 5.9; `tsconfig.json` no longer sets `baseUrl`, which TypeScript 6 deprecates. ([app#82])
- Minor and patch updates: boto3 1.45.5 (asset-svc). ([app#85])

### Fixed

- **Procedure steps show their colours again.** The step dots are the brand colour instead of black, a finished step turns green, and the four step callouts (info, tip, warning, danger) each have their own colour and tint instead of the same grey. Timeline events, buttons, flashcard decks, comparison-table badges and tabs show their colours too. The theme's colours pass WCAG AA (4.5:1) wherever these blocks use them; a colour an author types in is shown as given.
- Vuetify's theme takes the brand colour and the status colours from the design tokens, and follows the site's brand colour when it loads after the page.
- **Colours authors type into timelines, procedures and buttons are shown as given**, including names such as `red`, `grey` and `transparent` and values such as `oklch()`; before, they showed as the brand colour or the default line colour. A name that isn't a CSS colour or a theme colour, such as `grey-lighten-2`, still gives the brand colour. Text on a coloured card title, dot, alert or button is ink or white, whichever reads (black on the few mid colours where neither reaches 4.5:1), also on light `var(--…)` tokens and see-through colours, which had white text at 1.3:1 to 2.2:1. Text in an event's colour, and a comparison table's badge, that wouldn't read on the page, such as `yellow` or `transparent`, is shown in ink. A badge's text is measured on its own tinted background, and text colours are chosen again when the site's theme loads after the page.

### Security

- Diagram SVG is cleaned before it is shown: no images, HTML or scripts, nothing in it loads from another site (an `href` or a CSS `url()`), and a link in a label that isn't `https:` or on this site loses its address. Mermaid 13 no longer cleans its own output, and turns Markdown links, `<a>` tags and `click … href` in the source into real links. A diagram can't turn on Mermaid's image labels. (TH-14, TH-61)

## [0.9.0] - 2026-12-21

Images `0.9.0` · [app#70] to [app#81] · API and events: contract 0.6.0

**Release notes.** Admins and editors now sign in in two steps: after the password, a 6-digit code from an authenticator app on their phone. At their next sign-in they scan a QR code to set it up and save ten recovery codes; anyone else can turn it on in their profile. The Learn page opens with the tutorials: a search box, the tracks, then the list, and the chosen track and page stay in the address. HTML embeds can no longer open another site inside the tutorial, so put links to other sites in the tutorial's text.

### Upgrade

- Nothing to run before the deploy. Deploy the services and the frontend together, as `deploy.sh` does. Afterwards:
  - **Open a published tutorial with an HTML embed and check that it shows.** `curl -sI https://<site>/embed-code.html | grep -i -E 'x-frame-options|frame-ancestors'` must print nothing: a proxy in front of TechLearn that adds either header leaves embeds empty.
  - Open the MQTT admin page: a broker whose topics no tutorial uses shows "No topics in use" instead of "Connected", which is expected.
- **Authors: check HTML embeds with links.** A link to another site inside an HTML embed no longer opens in the embed's frame; in Chrome and Edge, following one leaves an error in the embed until the page is reloaded. Put such links in the tutorial's text or in a button block. Links within the embed (`#section`) still work. The builder now warns about links to other sites too.
- **Two-step sign-in for admins and editors** (ADR-0031). After the deploy, admins and editors set up an authenticator app at their next sign-in; nobody is locked out, but they can't work until they have done it. Before the deploy:
  1. Check that at least two admin accounts are active and that their owners know their passwords. One admin can then reset the other's second factor.
  2. Check that the server's clock is synchronised, as codes are accepted only within 30 seconds of it: `timedatectl show -p NTPSynchronized --value` prints `yes`.
  3. Make the key that encrypts the apps' secrets. The new version doesn't start without it, and `deploy.sh --check` says so. On the server:

     ```sh
     cd /opt/techlearn
     git fetch -q --tags origin
     git show v0.9.0:scripts/ops/gen-mfa-key.sh > /tmp/gen-mfa-key.sh
     bash /tmp/gen-mfa-key.sh .env && rm /tmp/gen-mfa-key.sh
     grep -c '^MFA_ENCRYPTION_KEY=.\{44\}$' .env   # 1
     ```

     It adds `MFA_ENCRYPTION_KEY` (secret, for auth-svc only) and refuses to replace one that exists. Keep it: without it, nobody with two-step sign-in can sign in. It is in the encrypted copy of `.env` in each backup.
  4. Tell admins and editors to have an authenticator app on their phone (Google Authenticator, Microsoft Authenticator, 2FAS or another).

  After the deploy, each admin and editor is signed out at their next page load (an access token from before the deploy works for at most 15 minutes more), signs in again, scans the QR code, enters a code and saves the 10 recovery codes. Ask them to do it the same day. Admin › Users shows who hasn't ("not set up" in the Two-step column).
- **If an admin loses both the phone and the recovery codes**, another admin resets it in Admin › Users. If no admin can sign in, on the server: `docker compose exec auth-svc python reset_second_factor.py <admin e-mail>`; the admin then signs in with their password and sets up a new app.
- **On a rollback** to an earlier version, everyone signs in with the password alone again, and the apps and recovery codes stay in the database. Leave `MFA_ENCRYPTION_KEY` in `.env`. When this version is deployed again, admins' and editors' sessions from the rollback end at their next page load, and they sign in with their codes as before.
- Then deploy: from `/opt/techlearn`, `git fetch -q --tags && bash <(git show v0.9.0:scripts/deploy/deploy.sh) 0.9.0`. Going back to 0.8.0 with `deploy.sh --rollback` works; see the rollback note above.
- Development: run `scripts/ops/gen-mfa-key.sh .env` once. The smoke admin and editor (`scripts/ci/seed_smoke_users.py`) have an app with a fixed test secret; scripts that sign in as them work out the code.

### Added

- API tests can run against a real MongoDB and Redis with a fake Kafka: shared pytest fixtures in `techlearn_common.testing`, and `tests/compose.test.yml` to start the two databases beside the development stack. The first tests cover tutorial-svc's review and publishing workflow and user-svc's invitations. [P1-20, TD-1]
- Frontend unit tests with Vitest (`npm run test`): the block migrations, the contrast checks, the token refresh, and the builder's undo, crash recovery and editing lock. [P1-20]
- CI fails when the test coverage of a critical file group falls below its floor (`tests/coverage-critical.toml`, `frontend/vitest.config.mts`), and shows each service's coverage in the job's summary. The target is 90%. [P1-20, TD-2]
- CI checks that every block in the builder's palette, with its default settings, is accepted on save, and that the OpenAPI files match the code. [P1-20, A-1]
- **Two-step sign-in** with an authenticator app (PRD ACC-10, TRD SEC-9, ADR-0031, roadmap P1-8). Admins and editors must use it; anyone else can turn it on in their profile. Setting it up shows a QR code, drawn in the page, and the key as text, and asks for a code before it counts. Ten recovery codes, shown once, with Copy and Download; the profile warns when 3 or fewer are left and makes new ones. Sign-in asks for the code after the password, or a recovery code instead. (P1-8)
- Admin › Users shows who has two-step sign-in, and an admin can reset another person's when they have lost their phone. `reset_second_factor.py` does it on the server for the last admin. (P1-8)
- E-mails to the account's owner when two-step sign-in is turned on, turned off or reset, when a recovery code is used, when new recovery codes are made, and when app codes are refused after many wrong ones. (P1-8)

### Changed

- Minor and patch updates: boto3 1.45.4 (asset-svc), vue-router 5.7.6, and uv_build 0.14 to build the shared package. ([app#76], [app#79], [app#80])
- Dependabot no longer offers TypeScript 7: vue-tsc can't run on it yet, so the type check and the frontend build would fail. The frontend stays on TypeScript 5 until vue-tsc supports 7.
- mqtt-svc subscribes only to the topics in use on each broker, not to every topic. In use are the topics of live blocks in tutorials that aren't archived (the published version, the latest save, and the versions under review or approved), and those an author, editor or admin opened in the last 6 hours, such as a block in the builder before it is saved. A change takes effect within about 10 seconds. (SD-2)
  - The MQTT admin page's topics, latest messages and counters cover only those topics. It can no longer be used to find out which topics a device publishes.
  - A broker with no topic in use isn't connected to; its state is `idle` ("No topics in use"). The connection test works as before.
  - A block whose topic has a wildcard (`#`, `+`) or starts with `$` (a broker's own figures) is left out; such a block never showed values.
- HTML embeds stay within TechLearn: a link, script or refresh in one can't open another site in its frame. The author's code now runs in `embed-code.html`, inside `embed-frame.html`. (SD-3, ADR-0010)
- For an admin or editor, a right password no longer signs in by itself: the session starts after the code. Wrong codes count towards the sign-in lockout like wrong passwords. A session of an admin or editor that began without a code ends at its next refresh. Turning two-step sign-in on or moving to another app signs the person out on their other devices. (P1-8)
- The Learn page opens with the tutorials: a search box, the tracks with how many tutorials each has, then the list, twelve to a page. The moving banner is gone; one featured tutorial takes its place, the first published one among the home banner's slides. On a phone the first tutorial is now on the first screen.
- The chosen track and page are in the Learn page's address, so a list such as `/learn?category=IoT` can be shared, and reloading or going back keeps it.
- Screen readers name a tutorial card, on the home and Learn pages, by its title and read its track, date, length and level after it, instead of the whole summary at every Tab. On the Learn page, moving to another page says which one ("All tutorials, page 2 of 2").

### Fixed

- Paging through the Learn page shows every tutorial once. When several were published at the same moment, some came up on two pages and others on none.
- The Learn page no longer shows the wrong count beside "All" or numbers that changed with every filter ("TUT-001"), and a slow or failed request can't leave one track's tutorials under another's name.

## [0.8.0] - 2026-12-21

Images `0.8.0` · [app#74] · API and events: contract 0.5.0

**Release notes.** Everyone signs in again once after this release. A sign-in now lasts 30 days, or 7 days without a visit, and the profile page has **Sign out everywhere**, which ends the sign-in on every device. Changing someone's role, deactivating them or resetting their password signs them out. Pages no longer hang when a sign-in can't be renewed.

### Upgrade

- **Before the deploy, make the token key pair** (ADR-0029). The new version doesn't start without it, and `deploy.sh --check` says so. On the server:

  ```sh
  cd /opt/techlearn
  git fetch -q --tags origin
  git show v0.8.0:scripts/ops/gen-token-keys.sh > /tmp/gen-token-keys.sh
  bash /tmp/gen-token-keys.sh .env && rm /tmp/gen-token-keys.sh
  grep -c '^TOKEN_SIGNING_KEY=.\{43\}$' .env   # 1
  ```

  It adds `TOKEN_SIGNING_KEY` (secret, for auth-svc only) and `TOKEN_PUBLIC_KEYS` to `.env`. Leave `SECRET_KEY` there until going back to the earlier version is ruled out, then delete the line: nothing reads it any more.
- `ACCESS_TOKEN_EXPIRE_MINUTES` in `.env` is no longer read: access tokens last 15 minutes. Delete the line when a rollback is ruled out. `REFRESH_TOKEN_EXPIRE_DAYS` stays, as the days a sign-in lasts without a visit.
- user-svc creates the `sessions` collection's two indexes at start; there is nothing to do by hand.
- **After restoring a backup**, from now on, delete the documents in `sessions` (`db.sessions.deleteMany({})`), so sessions ended since the backup don't come back. Everyone then signs in again.
- **Everyone signs in again once** after the deploy, and once more after a rollback: tokens signed the old way are not accepted. Drafts are saved on the server, but tell people who are editing to save before the deploy.
- Then deploy: from `/opt/techlearn`, `git fetch -q --tags && bash <(git show v0.8.0:scripts/deploy/deploy.sh) 0.8.0`. Going back to 0.7.0 with `deploy.sh --rollback` works while `SECRET_KEY` is still in `.env`.
- Development: run `scripts/ops/gen-token-keys.sh .env` once, then `docker compose up -d --build`.

### Added

- **Sign out everywhere**, on the profile page (now linked from the dashboard) and as `POST /api/v1/auth/logout-all`: ends every session of the account, on every device. (P1-6)
- Each sign-in has a session record in MongoDB (`sessions`, ADR-0030). (P1-6)

### Changed

- **Sessions** (ADR-0030, roadmap P1-6). A session ends 30 days after the sign-in, or after 7 days without a visit. A refresh token that was already replaced ends the session when it is used again, except in the 30 seconds after its replacement, when it gets the same replacement. A password reset, a role change, a deactivation and a deletion end all of the person's sessions, so changing someone's role signs them out.
- Access tokens last 15 minutes instead of 60. The web app renews them before they expire, and signs out only when the session is over, not when the server can't be reached.
- A WebSocket closes when the sign-in session that opened it ends.
- **Access tokens are signed with Ed25519** (EdDSA) by auth-svc only (ADR-0029, roadmap P1-7). Every other service checks them with the public key and holds nothing that could sign one; `SECRET_KEY` is gone. Tokens name their key (`kid`), so the key can be replaced without signing anyone out.

### Fixed

- When a sign-in couldn't be renewed, the requests waiting for it never finished. Now they fail like any other request. (Part of FLOW-14)

## [0.7.0] - 2026-12-21

Images `0.7.0` · [app#69] · API and events: contract 0.4.0 (unchanged)

**Release notes.** Anyone can now answer a tutorial's quiz and see the explanations, without an account; signing in saves the score. Tutorials are easier to read: lines of text stop at a comfortable length, small text is darker, code shows exactly the characters to type, and tables and code fit phones better. Callouts now have a thin border all round unless their author chose a side or a width.

### Upgrade

- Nothing to run beyond the deploy: from `/opt/techlearn`, `scripts/deploy/deploy.sh 0.7.0`. Going back to 0.6.0 with `deploy.sh --rollback` works.

### Added

- The content of AVR Basics, a series of seven tutorials on the ATtiny2313, in `scripts/data/avr_basics/`, with a loader that saves them as drafts. Nothing is loaded or published by this release; the series waits for series pages (PRD 6.5).

### Changed

- Anyone can answer a tutorial's quiz and see the explanations; signing in only saves the score. The button says "Check answers". (AVR-T4 audit)
- Callouts have a full thin border in their colour. The side bar appears only when the author picks a side in the builder, or had set a width.
- In tutorials, paragraphs, callouts and procedure steps stop at about 75 characters a line, and headings wrap into even lines. Tables, code and pictures keep the full width.

### Fixed

- Pictures added through a tutorial's content files (`asset_id`) show for readers, and no picture is wider than the screen. Pictures load as they come into view. (AVR-T4 audit)
- Captions, step counters, quiz notes, code line numbers, section numbers and other small text in tutorials are dark enough to read (WCAG AA), and none is smaller than 11 px.
- Screen readers name each procedure step's checkbox and each code block's copy button, and announce "Code copied". The copy button is big enough to tap.
- Code shows the characters you type: `>=`, `<<` and `|=` are no longer drawn as single symbols such as ≥.
- On phones, a code block's file name wraps instead of being cut off, table headings wrap between words, and tables and code inside an accordion have more room. (AVR-T5–T7)

## [0.6.0] - 2026-12-21

Images `0.6.0` · [app#67] · API and events: contract 0.4.0 (unchanged)

**Release notes.** Nothing changes for authors, editors or admins. The services now share one copy of their database and event code, so later fixes reach all of them at once.

### Upgrade

- Nothing to run beyond the deploy: from `/opt/techlearn`, `git fetch -q --tags && bash <(git show v0.6.0:scripts/deploy/deploy.sh) 0.6.0`. MongoDB stays on 8.0. Going back to 0.5.0 with `deploy.sh --rollback` works.

### Changed

- The services open MongoDB through the shared package (`techlearn_common.mongo`, ADR-0028) instead of eight copies of `db/mongodb.py`; the timeouts and pool sizes are unchanged. auth-svc, notif-svc and search-svc now use the package too. The package's dependencies are split into extras, so a service installs only what the parts it uses need.
- The services publish events through the shared package (`techlearn_common.events`, ADR-0028) instead of six copies of `kafka/producer.py`; each keeps its topics in its own `kafka/producer.py`. Sending, the outbox fallback and its draining are unchanged, and now have tests.

## [0.5.0] - 2026-12-21

Images `0.5.0` · [app#42] to [app#65] · API and events: contract 0.4.0

**Release notes.** Signing up now asks you to confirm you are 16 or older, and it no longer says whether an address already has an account: the owner of that address gets an e-mail instead. Ten wrong passwords lock an account only from the address they came from, so its owner can still sign in elsewhere. When a form is sent too often, the page says how long to wait. Simulation blocks show their simulation, at the height set and with fullscreen when allowed; they may come only from sites on a list that admins keep under Settings, Simulation sites. Readers who aren't signed in see live data only from topics that published tutorials use, and MQTT brokers must be at public internet addresses. Tutorial fonts and icons come from TechLearn itself; text in Cyrillic or Greek shows in the fallback font. Passwords are stored in a stronger format, converted the next time each person signs in.

### Upgrade

- Passwords are now stored with Argon2id, which earlier versions can't read. After going back to an earlier version, anyone who signed in, signed up or reset their password since this deploy can't sign in until they reset it again. To keep going back safe for the first days, set `PASSWORD_HASH=bcrypt` in `.env` before deploying, which keeps writing the old format; remove it once the release has proven itself.
- On the shared server, auth-svc and user-svc may each use up to 320 MB of memory instead of 160 MB, for two password checks at once (TRD SEC-10).
- **Just before the deploy, check that no event is waiting.** Kafka starts again with empty topics, so an event not yet handled is lost, an e-mail from notif-svc above all. `docker compose exec kafka kafka-consumer-groups --bootstrap-server localhost:9092 --describe --all-groups` should show a `LAG` of 0 in every row.
- During the deploy, Kafka moves to KRaft mode and ZooKeeper's container is removed. Kafka's data moves to a new volume, `kafka_data`; the old Kafka and ZooKeeper data stay behind in unnamed volumes that nothing uses. Leave them, or remove them one by one: on the shared server, don't prune all unnamed volumes, which would take other projects' too.
- Going back to an earlier version with `deploy.sh --rollback` works: it removes the KRaft Kafka container first, because the earlier Kafka can't read its data. That Kafka starts empty too, so check for waiting events first here as well.
- MongoDB moves from 7.0 to 8.0, the first of two steps to 9.0. There is no going back to 7.0 once step 3 below is done, except by restoring a backup, so:
  1. **Before the deploy, make a backup and check that it restores.** On the server, `systemctl start techlearn-backup.service` (install it first if it isn't there: `scripts/backup/README.md`). Then, on your own machine, restore it into a throwaway container and compare the counts with production's ("To check a backup" in the same README). Every collection should be there, with counts that differ only by what changed since the backup.
  2. **Check that MongoDB is ready for the step, then deploy with this release's copy of `deploy.sh`.** From `/opt/techlearn`, `docker compose exec mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --eval "db.adminCommand({ getParameter: 1, featureCompatibilityVersion: 1 }).featureCompatibilityVersion.version"'` must print `7.0`. Then `git fetch -q --tags && bash <(git show v0.5.0:scripts/deploy/deploy.sh) 0.5.0`: the copy in the server's checkout is the running version's, which doesn't check MongoDB yet. This one stops, changing nothing, if MongoDB isn't ready. MongoDB restarts once, on 8.0, and keeps its data. Later versions use the checkout's copy again.
  3. **Check the app, then raise the feature compatibility version.** Sign in, open a tutorial, search, and save a draft. Then, from `/opt/techlearn`: `docker compose exec mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --eval "db.adminCommand({ setFeatureCompatibilityVersion: \"8.0\", confirm: true })"'` answers `{ ok: 1 }`. The release that brings 9.0 can't be deployed before this.
- Going back: until step 3, `deploy.sh --rollback` works and starts MongoDB 7 on the same data, with a warning, because MongoDB doesn't support this for its Community edition (it worked when tried). After step 3, `deploy.sh` refuses: MongoDB 7 can't read the data any more. Then going back means restoring the backup from step 1, and losing what changed since: copy the `mongodb_data` volume aside, remove the MongoDB container and that volume, roll back with `deploy.sh --rollback --no-backup` (the backup can't run without MongoDB), which starts MongoDB 7 on an empty volume with the service users, and restore the backup into it ("Restore" in `scripts/backup/README.md`).
- Development: a database from before runs on 8.0 as it is. Raise its feature compatibility version the same way before 9.0 arrives, or start from an empty one.
- Optional, and only on the server, not part of the deploy: copies of the backups off the server, and alerts. Follow "Off-site copies" and "Healthchecks.io and the disk check" in `scripts/backup/README.md`:
  1. Create the read-only `techlearn-pull` account.
  2. Set up the pull on your PC.
  3. Create the Healthchecks.io checks and put their ping URLs in `/etc/techlearn-backup/healthchecks.env`.
  4. Install the disk check's timer.

  Until then, nothing changes: the backup runs as before, and makes its runs readable to the `techlearn-pull` group only once that group exists. If `techlearn-backup.service` is installed, copy it again (`cp /opt/techlearn/scripts/backup/techlearn-backup.service /etc/systemd/system/ && systemctl daemon-reload`) so it reads `healthchecks.env`.

- Nothing to run. Two things behave differently after this deploy:
  - nginx allows at most 20 open live-data and notification connections from one address at a time; the 21st is refused with 429 until one closes. Each open tutorial page with live data uses up to two. If many readers share one address (a classroom behind one router), watch nginx's log for `limiting connections` after the deploy.
  - mqtt-svc refuses brokers at private, loopback, link-local or Docker-network addresses. A broker saved earlier at such an address stops connecting, and its state becomes `refused_address` (shown as "Not a public address" on the MQTT admin page); give it a public address, or delete it.
- Optional: to collect errors, create a Sentry project and set `SENTRY_DSN` (and `SENTRY_ENVIRONMENT`, `production` unless set) in the server's `.env`; for the browser, set the repository variable `SENTRY_DSN_BROWSER` before the release is built. Without them nothing is sent.
- Simulation blocks now show only sites on a list that admins keep (Settings, Simulation sites). Until an admin saves the list, these apply: circuitverse.org, falstad.com, geogebra.org, phet.colorado.edu, tinkercad.com and wokwi.com, each with its subdomains. A tutorial with a simulation from any other site can't be saved until the site is added. Before deploying, list the sites the tutorials use with `scripts/data/simulation-sites-in-use.js` (read-only; the command is at its top), and after deploying, add any that are missing.
- Sign-up needs the new "I am 16 or older" tick, and the API refuses a sign-up without `age_confirmed: true`, so deploy the frontend and auth-svc together (they are in the same release). notif-svc must be updated too, or the new account e-mails wait in Kafka for up to a day. Lockouts in force at the upgrade end with it.

### Added

- Off-site copies of the nightly backups (TRD AVL-2). A read-only SFTP account, `techlearn-pull`, can only copy the encrypted runs. `pull-backups.ps1` (a Windows PC, the newest 7) and `pull-backups.sh` (a NAS or any Linux machine: the newest of each of the last 7 days, 4 weeks and 6 months) copy the runs they will keep and check each file against the run's checksums. They remove old copies only when every copy checked out, and fail when the newest copy is too old.
- Alerts through Healthchecks.io (TRD OPS-4). The backup reports its start and its result, with the reason when it fails. The pulls report theirs. A new hourly disk check reports a failure as soon as a disk is 80% full.
- Error reports from every service and from the browser to Sentry (TRD OPS-2), off unless a DSN is set. Only errors are sent, not performance traces. The user, cookies, request bodies, query strings, local variables and all but a few harmless headers are left out; keys that look like secrets or personal data are blanked; e-mail addresses, `token=…`-style secrets and bearer tokens are masked in any text. A smoke test sends an error from each service to a fake Sentry and checks that nothing personal arrives.
- Admins choose which sites simulation blocks may show, under Settings, Simulation sites. The builder says when an address isn't on the list, and lists the sites that are.
- Sign-up asks the person to confirm they are 16 or older. Younger learners join by invitation, which doesn't ask. The account records when it was confirmed, not a date of birth.
- An e-mail to an account's owner when someone signs up with their address ("You already have a TechLearn account", with links to sign in and reset the password; at most one in 15 minutes), and when the account has 100 failed sign-ins in a day ("Many failed sign-ins", with a link to change the password; once a day).
- Pull requests are checked for a title in the commit convention and for a `CHANGELOG.md` line when they change more than documentation (label `no-changelog` to skip it). A pull-request template and an `.editorconfig` are added, and `.gitignore` covers a local `docker-compose.override.yml`. [P1-24, CC-11, CL-6, CON-9]

### Changed

- In development, the ports the stack publishes (nginx 80, Kong 8000, MongoDB 27017, Redis 6379) listen on `127.0.0.1` only, so other computers on the network can't reach the database. `DEV_BIND=0.0.0.0` in `.env` opens them again, for testing from a phone. Production is unchanged; `HTTP_BIND` can narrow nginx's port there. The Vite dev server reaches Kong at `127.0.0.1:8000`.
- Kafka runs without ZooKeeper, in KRaft mode, and keeps its data on the `kafka_data` volume, so events not yet handled survive Kafka's container being recreated. One container fewer, and 256 MB less memory on the shared server. (TRD DEP-6, ADR-0023)
- MongoDB 8.0, from 7.0: the first of two steps to 9.0 (TRD DEP-8, ADR-0024). `deploy.sh` refuses a MongoDB that skips a major version, or that would start on data whose feature compatibility version doesn't allow it, before anything changes. Dependabot no longer proposes MongoDB's minor versions (8.2, 8.3), which are steps of their own.
- Tutorial fonts are served by TechLearn instead of Google Fonts: the 60 families authors can choose come from their @fontsource packages, Latin and Latin Extended (text in other scripts, such as Cyrillic or Greek, now shows in the fallback font), and a page still loads a family only when its tutorial uses it. `npm run tutorial-fonts` rewrites their stylesheets in `src/assets/tutorial-fonts/` after the list or the @fontsource packages change (a Dependabot update of them needs it too); their licences are in `tutorial-fonts-licences.txt`.
- Material Symbols icons are served by TechLearn instead of Iconify's API (`vite-material-symbols.mts`): the icons the interface names are bundled with the app, and any other name, such as an icon an author types for a button, loads the small file of icons that share its first two letters.
- The sign-in page shows its picture from TechLearn instead of Unsplash.
- The browser loads the Sentry SDK only when the image was built with a DSN, so the main bundle no longer carries it.
- Saving a tutorial, or restoring a version, is refused when a simulation comes from a site that isn't on the list. The message names the block and the site.
- Sign-up answers the same for an address that already has an account as for a new one: the next step asks for the code, and the owner gets the e-mail above instead of a code. A taken username is still reported, as "That username is taken."
- Ten wrong passwords lock an account for 15 minutes only from the address they came from; the owner can still sign in from anywhere else. Failures from many addresses don't lock it; at 100 in a day the owner is e-mailed.
- Readers who aren't signed in, and students, get live MQTT values only for the broker and topic pairs that published tutorials use; other topics are refused, and the block stops retrying. Authors, editors and admins still see any topic, in the builder and in review: the page asks for a single-use ticket first.
- `GET /api/v1/mqtt/latest` is for authors, editors and admins. The site doesn't use it.
- The services check access tokens with one shared package, `libs/techlearn-common` (ADR-0028), instead of six copies of `utils/auth.py`; what they accept and refuse is unchanged. Each service image is built with the folder as a second build context, `common`, which `docker compose build` and the release workflow pass; to build one image by hand, add `--build-context common=./libs/techlearn-common`.
- Sass 2 builds the web app's styles; the CSS it makes is the same. ([app#61])
- The web app takes Vue 3.5.48 and, for building it, @vitejs/plugin-vue 6.1.2. ([app#58])
- The services take their minor and patch updates: FastAPI 0.168.3, Uvicorn 0.58.0, python-multipart 0.0.37, fastapi-mail 1.6.9, and boto3 1.45.3 with botocore 1.45.5. ([app#65])

### Fixed

- When the gateway turns a form away for being sent too often, the page now says to wait, and for how long. Before, sign-up said "Registration failed", sign-in said "Invalid email or password", and the forgot-password page said a code was on its way when none was sent.
- Simulation blocks show their simulation. The builder saved its address under one name and the viewer looked for another, so readers saw an empty frame. The frame also takes the block's title, for screen readers.
- A simulation block's other settings work. The type picker changes the block's type (and can be undone), the height readers see is the one set, from 200 to 1200 pixels (480 when unset, as before), and "Allow fullscreen", on unless switched off, lets the simulation go fullscreen. Before, every frame was 480 pixels high and none could go fullscreen.

### Security

- Passwords are stored with Argon2id (64 MiB of memory, 3 passes, 4 lanes; TRD SEC-2). A password stored in the older bcrypt format still works and is converted the next time its owner signs in. Password checks no longer hold up other requests to the sign-in service, and at most two run at once.
- The services' built-in `/docs`, `/redoc` and `/openapi.json` pages are off in production (`API_DOCS_ENABLED`, off unless set; development turns it on). `app.openapi()` and `scripts/api/` still build the schema in code.
- MQTT brokers must be at public internet addresses: saving or changing a broker at a private, loopback, link-local, multicast or Docker-network address is refused (422) and testing one reports an error, checked on every address the name resolves to, and the subscriber checks again before every connection. Development allows private brokers (`MQTT_ALLOW_PRIVATE_BROKERS`, `true` in `docker-compose.yml`, `false` in production whatever `.env` says).
- nginx limits each address to 20 open WebSocket connections (`limit_conn`, answered with 429).
- CI scans for vulnerable dependencies: osv-scanner over the lock files (new "Dependency scan" job) and Trivy over the built images (in the stack smoke test, and over the release's images before they are promoted). Both fail on a High or Critical vulnerability that has a fix. `.trivyignore` lists findings that don't apply, with reasons.
- The frontend image takes Alpine's latest security updates at build time, and the frontend's build-only `immutable` package is 5.2.1.
- The whole content security policy is enforced, not only its script rules: fonts and styles come only from TechLearn, and other sites only for pictures, sound and video that authors link, the page's connections, and frames. A stricter report-only policy shows the next steps in the browser console: pictures and connections from TechLearn only, and frames from YouTube and Vimeo only until simulation sites have an allow-list.

## [0.4.0] - 2026-12-21

Images `0.4.0` · [app#6] to [app#18] · API and events: contract 0.3.0

**Release notes.** The home page is new. It says what TechLearn is, then shows the newest tutorials, the tracks that have published tutorials, tutorials for beginners and parts from the shop, with only real figures. The site takes a navy colour palette, has a menu and a search button on phones, and its carousels can be paused. In the banner editor, admins see when a slide leads to a tutorial or part that isn't published, and choose which part of a picture stays in view when it is cropped; such a slide is no longer shown. Tutorials keep their track when it is renamed. The shop is a catalogue for now: nothing can be ordered. Opening TechLearn in two tabs no longer signs you out, and a page that doesn't exist says so.

### Upgrade

- During the deploy, Kong and MongoDB restart once, on newer builds of the same versions (3.9 and 7), and keep their data.
- A site that already has a brand colour in its settings keeps it. To use the new palette, an admin picks navy on the Theme page and saves.
- After the deploy, line the tracks up with the tutorials and add the new Vue and Security tutorials for review. On the server, from `/opt/techlearn`: `docker exec -i techlearn-tutorial-svc python - --author <your username> < scripts/data/home_tracks_2026_12.py` shows what it would do; add `--apply` to do it. It renames no tutorial, retires the Pedagogy, Writing and Platform tracks unless a published tutorial is filed under one, and adds three tutorials as drafts waiting for review. Running it twice changes nothing.
- Then link the tutorials to their tracks by ID: `docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0001-tutorial-track-id.py` shows what it would do; add `--apply` to do it. Track counts are right before and after; until it runs, renaming a track still leaves its older tutorials behind.
- Optional: put the 20 example tutorials in the review queue under your account: from `/opt/techlearn`, `docker exec -i techlearn-tutorial-svc python - --author <your username> < seed_tutorials.py` shows what it would add; add `--apply` to add them. Review and publish the ones you want from the dashboard. Run it after the track script, so each is linked to its track.
- Check where the home page's banners lead, in the banner editor, which now says when a link names a tutorial or part that isn't published. Such a slide is no longer shown on the home page; until a tutorial is published, only the product slides appear. Stored banners are not rewritten: their small label, button words and meta line are kept but no longer shown. Their titles and descriptions still show as typed, so read them too: the old example banners' descriptions claim savings, such as "Bundle saves $9". New sites' example banners open the Learn page.

### Added

- A "page not found" page, with ways to the tutorials, search and the home page. It also appears for a tutorial that doesn't exist or isn't published, which used to open the Learn page without a word. (FLOW-5, F-3)
- A menu and a search button in the site header on phones and small tablets.
- A pause button on the home and Learn pages' carousels. They also wait while a mouse or the keyboard is on them, and start paused when the system asks for reduced motion. (DES-8)
- A description and link preview text for each public page, and a title for each. Search engines that don't run scripts still see the site's general ones. (READ-6, in part)

### Changed

- `seed_tutorials.py` adds the 20 example tutorials. It runs inside the tutorial-svc container and checks each page as the builder does, and it now needs a mode: `--author <username>` submits them for review, safe on a live site (it skips any that exist and deletes nothing; add `--apply` to make the changes), and `--dev` replaces and publishes them, for development only. Elsewhere it needs `MONGO_URI`; it has no default address.
- The example tutorials claim only what they show: the Quicksort tutorial no longer says Python's `sort()` uses it, an invented research credit in Securing MQTT is gone, the FFT speed-up is corrected, and descriptions no longer promise simulations, dashboards or topics the text doesn't cover. The ESP32 sketch prints what its steps say it prints, and its serial monitor shows that output.
- Tutorials are linked to their track by ID as well as by name, so renaming a track keeps its tutorials, which take the new name. Deleting a track unlinks its tutorials. (DATA_SCHEMA C-2)
- A visitor who has never signed in sends a sign-in check once per browser instead of on every page, and their browser logs that error once. Sign-in sets a second cookie, `tl_signed_in`, that only says a session exists.
- The home page says what TechLearn is: "Learn electronics, IoT and software by building them." It no longer promises tutorials the library doesn't have. (DD-1)
- Banner pictures come in phone- and tablet-sized copies, which the browser picks by screen and pixel density: 35 KB or 59 KB instead of 95 KB where the screen allows. The first request for a size makes it, and a picture deleted for good takes its copies with it. (DES-5, in part)
- Below the banner, the home page says what TechLearn is and where to start: the headline and "Browse" come next. Below them: the newest four tutorials, the tracks, parts from the shop, beginner tutorials from the tracks, and one line for people who want to write. No tutorial appears twice.
- Tutorial cards on the home page show what a reader chooses by: title, summary, track, minutes, difficulty and date. The blue covers with four-letter stubs and made-up TUT numbers are gone.
- The tracks follow the tutorials: Electronics Basics, IoT, MQTT, Computer Algorithms, Vue and Security. The home page shows only tracks that have published tutorials, so none leads to "No results". Pedagogy, Writing and Platform, which described TechLearn itself, are retired. (DD-1)
- The library panel counts what a reader can use: tutorials, tracks, beginner tutorials and authors, instead of learners and reading hours. It is hidden when the tutorials can't be loaded.
- The smallest text on the home page is 11px; dates, minutes and counts were 10px.
- Pages load faster on slow phones: Vuetify, PrimeVue, the icon font and the maths styles load only on the pages that use them, the icon font after the page's own code, and the home page's banner picture is fetched first at the size the screen needs. (DES-5, in part)
- A new colour palette led by navy, with sky, blue-grey, mauve and light grey, in the shared colours, the home page and the shop. Navy is the default brand colour for new sites. (DD-11)
- The home and Learn pages share one footer, which lists only pages that exist. The made-up status, uptime and build lines and the links that led nowhere are gone. (DD-1)
- Selected items on the Learn page are navy.
- The home page shows only real figures: the library's own counts replace the made-up plant readings, uptime and version, the parts and prices come from the shop, and "resume" appears only for someone who has started a tutorial. (DES-4, in part)
- The shop is a catalogue that says nothing can be ordered yet. The cart with its two demo parts, and the Checkout that reported an order nobody received, are gone, as are the invented dispatch times, pricing terms and lab staff. Its figures are counted from the catalogue. (FLOW-2, F-4, DES-4)
- The Theme page no longer shows an invented number of clients, and its OKLCH values are real. (DES-4, DES-15)
- The interface fonts and Fira Code come from TechLearn itself. A tutorial's other fonts still come from Google, but only the ones it uses; before, every page asked for about 60 font families. Icon and maths styles no longer hold up the first paint. (DES-5, in part)
- `PRODUCT.md` and `DESIGN.md` describe the product and its visual design.
- The home page's banner sits on the grey page colour, opened by "Featured". Each slide shows facts from the tutorial or part it names, and a white button whose words say where it goes, so the hero's "Browse" is the page's one navy button. The slide's small label, its typed button words and its meta line, where the made-up prices, stock and "Add to cart" were, are no longer shown. New sites' example banners make no such claims. A slide's title and description still show as typed.
- In the banner editor, an admin chooses which part of a picture stays in view when it is cropped, and sees how it will be cropped on a phone and on a computer. The editor says when a slide's link names a tutorial or part that isn't published.
- The site header says "Sign in" and "Sign up" in words on computers.
- The Learn, shop and "page not found" pages have no small label above their heading. The Learn page's carousel opens with "Featured", as the home page's does.
- Tutorial cards put the track and the date on one line and minutes and difficulty on the next, so neither wraps, even with a long track name or four cards across a small screen.
- The home page's beginner tutorials make a full row of four when the library has them, and the parts shown are the ones most tutorials use, one per kind.
- Kong 3.9 and MongoDB 7 run newer builds of the same versions. ([app#6])
- The web app's libraries take their minor and patch updates: Vuetify 4.4.1, Vue Router 5.7.5, Pinia 4.1.1, Sentry 11.28.0, highlight.js 11.13.0, the Material Symbols icons, and for building it Vite 8.4.4 and vue-tsc 3.4.3. ([app#11])

### Fixed

- The unused `AppHeader` component, whose notification menu had a broken icon tag and missing functions since the start, type-checks again; vue-tsc 3.4.3 refused it.
- The example tutorials' diagrams draw (the seed wrote their source under a name the viewer doesn't read, and one had a label Mermaid can't parse), and the ESP32 serial monitor shows its baud rate.
- The example tutorials from `seed_tutorials.py` show their paragraphs, tables, quizzes, tabs, diagrams, timelines and flashcards; they were written with settings the viewer doesn't read. Their pictures don't exist, so those blocks are left out, as are the live-data and simulation blocks, which need a broker or a simulation address.
- Opening TechLearn in two tabs at once, or a page retrying its sign-in check, no longer signs you out. Each sign-in token is now unique, and for 30 seconds a just-replaced one is answered with its replacement.
- Small grey, green and amber text on the home, Learn, shop and Search pages is dark enough to read (WCAG AA), whatever colour a track has. (DES-1, in part)
- When the tutorials can't be loaded, the home page says so and offers to try again, instead of "Browse 0 tutorials". The shop does the same for its parts, and Search for its results.
- On phones, the home page's banner picture shows at full size and the pages no longer scroll sideways.
- Search has a page heading and labels for its search box and back link, for screen readers.
- A track card on the home page opens Search with that track's tutorials, and says so when the track has none yet. It used to open Search with nothing chosen. (FLOW-16)
- The home page's banner leaves out slides whose tutorial isn't published or whose part isn't in the shop, and hides itself when none is left.
- Old `/learn/<tutorial>` links open the tutorial, and a shop link to one part scrolls to it and marks it.
- In the banner editor, a picture or video goes to the slide whose button was clicked, even if the carousel moves on while the file window is open. The carousel now waits while a slide is being edited, and the same file can be chosen for more than one slide.

## [0.3.0] - 2026-12-20

Images `0.3.0` · [#15], [#17], [#18], [#19], [#20], [#23], [#60], [#61], [#62], [#63] · API and events: contract 0.2.0

**Release notes.** The builder has a Details panel for a tutorial's title, web address, track, difficulty, tags and description, and the "New tutorial" buttons open the tutorial they create. Carousels, flashcard decks, image hotspots, comparison tables and annotated code can be saved, and ordinary YouTube and Vimeo links work. Once a tutorial is submitted, only editors and admins can change its details and fonts. HTML embeds can no longer load anything from other sites. Pages load faster, search can be filtered by track and tag, and several security problems are fixed.

### Upgrade

- **Before the deploy, check the published HTML embeds.** One that loads a library, font or picture from another site, or calls another site, stops working. Upload its pictures to TechLearn and paste its library into the block.
- During the deploy, user-svc creates three database indexes as it starts, on `tutorials` and `progress`. Nothing needs to be run by hand.
- The server's checkout predates the deploy script, so run this release's copy the first time, from `/opt/techlearn`. The repository has moved, so first point the checkout at it: `git remote set-url origin https://github.com/tajay59/techlearn-app.git`. Then `git fetch -q --tags`, then `bash <(git show v0.3.0:scripts/deploy/deploy.sh) 0.3.0 --check`, then the same without `--check` (deployment.md, section 6.3).
- During the deploy, MongoDB, Redis, Kong, Kafka, ZooKeeper and Mosquitto restart once. Kafka (7.6.0 → 7.9.11), ZooKeeper (3.9.5 → 3.9.6) and Redis (7.4.8 → 7.4.12) move to new images and keep their data; the others keep the images they run, now named by digest. Kafka may stop once and restart by itself, and the script then tries again. Expect one to two minutes of downtime.

### Added

- **A Details panel in the builder** for a tutorial's title, web address, track, difficulty, tags and description. The web address can change until the tutorial is first published, and is fixed from then on. (BLD-1, TPF-1)
- The builder warns while an author types an address that won't be accepted, and when an HTML embed seems to need another site. A save that is refused now says why.
- Search results show the difficulty, and the search page's track and tag filters appear. Its text search also covers the words in carousels, flashcard decks, image hotspots, comparison tables, annotated code and quiz options. (P1-1, P1-25)
- The first unit tests, in tutorial-svc, search-svc and shop-svc; CI runs them. One checks that the server accepts every block type the builder offers.
- This changelog, back-filled with the four releases since launch. Those releases are now tagged `v0.1.0` to `v0.2.1`.
- `scripts/deploy/deploy.sh`, which deploys a version on the server and goes back with `--rollback`. Before it changes anything it checks the release, downloads its images and takes a backup; it logs every run to `/var/log/techlearn-deploy.log` and keeps the images of the last three versions. `--check` runs the checks only. (deployment.md, sections 6 and 8)
- The deployment run book: when to deploy and how readers are told, the checks before and after, when to roll back, and *Upgrade* steps. (deployment.md)

### Changed

- **Authors can change a tutorial's details and fonts only while it is a draft.** After that editors and admins can, and on a published tutorial their change is live at once. (PUB-4)
- A new tutorial's track is chosen from the tracks admins manage, instead of typed. Older tutorials keep the track they have until someone changes it.
- Videos can be embedded from YouTube and Vimeo only, and an ordinary watch or share link now works. Any other video address shows "This video can't be shown". (MED-4)
- HTML embeds run without network access: pictures, sound and video come only from TechLearn's own media. (SD-3)
- In Mermaid diagrams, HTML in labels (such as `<br/>`) is shown as text or removed, and click actions do nothing.
- Live-data charts, gauges and values are drawn with Apache ECharts instead of Highcharts, which needs a paid licence, and ApexCharts. Each chart has a one-line summary in words. (DD-10)
- Every script comes from TechLearn itself instead of public CDNs, and diagrams, charts and PDFs download their library only when a page has one. The code every tutorial page loads falls from 3.7 MB to 0.6 MB. (RISK-31)
- The home page's tracks and figures are kept for 5 minutes and search results for 1 minute. Search counts up to 1,000 results ("1,000+ results") and lists no more than that. (P1-25)
- In a flashcard deck, the arrow keys and Space work only while the deck has focus, so Space scrolls the page again.
- Production runs only version tags. A release is a pull request titled `chore(release): vX.Y.Z` that moves this section under the new version. Its merge commit is tagged and deployed, and the server's `TECHLEARN_TAG` holds the version (`0.3.0`) instead of a `sha-` tag. The server checks out the tag instead of pulling `main`. (deployment.md, "Release")
- The code moved to a public repository, `tajay59/techlearn-app`, starting from this release. Links here to earlier versions and to the pull requests of 0.3.0 and before lead to the private archive.
- The tag run stops if `CHANGELOG.md` has no entry for its version, and its summary shows the deploy command. The run after a merge to `main` no longer shows it, because that commit isn't a release.
- The upstream images (Kong, MongoDB, Redis, Kafka, ZooKeeper, Mosquitto) are pinned by digest in `docker-compose.yml`, so development, CI and production run the same builds, and pulling them on the shared server never moves a tag that other projects there use. Dependabot proposes new digests weekly. (deployment.md, section 10)
- Kafka 7.6.0 → 7.9.11, ZooKeeper 3.9.5 → 3.9.6 and a newer Redis 7.4 ([#61]). The web app is served by nginx 1.31 (was 1.29) ([#62]).
- Frontend libraries: `pinia` 2 → 4 ([#17]), `@vitejs/plugin-vue` 5 → 6 ([#18]), `@types/node` 20 → 26 ([#19]), `vue-router` 4 → 5 ([#20]), and `pdfjs-dist` 5 → 6 ([#60]).

### Fixed

- With many tutorials, a few searches or page views a second could use up the server's memory and stop the database. On a copy of the shared server with 10,000 tutorials, 500 readers at once now get their pages in 9 ms (p95) without errors; before, 29% of their requests failed. (PSR-1 to PSR-4)
- Pages with a carousel, flashcard deck, image hotspot, comparison table or annotated code block can be saved, and a learner's flashcard progress is kept. (BLK-1)
- "New tutorial" on Home, Learn and Admin › Tutorials opens the builder on the new tutorial. Before, the page was empty and Save saved nothing while saying "Saved". (FLOW-3)
- Adding, editing or removing a shop product no longer hangs for a minute, and the shop shows the change at once. (API-1, RISK-39)
- Charts made in the builder show their data, and values and gauges keep the number of decimals the author chose.
- Renaming a track to a name such as "C++" no longer fails. (API-28)

### Security

- Several security fixes. Their details are added here once this version runs in production.

## [0.2.1] - 2026-12-16

Images `sha-c6ca915` · [#22] · API and events: contract 0.1.0

**Release notes.** Images and videos that were uploaded twice no longer break when one of the copies is deleted for good. Nothing else changes for readers, authors or editors.

### Fixed

- Deleting one of two identical uploads for good also deleted the files the other copy still used. The remaining copy's images and videos broke 7 days after the duplicate went to the trash, and deleting it for good by hand returned 500. Now a file is deleted only when no other asset, live or in the trash, uses it, and `storage_files` is no longer used. (DATA-1, RISK-36)

### Security

- Queued events (`event_outbox`) and dead letters (`event_dead_letters`) no longer keep one-time codes and invitation tokens for ever. A queued e-mail event expires when Kafka would have dropped it: after 1 hour for codes, and after 1 day for invitation and account e-mails. Dead letters lose their secret fields and expire after 30 days. At startup, user-svc turns the existing `failed_at` index into a TTL index. (DATA-22, RISK-35)

## [0.2.0] - 2026-12-16

Images `sha-07cb12e` · [#16] · API and events: contract 0.1.0

**Release notes.** Readers and search now see exactly the version an editor approved, even if the author has saved changes since then, and editors review the submitted version on a page of its own. Invited instructors set their password from the link in their invitation e-mail. The home page shows its tracks again, publishing no longer hangs, and closing the builder frees the tutorial straight away. Only authors, editors and admins can upload now, with a quota of 20 GB each.

### Upgrade

- Add these to the server's `.env` before `up`: nine `MONGO_PASSWORD_<SERVICE>_SVC` values (one per service) and `PUBLIC_BASE_URL`. `SECRET_KEY` must be at least 32 characters long, or the services refuse to start.
- Run `mongo/init/10-service-users.js` once on the existing MongoDB volume (deployment.md, "MongoDB users").
- A second Redis container, `redis-cache`, starts. The existing `redis` becomes the durable one (`noeviction`, append-only file).
- After the deploy, install the nightly backup timer ([scripts/backup/README.md](scripts/backup/README.md)).

### Added

- `/review/{id}`, where editors review the version that was submitted, and a "Request changes" action in the admin tutorial list. (RISK-5)
- `/accept-invite`, where an invited person sets a password and is signed in. (RISK-24)
- An upload quota for each user, 20 GB by default. (RISK-27)
- Nightly encrypted backups of MongoDB, the media volumes and `.env`, kept on the server (the last 7). There is no copy off the server yet. (RISK-23)
- Kong routes for `/api/v1/health` (for a check from outside) and `/api/v1/auth/invite/`, and POST on notifications. (RISK-18)
- `pyproject.toml` and `uv.lock` in every service. Images install with `uv sync --frozen`, and Dependabot watches the lock files. (RISK-22, ADR-0022)
- The stack smoke test now also checks Kong's routes, the security headers, per-client rate limits, Mosquitto, non-root processes, the per-service MongoDB users, and the whole review workflow end to end (`scripts/ci/workflow_check.py`).

### Changed

- Approve, publish and push-live act on a pinned version. Submitting pins the version under review, and readers and search see only the published version. Authors may keep saving during a review, but those saves need a new review. Push-live publishes the version named in its request. (RISK-5, RISK-6 search part, ADR-0009)
- Two Redis instances: the durable `redis` holds locks, codes, the token blocklist, socket tickets and the video queue; `redis-cache` holds caches, rate limits, pub/sub and MQTT values. (RISK-13, ADR-0027)
- If Kafka doesn't accept an event within 5 seconds, the event waits in `event_outbox` and is sent later, so a saved change no longer returns 500. Consumers commit after handling an event, retry three times, then write it to `event_dead_letters`. (RISK-14)
- mqtt-svc runs one MQTT subscriber per service, chosen through a Redis leader key, so messages no longer arrive twice. (RISK-15)
- The notification hub holds one Redis subscription per worker instead of one per open socket. (RISK-16)
- Tutorial reads are limited to 600 a minute per client address, and page-tree saves are counted per address instead of per token. (RISK-17, RISK-34)
- The home page loads its parts separately, so one failed call no longer leaves it blank. (RISK-1)

### Removed

- Kong's custom entrypoint, which substituted `SECRET_KEY` and printed it, along with `kafka/create-topics.sh`, `auth-svc/utils/email.py`, user-svc's empty consumer and the placeholder broker figures. (RISK-26)
- The author's switch that turned off the sandbox for `html_embed` blocks. (RISK-7)

### Fixed

- Publish, unpublish and push-live never returned, because a Redis cursor loop never ended.
- Kong had no route for `/api/v1/tracks`, so the home page showed no tutorials once any existed, and admins couldn't manage tracks. (RISK-1)
- Editing an asset's name, alt text, focal point or purpose failed, because Kong didn't allow PATCH on assets. (RISK-2)
- Invited people got an inactive account with no password and couldn't sign in without an admin's help. (RISK-24)
- Closing the builder now releases the lock at once instead of after 10 minutes. (RISK-25)
- `versions/compare` was shadowed by `versions/{id}`. Pruning old autosaves could delete pinned versions. Signing in to an account with no password returned 500. A track name was used as a raw regular expression.

### Security

- Only the tutorial's author, an editor or an admin can take its lock, read its draft, save it or restore a version. Before, any signed-in user could. (RISK-3, RISK-4)
- `html_embed` blocks always run in `sandbox="allow-scripts"`. Simulations run with `allow-scripts allow-forms` and must be served over https from another site. (RISK-7, ADR-0010)
- nginx and Kong take the client's real address from the proxy chain. Before, all users shared one set of per-address limits, so a few failed sign-ins from anyone blocked sign-in for everyone. (RISK-17, RISK-32)
- The web app sends security headers: it can be framed only by TechLearn itself, plus `object-src 'none'`, `base-uri`, `form-action`, nosniff, referrer and permissions policies, and HSTS. The script policy only reports for now. (RISK-30)
- Services accept only access tokens, not refresh tokens. (RISK-8)
- WebSocket and media URLs no longer carry the access token. `/ws/notifications` takes a single-use ticket that lasts 30 seconds, and `/ws/mqtt` needs no token. (RISK-12)
- Mosquitto refuses anonymous clients, and `mqtts://` brokers are reached over TLS with certificate checks. (RISK-9, RISK-10, ADR-0013 step 1)
- Only authors, editors and admins can upload, and the upload limits are keyed on the verified user instead of a request header. (RISK-27, RISK-33)
- Every image runs as uid 10001. Each container gets only its own variables, and each service signs in to MongoDB as its own user instead of as root. (RISK-21, RISK-29)
- `email_logs` keeps only the type, recipient and status, and the `email.otp` topic keeps messages for 1 hour instead of 7 days. (RISK-11)

## [0.1.1] - 2026-12-16

Images `sha-791b6b7` · [#2], [#3], [#4], [#6], [#7], [#8], [#9], [#10], [#11], [#12], [#13], [#14]

**Release notes.** Nothing changes for readers, authors or admins. The site now copes when its containers restart in a different order, and the software underneath it is updated.

### Changed

- Service images run on Python 3.15 (was 3.11). The web app is built with Node 26 (was 22) and served by nginx 1.29 (was 1.27). ([#2])
- Frontend libraries: `@sentry/vue` 8 → 11 ([#4]), `@vueuse/core` 11 → 15 ([#6]), and `vue-tsc` 2 → 3 with the type fixes it needed ([#7]). Also 17 minor and patch updates, among them Vue 3.5.47, Vuetify 4.4, Vite 8.4, axios 1.22 and KaTeX 0.19 ([#3]).
- CI runs the service tests and the frontend build on the Python and Node versions the images use, read from the Dockerfiles. ([#14])
- Dependabot no longer proposes PrimeVue 5 or PrimeIcons 8, which need a commercial licence. ([#11])

### Fixed

- nginx crash-looped when it started before `tutorial-svc` or Mosquitto, and it returned 502 after an upstream container was recreated. It now looks up each upstream when a request arrives, and CI checks the nginx configuration. ([#13])
- `scripts/seed-admin.py` couldn't reach MongoDB from the server, and the admin it created got a server error after signing in. The script now runs inside the stack and asks for the admin's full name. ([#9])

### Added

- `CLAUDE.md` and the documentation index ([#12]), the deploy commands for the shared server ([#8]), and reviewed Claude Code skills in `.claude/` ([#10]).

## [0.1.0] - 2026-12-15

Images `sha-ff50eb7` · [#1], on top of the code as it stood on 2026-12-15

**Release notes.** TechLearn is live at https://tutorials.yanacreations.com. Anyone can read published tutorials and browse the parts shop without an account. Signing up with a code sent by e-mail adds quizzes, polls and saved progress. Authors build tutorials in a drag-and-drop builder, editors review them, and admins publish them and run the site.

### Added

The first release. The [PRD](docs/PRD.md), section 6, says what each kind of user can do, requirement by requirement. In short:

- **Reading:** published tutorials without an account; a home page with featured tutorials and banners; tracks, difficulty and tags; search; pages that fold into one column on a phone.
- **Accounts and learning:** sign-up with a one-time code sent by e-mail, sign-in, password reset and account lockout. Progress is kept on the device, or in the account when signed in. Quizzes and polls.
- **Authoring:** a drag-and-drop builder on a 12-column grid with 33 block types (text, media, code, diagrams, maths, quizzes, live data, simulations). It has per-block styling, undo and redo, crash recovery, saved versions, and one editor at a time per tutorial.
- **Review and publishing:** draft → in review → approved → published, with request changes, unpublish and archive, and in-app notifications along the way.
- **Media:** uploads with image optimisation and video conversion in the background, stored on the server or in S3-compatible storage.
- **Live data:** charts, values, gauges and feeds from external MQTT brokers that admins register.
- **Shop:** a catalogue of the hardware the tutorials use.
- **Administration:** users and roles, invitations, the theme, fonts, banners and settings.
- **Operations:** CI on every pull request; images built once, smoke-tested and published to GHCR; Compose layers for production and for the shared server, with memory limits; health checks on every container; deploys by hand only.

### Known problems

Found after the release, from the TAD risk register:

- The tracks API had no gateway route, so the home page showed no tutorials once any existed. Fixed in 0.2.0.
- Publishing, unpublishing and push-live never returned. Fixed in 0.2.0.
- Any signed-in user could lock, read or save any tutorial, and saves made during a review could be published without being reviewed. Fixed in 0.2.0.
- Invited instructors couldn't sign in without an admin's help. Fixed in 0.2.0.
- The built-in MQTT broker accepted anyone, and all users shared one set of per-address rate limits. Fixed in 0.2.0.
- nginx could crash-loop at start, and the seeded admin got a server error after signing in. Fixed in 0.1.1.

---

## About this file

### Versions

The version names a release of the whole product: the images, the Compose files and the configuration they expect.

| Part | Goes up when |
|---|---|
| **MAJOR** | The API contract's major version goes up (a new `/api/v2`), or an upgrade can't be undone by going back to the previous tag (for example, a data change that isn't additive), or a feature people use is removed |
| **MINOR** | Something is added or changed that people notice, or the upgrade needs a step on the server (a new setting, a one-off script) that going back to the previous tag still undoes. *Upgrade* says what to do |
| **PATCH** | Fixes, security fixes, dependency updates with no visible change, and documentation |

Before 1.0.0 the major number stays at 0. A change that would raise the major or the minor number raises the minor, and fixes raise the patch. Version 1.0.0 is tagged at the end of roadmap phase 1, together with API contract 1.0.0 (Roadmap RD-5).

### Keeping it up to date

- **Every pull request** adds its changes under *Unreleased*, in the same pull request. Write them for the people the change affects; don't copy the commit title. Only changes no reader would notice (a typo, a comment) are left out, and their pull request gets the label `no-changelog`. Dependabot's pull requests are summarised in the release pull request instead ([Contribution guide](docs/CONTRIBUTING.md) section 4.4).
- **Every release** is a pull request titled `chore(release): vX.Y.Z`. It moves *Unreleased* under `## [X.Y.Z] - <date>`, adds the release-notes paragraph, the images line and any *Upgrade* steps, and chooses the number from the table above. Its merge commit is tagged `vX.Y.Z` and deployed the same day (deployment.md, "Release").
- **One line per change.** Start with what changed for the reader. Put the IDs from the other documents (`RISK-`, `DATA-`, `API-`, PRD requirements) in brackets at the end, and link the pull request when an entry covers several.
- **Open problems aren't listed here.** They are in the TAD risk register, the findings of the other documents and the Roadmap.

### Decisions of 2026-12-17

The product owner made these decisions while this file was started.

| ID | Topic | Decision |
|---|---|---|
| CL-1 | Start | **Start now, back-filled from the 2026-12-15 launch**, with one entry per production deploy. This replaces the roadmap's "starts at v1.0.0" |
| CL-2 | Names | **Every production deploy is a version tag.** The four deploys before this file were tagged afterwards: `v0.1.0` on `ff50eb7`, `v0.1.1` on `791b6b7`, `v0.2.0` on `07cb12e` and `v0.2.1` on `c6ca915` |
| CL-3 | Numbering | **Strict semantic versioning, before and after 1.0.0.** A phase's end gets no version number of its own (amends roadmap RD-5 and RC-6) |
| CL-4 | What counts as major | **A rollback that doesn't work, a new API major, or a removed feature**, as in the table above. New settings and one-off steps are minor, with *Upgrade* notes |
| CL-5 | Release notes | **A paragraph that opens each entry**, for authors, editors and admins. For notable releases it can also go up as a site banner |
| CL-6 | Upkeep | **Each pull request adds its own lines** under *Unreleased*. A CI check that a code change touches `CHANGELOG.md` joins roadmap item P1-24 |
| CL-7 | Release flow | **First the release pull request, then the tag.** The tagged commit holds its own entry, and only tagged commits are deployed. Each release costs one pull-request CI run and one release run |
| CL-8 | Server tag | **`TECHLEARN_TAG` holds the version** (`0.3.0`, without the `v`), starting with the next deploy. A rollback goes back to the previous version |
| CL-9 | Full manual test pass | **The release that ends a roadmap phase, and any major release**, run every manual test case and both test phones. Other releases run the cases for the areas they touched. Before this, the test plan tied the full pass to "tagged releases" (Test Plans TPD-6, TPD-8) |

Defaults chosen while writing, which can be changed:

| ID | Default |
|---|---|
| CLD-1 | Keep a Changelog's headings, plus *Upgrade* for steps on the server and *Known problems* for the launch entry only |
| CLD-2 | An entry's date is the deploy date, in UTC |
| CLD-3 | The server checks out the release's tag (`git checkout --detach vX.Y.Z`) instead of pulling `main`, so the Compose, Kong and MongoDB configuration on the server matches the images |
| CLD-4 | Tags are annotated (`git tag -a vX.Y.Z -m "TechLearn X.Y.Z"`), and the tag run checks for the changelog entry before it re-tags any image |
| CLD-5 | An urgent fix ([Contribution guide](docs/CONTRIBUTING.md) section 4.9) may carry its own release: the fix's pull request also moves *Unreleased* under the new version. Rolling back is still quicker |
| CLD-6 | Dependabot's updates go into the release pull request: one line per major update, and one line for each group of minor and patch updates |

[Unreleased]: https://github.com/tajay59/techlearn-app/compare/v0.15.1...HEAD
[0.15.1]: https://github.com/tajay59/techlearn-app/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/tajay59/techlearn-app/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/tajay59/techlearn-app/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/tajay59/techlearn-app/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/tajay59/techlearn-app/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/tajay59/techlearn-app/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/tajay59/techlearn-app/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/tajay59/techlearn-app/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/tajay59/techlearn-app/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/tajay59/techlearn-app/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/tajay59/techlearn-app/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/tajay59/techlearn-app/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/tajay59/techlearn-app/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/tajay59/techlearn-app/tree/v0.3.0
[0.2.1]: https://github.com/tajay59/techlearn/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/tajay59/techlearn/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/tajay59/techlearn/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/tajay59/techlearn/tree/v0.1.0
[#1]: https://github.com/tajay59/techlearn/pull/1
[#2]: https://github.com/tajay59/techlearn/pull/2
[#3]: https://github.com/tajay59/techlearn/pull/3
[#4]: https://github.com/tajay59/techlearn/pull/4
[#6]: https://github.com/tajay59/techlearn/pull/6
[#7]: https://github.com/tajay59/techlearn/pull/7
[#8]: https://github.com/tajay59/techlearn/pull/8
[#9]: https://github.com/tajay59/techlearn/pull/9
[#10]: https://github.com/tajay59/techlearn/pull/10
[#11]: https://github.com/tajay59/techlearn/pull/11
[#12]: https://github.com/tajay59/techlearn/pull/12
[#13]: https://github.com/tajay59/techlearn/pull/13
[#14]: https://github.com/tajay59/techlearn/pull/14
[#15]: https://github.com/tajay59/techlearn/pull/15
[#16]: https://github.com/tajay59/techlearn/pull/16
[#17]: https://github.com/tajay59/techlearn/pull/17
[#18]: https://github.com/tajay59/techlearn/pull/18
[#19]: https://github.com/tajay59/techlearn/pull/19
[#20]: https://github.com/tajay59/techlearn/pull/20
[#22]: https://github.com/tajay59/techlearn/pull/22
[#23]: https://github.com/tajay59/techlearn/pull/23
[#60]: https://github.com/tajay59/techlearn/pull/60
[#61]: https://github.com/tajay59/techlearn/pull/61
[#62]: https://github.com/tajay59/techlearn/pull/62
[#63]: https://github.com/tajay59/techlearn/pull/63
[app#6]: https://github.com/tajay59/techlearn-app/pull/6
[app#11]: https://github.com/tajay59/techlearn-app/pull/11
[app#18]: https://github.com/tajay59/techlearn-app/pull/18
[app#42]: https://github.com/tajay59/techlearn-app/pull/42
[app#58]: https://github.com/tajay59/techlearn-app/pull/58
[app#61]: https://github.com/tajay59/techlearn-app/pull/61
[app#65]: https://github.com/tajay59/techlearn-app/pull/65
[app#67]: https://github.com/tajay59/techlearn-app/pull/67
[app#69]: https://github.com/tajay59/techlearn-app/pull/69
[app#74]: https://github.com/tajay59/techlearn-app/pull/74
[app#70]: https://github.com/tajay59/techlearn-app/pull/70
[app#71]: https://github.com/tajay59/techlearn-app/pull/71
[app#72]: https://github.com/tajay59/techlearn-app/pull/72
[app#76]: https://github.com/tajay59/techlearn-app/pull/76
[app#78]: https://github.com/tajay59/techlearn-app/pull/78
[app#79]: https://github.com/tajay59/techlearn-app/pull/79
[app#80]: https://github.com/tajay59/techlearn-app/pull/80
[app#81]: https://github.com/tajay59/techlearn-app/pull/81
[app#2]: https://github.com/tajay59/techlearn-app/pull/2
[app#48]: https://github.com/tajay59/techlearn-app/pull/48
[app#59]: https://github.com/tajay59/techlearn-app/pull/59
[app#77]: https://github.com/tajay59/techlearn-app/pull/77
[app#82]: https://github.com/tajay59/techlearn-app/pull/82
[app#85]: https://github.com/tajay59/techlearn-app/pull/85
[app#87]: https://github.com/tajay59/techlearn-app/pull/87
[app#88]: https://github.com/tajay59/techlearn-app/pull/88
[app#83]: https://github.com/tajay59/techlearn-app/pull/83
[app#90]: https://github.com/tajay59/techlearn-app/pull/90
[app#91]: https://github.com/tajay59/techlearn-app/pull/91
[app#93]: https://github.com/tajay59/techlearn-app/pull/93
[app#94]: https://github.com/tajay59/techlearn-app/pull/94
[app#95]: https://github.com/tajay59/techlearn-app/pull/95
[app#96]: https://github.com/tajay59/techlearn-app/pull/96
[app#98]: https://github.com/tajay59/techlearn-app/pull/98
[app#99]: https://github.com/tajay59/techlearn-app/pull/99
[app#100]: https://github.com/tajay59/techlearn-app/pull/100
[app#101]: https://github.com/tajay59/techlearn-app/pull/101
[app#102]: https://github.com/tajay59/techlearn-app/pull/102
[app#104]: https://github.com/tajay59/techlearn-app/pull/104
[app#105]: https://github.com/tajay59/techlearn-app/pull/105
[app#106]: https://github.com/tajay59/techlearn-app/pull/106
[app#107]: https://github.com/tajay59/techlearn-app/pull/107
[app#108]: https://github.com/tajay59/techlearn-app/pull/108
[app#109]: https://github.com/tajay59/techlearn-app/pull/109
[app#110]: https://github.com/tajay59/techlearn-app/pull/110
[app#111]: https://github.com/tajay59/techlearn-app/pull/111
[app#112]: https://github.com/tajay59/techlearn-app/pull/112
[app#113]: https://github.com/tajay59/techlearn-app/pull/113
[app#114]: https://github.com/tajay59/techlearn-app/pull/114
[app#115]: https://github.com/tajay59/techlearn-app/pull/115
[app#116]: https://github.com/tajay59/techlearn-app/pull/116
[app#117]: https://github.com/tajay59/techlearn-app/pull/117
[app#118]: https://github.com/tajay59/techlearn-app/pull/118
[app#119]: https://github.com/tajay59/techlearn-app/pull/119
[app#120]: https://github.com/tajay59/techlearn-app/pull/120
[app#121]: https://github.com/tajay59/techlearn-app/pull/121
[app#124]: https://github.com/tajay59/techlearn-app/pull/124
[app#128]: https://github.com/tajay59/techlearn-app/pull/128
[app#125]: https://github.com/tajay59/techlearn-app/pull/125
[app#126]: https://github.com/tajay59/techlearn-app/pull/126
[app#127]: https://github.com/tajay59/techlearn-app/pull/127
[app#130]: https://github.com/tajay59/techlearn-app/pull/130
[app#132]: https://github.com/tajay59/techlearn-app/pull/132
[app#133]: https://github.com/tajay59/techlearn-app/pull/133
[app#134]: https://github.com/tajay59/techlearn-app/pull/134
[app#135]: https://github.com/tajay59/techlearn-app/pull/135
[app#139]: https://github.com/tajay59/techlearn-app/pull/139
[app#141]: https://github.com/tajay59/techlearn-app/pull/141
