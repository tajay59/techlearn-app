### Added

- Browser tests of the first seven journeys: reading, signing up, resetting a password, building with every block, publishing, pushing a fix live, and the editing locks. They run in Chromium, on a computer's and a phone's screen, for every pull request, and in Firefox and WebKit too before a release's images are promoted. Every page they visit is checked for accessibility. `e2e/README.md` says how to run them. (P1-22)
- A test layer for the stack, `docker-compose.test.yml` (a mail catcher, a test broker, HTTPS), and one set of test data, `tests/seed/seed.py`, for the browser tests and the manual pass before a release. (P1-22)
- Read-only tests of the live site, for after a deploy: `npm run test:prod` in `e2e/`. And an issue template, *Release test*, with the manual pass as a checklist. (P1-22)

### Fixed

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
