---
name: Release test
about: The plan and results for one release, before it is deployed
title: "Release test: vX.Y.Z"
labels: release-test
---

## Release
- Version: `vX.Y.Z` (the release pull request's merge commit); images `sha-<commit>`
- Changelog: the `## [X.Y.Z]` entry in CHANGELOG.md, with its *Upgrade* steps
- Pull requests in it: #…, #…
- PRD areas touched: <READ, BLD, …>

## Gates
- [ ] CI green on these images, including the browser tests in Firefox and WebKit on `main`; every flaky test in that run has an issue
- [ ] No open S1 or S2 bug, except those whose fix is in this release and re-tested on its images
- [ ] Manual pass (Test Strategy 9.4) on a local stack with these images, with the test layer and the seed (`e2e/README.md`):
  - [ ] 1. Read a published tutorial without an account, on a real phone
  - [ ] 2. Sign up with an e-mail code (read it in Mailpit), sign out, sign in
  - [ ] 3. As an author: create a tutorial, add blocks of different kinds, style one, save, preview
  - [ ] 4. Upload an image and a short video; wait for the video to be ready
  - [ ] 5. Submit; as an editor, request changes, then approve; as an admin, publish; read it as a reader
  - [ ] 6. Place a live-data block on the test broker and watch a value arrive
  - [ ] 7. As an admin, change a setting or a banner and see it on the home page
  - [ ] 8. Look at what this release changed, and at its pull requests' notes

## Cases to run by hand
<!-- From docs/testing/README.md section 5.2: the touched areas' cases not yet
     automated, their manual cases, the cases fixed in this release, and on a
     phase-end or major release every manual case. One line each. -->
- [ ] TC-…  <title>  (result: pass / fail → #bug)

## Bugs raised
- #… (S…) TC-…

## Deploy
- [ ] Deployed <date, time>; `TECHLEARN_TAG=X.Y.Z`
- [ ] `@prod` tests passed: `npm run test:prod` in `e2e/` (Test Strategy 9.5)
