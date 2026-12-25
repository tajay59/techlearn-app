# TechLearn: Test Plans and Test Cases

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](../PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-17. Records the product owner's decisions of 2026-12-16 (section 2) and the defaults chosen while writing (section 12). No questions remain open |
| **Describes** | The PRD's live and partial requirements as built on `main` at `c6ca915`, and how each release is tested before it is deployed. Expected results come from the PRD, the [App Flow Document](../APD.md) and the code. No case has been run yet |
| **Related** | [Test Strategy](../TEST_STRATEGY.md) (#10) · [PRD](../PRD.md) · [TRD](../TRD.md) · [App Flow Document](../APD.md) · Roadmap · [Contribution Guide](../CONTRIBUTING.md) |

This is #15 in the documentation index. The [Test Strategy](../TEST_STRATEGY.md) says which kinds of test exist and when they stop a change. This document holds the cases, step by step with their expected results, and the plan each release follows before it is deployed.

## Contents

1. [Summary](#1-summary)
2. [Decisions of 2026-12-16](#2-decisions-of-2026-12-16)
3. [Scope](#3-scope)
4. [The case catalogue](#4-the-case-catalogue)
5. [The release test](#5-the-release-test)
6. [Coverage of the PRD](#6-coverage-of-the-prd)
7. [Manual cases](#7-manual-cases)
8. [EngSpec acceptance criteria](#8-engspec-acceptance-criteria)
9. [Expected to fail today](#9-expected-to-fail-today)
10. [Findings](#10-findings)
11. [Follow-ups for other documents](#11-follow-ups-for-other-documents)
12. [Defaults chosen while writing](#12-defaults-chosen-while-writing)
13. [Coverage of the index's requirements](#13-coverage-of-the-indexs-requirements)

---

## 1. Summary

- **214 cases in 13 files**, one file per PRD area, in [`cases/`](cases/). Together they cover all 70 live and partial PRD requirements (section 6), and SER-1 to SER-10, which are built in #83 but still marked Planned until they are deployed (18 cases in [series.md](cases/series.md)). The other 19 planned requirements get their cases when they are built.
- **Each case** has an ID such as `TC-BLD-04`, the requirements it proves, who performs it, numbered steps and an expected result. It also says how it runs, and whether reading the code predicts it passes today.
- **206 cases are meant for automation** in the end-to-end journeys (J-1 to J-18) or the services' API tests; their Playwright tests carry the case ID in their titles (`e2e/`, since 2026-12-22 for J-1 to J-7 and since 2026-12-24 for J-8 to J-14). **8 are manual**, and two automated ones also have a manual part (section 7): real phones, a screen reader, the keyboard, real inboxes and browsers.
- **Each release gets a GitHub issue** from a template (section 5): what is in it, which cases to run, the results, and the bugs raised. Nothing is committed per deploy.
- **33 cases are expected to fail today** (section 9). Several failed on requirements the PRD marked Live; its draft 5 (2026-12-17) moved BLD-1, BLD-7, LRN-5, ACC-6, PUB-7, NTF-1, 2, 3 and 6, SHOP-4 and ADM-3 to Partial. The [traceability matrix](../RTM.md#7-statuses-the-cases-contradict) lists the Live requirements a case still contradicts. Writing the cases found five new problems (TPF-1 to TPF-5, section 10), and the tests written since then twenty more (TPF-6 to TPF-25).
- **EngSpec's acceptance criteria AC-01 to AC-30** are mapped in section 8: 20 kept, 8 changed by later decisions, 2 dropped.

## 2. Decisions of 2026-12-16

| ID | Question | Decision | Consequences |
|---|---|---|---|
| TP-1 | Where do the test cases live? | **A catalogue in `docs/testing/cases/`**, one Markdown file per PRD area. Every case has an ID and the PRD IDs it proves. A case that is automated names its Playwright test, which carries the case ID in its title, and is no longer run by hand | One list of everything that must be true. The steps aren't written twice: the case is the specification of its test |
| TP-2 | Where are a release's plan and results recorded? | **A GitHub issue per release**, from the template in section 5.3, labelled `release-test`. Results are ticked there; failures link the bug issues they raise. The issue closes when the release is deployed and the production check has passed | Fits the issues and milestones the roadmap uses (Roadmap RD-4). Nothing is committed per deploy |
| TP-3 | How much is written now? | **Full cases for every live and partial PRD requirement**, now | 212 cases then. Planned requirements get theirs with the feature, in the same pull request (Test Strategy TD-6) |

## 3. Scope

**In scope:** what a person can see and do for each live or partial PRD requirement; the browser and accessibility checks of TRD CMP-1 to CMP-3; and the limits on embedded content (PRD PLT-2), because a reader would notice those first.

**Covered elsewhere:**

| What | Where |
|---|---|
| The rules inside each service (workflow transitions, page-tree validation, locks, tokens) | Unit and API tests: [Test Strategy](../TEST_STRATEGY.md#5-critical-modules-and-coverage) section 5 |
| Speed and capacity (TRD PERF and CAP) | Load tests: Test Strategy section 4.6 |
| Contracts between the SPA, the API and events | Contract tests: Test Strategy section 4.3 |
| Backups, restores, the move to the own server | Infrastructure Plan; the Disaster Recovery Plan (#22) |
| Threats beyond embedded content | Security and Threat Model |

**Where cases run:** on a local stack running the release's images, loaded with the seed (Test Strategy sections 7.1 and 7.2), with Mailpit for e-mail and the test MQTT broker. Never against production, except the read-only `@prod` checks after a deploy (Test Strategy section 9.5) and TC-PLT-10, which only reads the server's configuration.

## 4. The case catalogue

### 4.1 Files

| File | PRD section | Requirements | Cases |
|---|---|---|---|
| [reading.md](cases/reading.md) | 6.1 Reading and discovery | READ-1 to READ-6 | 15 |
| [learning.md](cases/learning.md) | 6.2 Learning and progress | LRN-1 to LRN-7 | 16 |
| [accounts.md](cases/accounts.md) | 6.3 Accounts and access | ACC-1, ACC-2, ACC-3, ACC-4, ACC-5, ACC-6, ACC-8, ACC-9 | 23 |
| [builder.md](cases/builder.md) | 6.4 Authoring | BLD-1 to BLD-11 | 27 |
| [blocks.md](cases/blocks.md) | 6.6 Blocks | BLK-1 | 10 |
| [media.md](cases/media.md) | 6.7 Media | MED-1 to MED-6 | 15 |
| [publishing.md](cases/publishing.md) | 6.8 Review and publishing | PUB-1 to PUB-7 | 18 |
| [notifications.md](cases/notifications.md) | 6.9 Notifications | NTF-1 to NTF-7 | 12 |
| [live-data.md](cases/live-data.md) | 6.10 Live data (MQTT) | LIVE-1 to LIVE-5 | 10 |
| [shop.md](cases/shop.md) | 6.11 Shop | SHOP-1, SHOP-2, SHOP-4 | 9 |
| [admin.md](cases/admin.md) | 6.12 Administration | ADM-1 to ADM-6 | 14 |
| [platform.md](cases/platform.md) | 6.13 Product qualities | PLT-1 to PLT-4 | 13 |
| [series.md](cases/series.md) | 6.5 Series | SER-1 to SER-10 | 17 |

### 4.2 A case

```markdown
### TC-LRN-01 An anonymous reader resumes where they stopped

*Proves* LRN-1 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, open the seed's published tutorial and scroll about halfway. …
2. Go to `/learn`, then open the same tutorial again.

**Expected:** The page scrolls back to the last block read and says "Resuming at n%" …
```

- **ID.** `TC-<area>-<nn>`, where the area is the PRD prefix: READ, LRN, ACC, BLD, SER, BLK, MED, PUB, NTF, LIVE, SHOP, ADM or PLT. Numbers run in file order and are never reused; a case that is no longer needed keeps its heading, marked "Retired" with the reason. (The Test Strategy's defaults TC-1 to TC-4 have no area and are something else.)
- **Proves.** The PRD requirements, and sometimes TRD requirements, that the case shows working. A requirement can have several cases; a case can prove several requirements.
- **Run.**
  - `auto, J-n`: belongs to journey J-n of the [Test Strategy](../TEST_STRATEGY.md#6-end-to-end-journeys) and becomes a Playwright test whose title starts with the case ID, for example `test('TC-LRN-01 an anonymous reader resumes where they stopped', …)`. A failing test therefore names its case.
  - `auto, API tests`: checked in the services' API tests, because a browser can't reach the condition (a clock moved forward, a raw request, a database read).
  - `manual`: done by a person, every time (section 7).
  - Until its Playwright test exists, an `auto` case is run by hand when a release touches its area (section 5.2).
- **As.** The seed user or role who performs it.
- **Today.** What reading the code and the APD at `c6ca915` predicts: `pass`; `fail (ID)` with the finding that explains it; or `not built (ID)` for a decided behaviour not built yet. "pass, with FLOW-n" means it passes, but a known side problem shows. "pass since PR #60" marks cases that failed at `c6ca915` and are fixed on `main` since 2026-12-18, not yet deployed. This is a prediction, not a result: results are recorded in the release issue (section 5.4).
- **Steps** say what to do, not how to click; **Expected** quotes on-screen text exactly, in quotation marks.
- **Changes with** names a decision that isn't built yet and will change the expected result. The pull request that builds it updates the case.

### 4.3 The seed

Cases use the names of the Test Strategy's seed (section 7.2):

| Name in a case | Seed data |
|---|---|
| the seed admin, editor, author, viewer, student | One active user per role, with known passwords; plus an inactive user and an invited one |
| the seed draft, in-review, approved, published, archived tutorial | One tutorial in each status, owned by the seed author |
| the every-block tutorial | A published tutorial with every block type the server accepts, including a quiz, a poll and a procedure |
| the seed PNG, MP4 and PDF | `tests/seed/files/` |
| the test broker and the test topic | A password-protected Mosquitto from the test Compose layer |
| the seed products | Three products: one out of stock, one linked to a published tutorial |

The seed also has what these cases need besides: a second student, enough published tutorials to fill more than one Learn page, page trees saved at older schema versions, a damaged video and a large photo.

### 4.4 Keeping cases true

- A pull request that changes what a case describes updates the case, its *Today* and its *Run* (Contribution Guide section 9).
- A bug fix whose bug no case would have caught adds a case, or a step to one.
- A new PRD requirement gets its cases in the pull request that builds it (Test Strategy TD-6).
- When a requirement's wording changes in the PRD, its cases are checked against the new wording in the same pull request.

## 5. The release test

### 5.1 When

Before every deploy to production (Test Strategy TD-5). Every deploy is a version tag ([changelog](../../CHANGELOG.md) CL-2). The release that ends a roadmap phase, and any major release, add the checks in step 4 of section 5.2 (decision of 2026-12-17, TPD-6).

### 5.2 What to run

1. **Always:** CI green on the release's images (Test Strategy sections 9.1 and 9.2), then the 30-minute manual pass (section 9.4) on a local stack running those images.
2. **The areas the release changed:** list the PRD areas its pull requests touch. Run those areas' cases that aren't automated yet, and their manual cases.
3. **Fixes:** every case whose *Today* a pull request in the release changed, to confirm the fix.
4. **The release that ends a roadmap phase (v1.0.0 for Phase 1), and any major release:** every manual case (section 7), and TC-PLT-11 in each browser family.

### 5.3 The issue template

[`.github/ISSUE_TEMPLATE/release-test.md`](../../.github/ISSUE_TEMPLATE/release-test.md): **New issue › Release test** on GitHub. It holds what is in the release, the gates with the manual pass as a checklist, the cases to run by hand, the bugs raised, and the deploy.

### 5.4 Recording results and bugs

- Tick each case; for a failure, write what happened and link the bug.
- A failure is filed as a GitHub issue labelled `bug` and `S1` to `S4` (Test Strategy section 8), naming the release, the case ID and the requirement. A security failure is not filed as an issue: it is recorded in the Security and Threat Model's threat row, and the release issue names only the threat (Test Strategy section 8.1).
- A failure already tracked (a case whose *Today* is `fail`) links its existing issue and isn't filed again.
- The release is deployed only if the gates in section 5.3 are ticked. The issue is closed after the `@prod` checks, with the deployed tag recorded.

### 5.5 Before the first release test

The failures predicted in section 9 are filed once as issues with severities, so later runs link them instead of rediscovering them. Several are S2 under the Test Strategy's scale (a main journey broken, such as FLOW-3 and TPF-1); they stop a deploy until they are fixed (TPD-7).

## 6. Coverage of the PRD

Every requirement of PRD section 6, with the cases that prove it, the journeys they belong to, and the cases expected to fail today. A link opens the requirement's cases. The [traceability matrix](../RTM.md) adds each requirement's status in the PRD, its design, code and roadmap links, and what its cases show; it is kept up to date by a script, this table by hand.

| Requirement | Cases | Journeys | Failing today |
|---|---|---|---|
| [READ-1](cases/reading.md#read-1-read-without-an-account) | TC-READ-01, TC-READ-02, TC-READ-03, TC-PLT-01 | J-1, J-5 | — |
| [READ-2](cases/reading.md#read-2-home-page) | TC-READ-04, TC-READ-05, TC-ADM-10, TC-ADM-11 | J-1, J-15 | TC-READ-05 |
| [READ-3](cases/reading.md#read-3-browse-by-track) | TC-READ-05, TC-READ-06, TC-READ-07 | J-1 | TC-READ-05 |
| [READ-4](cases/reading.md#read-4-search) | TC-READ-08, TC-READ-09, TC-READ-10, TC-READ-11 | J-13 | TC-READ-09 |
| [READ-5](cases/reading.md#read-5-phones) | TC-READ-12, TC-READ-13 | J-1 | — |
| [READ-6](cases/reading.md#read-6-search-engines-and-shared-links) | TC-READ-14, TC-READ-15 | J-1 | TC-READ-15 |
| [LRN-1](cases/learning.md#lrn-1-place-remembered-on-this-device) | TC-LRN-01, TC-LRN-02, TC-LRN-03, TC-LRN-05 | J-1, J-12 | TC-LRN-02 |
| [LRN-2](cases/learning.md#lrn-2-progress-saved-to-the-account) | TC-LRN-04, TC-LRN-05, TC-LRN-06 | J-12 | — |
| [LRN-3](cases/learning.md#lrn-3-my-learning) | TC-LRN-06, TC-LRN-07, TC-LRN-08, TC-LRN-09 | J-12 | — |
| [LRN-4](cases/learning.md#lrn-4-quizzes) | TC-LRN-10, TC-LRN-11, TC-LRN-12 | J-12 | — |
| [LRN-5](cases/learning.md#lrn-5-signed-out-readers-on-quizzes-and-polls) | TC-LRN-12, TC-LRN-13 | J-12 | — |
| [LRN-6](cases/learning.md#lrn-6-polls) | TC-LRN-14 | J-12 | — |
| [LRN-7](cases/learning.md#lrn-7-flashcards-and-procedures) | TC-LRN-15, TC-LRN-16 | J-12 | — |
| [ACC-1](cases/accounts.md#acc-1-sign-up) | TC-ACC-01, TC-ACC-02, TC-ACC-03, TC-ACC-04, TC-ACC-05, TC-ACC-06, TC-NTF-11 | J-2, J-3, J-15 | — |
| [ACC-2](cases/accounts.md#acc-2-self-sign-up-on-and-off) | TC-ACC-07 | J-15 | — |
| [ACC-3](cases/accounts.md#acc-3-log-in-stay-logged-in-log-out) | TC-ACC-08, TC-ACC-09, TC-ACC-10, TC-ACC-11, TC-ACC-12, TC-ADM-03 | J-2, J-15 | TC-ACC-12 |
| [ACC-4](cases/accounts.md#acc-4-reset-a-forgotten-password) | TC-ACC-13, TC-ACC-14, TC-ACC-15, TC-ACC-16, TC-ACC-31, TC-NTF-11 | J-2, J-3, J-15 | — |
| [ACC-5](cases/accounts.md#acc-5-protection-from-password-guessing) | TC-ACC-02, TC-ACC-15, TC-ACC-17, TC-ACC-18, TC-ACC-28 | J-2, J-3 | — |
| [ACC-6](cases/accounts.md#acc-6-edit-my-profile) | TC-ACC-19 | J-17 | TC-ACC-19 |
| ACC-7 | Written when it is built | — | — |
| [ACC-8](cases/accounts.md#acc-8-invitations) | TC-ACC-20, TC-ACC-21, TC-ACC-22, TC-NTF-11 | J-2, J-3, J-15 | — |
| [ACC-9](cases/accounts.md#acc-9-one-reader-role) | TC-ACC-35 | J-2, J-15 | — |
| [ACC-10](cases/accounts.md#acc-10-two-step-sign-in) | TC-ACC-24, TC-ACC-25, TC-ACC-29, TC-ACC-32, TC-ACC-33 | — | — |
| [BLD-1](cases/builder.md#bld-1-create-a-tutorial) | TC-BLD-01, TC-BLD-02, TC-BLD-03, TC-BLD-04 | J-4 | TC-BLD-02, TC-BLD-03 |
| [BLD-2](cases/builder.md#bld-2-blocks-on-a-page-grid) | TC-BLD-05, TC-BLD-06, TC-BLD-07 | J-4 | — |
| [BLD-3](cases/builder.md#bld-3-settings-without-code) | TC-BLD-08 | J-4 | — |
| [BLD-4](cases/builder.md#bld-4-block-styles) | TC-BLD-09, TC-BLD-10 | J-10 | — |
| [BLD-5](cases/builder.md#bld-5-a-tutorials-own-theme) | TC-BLD-11, TC-ADM-08 | J-10, J-15 | — |
| [BLD-6](cases/builder.md#bld-6-undo-and-redo) | TC-BLD-12 | J-9 | — |
| [BLD-7](cases/builder.md#bld-7-saving-and-recovery) | TC-BLD-13, TC-BLD-14, TC-BLD-15, TC-BLD-16, TC-BLD-17, TC-BLD-18 | J-4, J-8, J-9 | TC-BLD-14, TC-BLD-15, TC-BLD-16 |
| [BLD-8](cases/builder.md#bld-8-version-history) | TC-BLD-13, TC-BLD-19, TC-BLD-20 | J-4, J-8 | TC-BLD-20 |
| [BLD-9](cases/builder.md#bld-9-editing-locks) | TC-BLD-21, TC-BLD-22, TC-BLD-23, TC-BLD-24, TC-ADM-12 | J-7 | TC-ADM-12 |
| [BLD-10](cases/builder.md#bld-10-preview) | TC-BLD-25 | J-4 | — |
| [BLD-11](cases/builder.md#bld-11-accessibility-warnings) | TC-BLD-26, TC-BLD-27 | J-10 | TC-BLD-27 |
| BLD-12 | Written when it is built | — | — |
| SER-1 | Written when it is built | — | — |
| SER-2 | Written when it is built | — | — |
| SER-3 | Written when it is built | — | — |
| SER-4 | Written when it is built | — | — |
| SER-5 | Written when it is built | — | — |
| SER-6 | Written when it is built | — | — |
| SER-7 | Written when it is built | — | — |
| SER-8 | Written when it is built | — | — |
| SER-9 | Written when it is built | — | — |
| SER-10 | Written when it is built | — | — |
| SER-11 | Written when it is built | — | — |
| SER-12 | Written when it is built | — | — |
| SER-13 | Written when it is built | — | — |
| SER-14 | Written when it is built | — | — |
| SER-15 | Written when it is built | — | — |
| SER-16 | Written when it is built | — | — |
| [BLK-1](cases/blocks.md#blk-1-content-blocks) | TC-READ-02, TC-LRN-16, TC-BLK-01, TC-BLK-02, TC-BLK-03, TC-BLK-04, TC-BLK-05, TC-BLK-06, TC-BLK-07, TC-BLK-08, TC-BLK-09, TC-BLK-10, TC-LIVE-05, TC-PLT-02, TC-PLT-03 | J-1, J-4, J-12, J-14 | TC-BLK-03, TC-BLK-05, TC-BLK-07, TC-LIVE-05 |
| BLK-2 | Written when it is built | — | — |
| BLK-3 | Written when it is built | — | — |
| [MED-1](cases/media.md#med-1-images) | TC-BLK-02, TC-MED-01, TC-MED-02 | J-4, J-11 | — |
| [MED-2](cases/media.md#med-2-videos) | TC-MED-03, TC-MED-04, TC-MED-05, TC-MED-06, TC-NTF-07, TC-NTF-08 | J-11 | TC-NTF-07, TC-NTF-08 |
| [MED-3](cases/media.md#med-3-video-size-limit) | TC-MED-05, TC-MED-07 | J-11 | TC-MED-07 |
| [MED-4](cases/media.md#med-4-youtube-and-vimeo) | TC-BLK-02, TC-MED-08 | J-4, J-11 | — |
| [MED-5](cases/media.md#med-5-pdfs-and-downloads) | TC-BLK-02, TC-MED-02, TC-MED-09, TC-MED-10 | J-4, J-11 | TC-MED-10 |
| [MED-6](cases/media.md#med-6-the-asset-library) | TC-MED-11, TC-MED-12, TC-MED-13, TC-MED-14, TC-MED-15 | J-11 | TC-MED-12 |
| [PUB-1](cases/publishing.md#pub-1-submit-for-review) | TC-PUB-01, TC-PUB-02, TC-PUB-03, TC-PUB-04, TC-PUB-19 | J-5 | — |
| [PUB-2](cases/publishing.md#pub-2-review) | TC-PUB-03, TC-PUB-05, TC-PUB-06, TC-PUB-07 | J-5 | — |
| [PUB-3](cases/publishing.md#pub-3-publish-unpublish-archive) | TC-PUB-06, TC-PUB-07, TC-PUB-08, TC-PUB-09, TC-PUB-10, TC-PUB-11 | J-5 | — |
| [PUB-4](cases/publishing.md#pub-4-only-reviewed-content-reaches-readers) | TC-READ-03, TC-PUB-08, TC-PUB-10, TC-PUB-12, TC-PUB-13 | J-5, J-10 | TC-PUB-13 |
| [PUB-5](cases/publishing.md#pub-5-push-fixes-live) | TC-PUB-14, TC-PUB-15 | J-6 | — |
| [PUB-6](cases/publishing.md#pub-6-who-may-edit) | TC-PUB-04, TC-PUB-16, TC-PUB-17 | J-5 | — |
| [PUB-7](cases/publishing.md#pub-7-workflow-record) | TC-PUB-18 | J-15 | — |
| [NTF-1](cases/notifications.md#ntf-1-submitted-for-review) | TC-NTF-01, TC-NTF-09, TC-NTF-10 | J-5 | TC-NTF-01, TC-NTF-09, TC-NTF-10 |
| [NTF-2](cases/notifications.md#ntf-2-approved) | TC-NTF-02, TC-NTF-09, TC-NTF-10 | J-5 | TC-NTF-02, TC-NTF-09, TC-NTF-10 |
| [NTF-3](cases/notifications.md#ntf-3-published-or-unpublished) | TC-NTF-03, TC-NTF-04, TC-NTF-09, TC-NTF-10 | J-5 | TC-NTF-03, TC-NTF-04, TC-NTF-09, TC-NTF-10 |
| [NTF-4](cases/notifications.md#ntf-4-changes-requested) | TC-NTF-05, TC-NTF-09, TC-NTF-10 | J-5 | TC-NTF-05, TC-NTF-09, TC-NTF-10 |
| [NTF-5](cases/notifications.md#ntf-5-lock-force-released) | TC-NTF-06, TC-NTF-09, TC-NTF-10 | J-5, J-7 | TC-NTF-06, TC-NTF-09, TC-NTF-10 |
| [NTF-6](cases/notifications.md#ntf-6-video-ready-or-failed) | TC-MED-03, TC-MED-04, TC-NTF-07, TC-NTF-08, TC-NTF-09, TC-NTF-10 | J-5, J-11 | TC-NTF-07, TC-NTF-08, TC-NTF-09, TC-NTF-10 |
| [NTF-7](cases/notifications.md#ntf-7-account-e-mails) | TC-ACC-01, TC-ACC-13, TC-ACC-20, TC-NTF-11, TC-NTF-12 | J-2, J-3, J-15 | — |
| [LIVE-1](cases/live-data.md#live-1-connect-external-brokers) | TC-LIVE-01, TC-LIVE-02, TC-LIVE-03, TC-LIVE-04 | J-14 | TC-LIVE-04 |
| [LIVE-2](cases/live-data.md#live-2-place-live-data-blocks) | TC-BLK-08, TC-LIVE-05, TC-LIVE-06 | J-14 | TC-LIVE-05, TC-LIVE-06 |
| [LIVE-3](cases/live-data.md#live-3-latest-value-then-live-updates) | TC-LIVE-07, TC-LIVE-08 | J-14 | TC-LIVE-08 |
| [LIVE-4](cases/live-data.md#live-4-no-account-needed) | TC-LIVE-09, TC-PLT-01 | J-1, J-14 | — |
| [LIVE-5](cases/live-data.md#live-5-check-that-data-is-arriving) | TC-LIVE-10 | J-14 | — |
| LIVE-6 | Written when it is built | — | — |
| [SHOP-1](cases/shop.md#shop-1-browse-the-catalogue) | TC-SHOP-01, TC-SHOP-02, TC-SHOP-03 | J-16 | TC-SHOP-03 |
| [SHOP-2](cases/shop.md#shop-2-from-a-part-to-its-tutorials) | TC-SHOP-04, TC-SHOP-05 | J-16 | TC-SHOP-05 |
| SHOP-3 | Written when it is built | — | — |
| [SHOP-4](cases/shop.md#shop-4-manage-products) | TC-SHOP-06, TC-SHOP-07, TC-SHOP-08, TC-SHOP-09 | J-16 | TC-SHOP-06, TC-SHOP-07 |
| SHOP-5 | Written when it is built | — | — |
| SHOP-6 | Written when it is built | — | — |
| [ADM-1](cases/admin.md#adm-1-people-and-roles) | TC-ADM-01, TC-ADM-02, TC-ADM-03, TC-ADM-04, TC-ADM-05 | J-15 | TC-ADM-04 |
| [ADM-2](cases/admin.md#adm-2-theme-and-fonts) | TC-BLD-10, TC-ADM-05, TC-ADM-06, TC-ADM-07, TC-ADM-08 | J-10, J-15 | — |
| [ADM-3](cases/admin.md#adm-3-site-name-description-and-banners) | TC-ADM-05, TC-ADM-09, TC-ADM-10 | J-15 | TC-ADM-09 |
| [ADM-4](cases/admin.md#adm-4-tracks) | TC-ADM-05, TC-ADM-11 | J-15 | — |
| [ADM-5](cases/admin.md#adm-5-editing-locks) | TC-NTF-06, TC-ADM-05, TC-ADM-12 | J-7 | TC-NTF-06, TC-ADM-12 |
| [ADM-6](cases/admin.md#adm-6-how-tutorials-are-used) | TC-ADM-05, TC-ADM-13, TC-ADM-14 | J-15 | TC-ADM-14 |
| [PLT-1](cases/platform.md#plt-1-reading-is-free) | TC-READ-01, TC-LRN-12, TC-LIVE-09, TC-PLT-01 | J-1, J-12, J-14 | — |
| [PLT-2](cases/platform.md#plt-2-embedded-content-cant-act-as-techlearn) | TC-BLK-09, TC-PLT-02, TC-PLT-03, TC-PLT-04 | J-4 | TC-PLT-04 |
| [PLT-3](cases/platform.md#plt-3-accessibility) | TC-PLT-05, TC-PLT-06, TC-PLT-07, TC-PLT-08 | J-1 | TC-PLT-05, TC-PLT-06, TC-PLT-08 |
| [PLT-4](cases/platform.md#plt-4-our-own-server) | TC-PLT-09, TC-PLT-10 | J-1 | TC-PLT-09 |
| PLT-5 | Written when it is built | — | — |
| PLT-6 | Written when it is built | — | — |
| PLT-7 | Written when it is built | — | — |

## 7. Manual cases

These need a person every time. Each release runs those in the areas it touched; the release that ends a roadmap phase, and any major release, runs all of them (section 5.2).

| Case | Proves | Why it is manual |
|---|---|---|
| [TC-READ-13](cases/reading.md#tc-read-13-reading-on-a-real-phone) Reading on a real phone | READ-5, TRD CMP-1, CMP-2 | A real phone's touch, zoom, rotation and inline video |
| [TC-READ-15](cases/reading.md#tc-read-15-a-shared-link-shows-a-title-summary-and-image) A shared link shows a title, summary and image | READ-6, TRD PERF-2 | Needs a chat app's link preview and the public site |
| [TC-BLD-18](cases/builder.md#tc-bld-18-recovery-is-per-browser) Recovery is per browser | BLD-7 | Two real browsers or devices |
| [TC-MED-06](cases/media.md#tc-med-06-videos-play-in-every-supported-browser) Videos play in every supported browser | MED-2, TRD CMP-1 | Video playback in each browser family and on phones |
| [TC-NTF-12](cases/notifications.md#tc-ntf-12-e-mails-reach-a-real-inbox) E-mails reach a real inbox | NTF-7 | Real inboxes and spam filters |
| [TC-PLT-06](cases/platform.md#tc-plt-06-everything-can-be-done-with-the-keyboard) Everything can be done with the keyboard | PLT-3, TRD CMP-3 | Judging focus order and visibility by hand |
| [TC-PLT-07](cases/platform.md#tc-plt-07-a-screen-reader-can-read-a-tutorial-and-take-a-quiz) A screen reader can read a tutorial and take a quiz | PLT-3, TRD CMP-3 | A screen reader's output |
| [TC-PLT-10](cases/platform.md#tc-plt-10-readers-data-stays-on-the-server) Readers' data stays on the server | PLT-4 | Reading the server's configuration |
| [TC-MED-08](cases/media.md#tc-med-08-embed-a-youtube-or-vimeo-video) Embed a YouTube or Vimeo video | MED-4 | Playback of the providers' players (the frame address is automated) |
| [TC-PLT-11](cases/platform.md#tc-plt-11-the-supported-browsers) The supported browsers | TRD CMP-1, CMP-2 | Each browser family before a phase-end or major release (the engines are automated) |

## 8. EngSpec acceptance criteria

The [EngSpec](../../TechLearn_EngSpec_v2_final.md) section 31 was the starting list. Each criterion is kept, changed by a later decision, or dropped.

| AC | Criterion (EngSpec) | Outcome | Cases or other check |
|---|---|---|---|
| AC-01 | Published tutorials render without login | Kept | TC-READ-01, TC-READ-02 |
| AC-02 | Anonymous progress in localStorage; survives navigation; cleared with the browser's data | Kept | TC-LRN-01 to TC-LRN-03 |
| AC-03 | Anonymous quiz submit shows "Log in to participate", not an error | Changed 2026-12-21: anyone can answer a quiz, and only a poll shows "Log in to participate" (PRD LRN-5) | TC-LRN-12, TC-LRN-13 |
| AC-04 | Signed-in progress persists and resumes from the last block | Kept | TC-LRN-04, TC-LRN-05 |
| AC-05 | The builder takes a lock; a second opener sees who holds it | Kept | TC-BLD-21 |
| AC-06 | The heartbeat extends the lock every 5 minutes | Kept | TC-BLD-22 |
| AC-07 | The lock is released after 30 minutes without a heartbeat | Changed: 10 minutes (PRD BLD-9) | TC-BLD-24 |
| AC-08 | Only admins force-release; the evicted editor is notified | Kept; the notification isn't built (NTF-5) | TC-ADM-12, TC-NTF-06, TC-ADM-05 |
| AC-09 | Page content is a JSON tree; no HTML stored | Changed: a JSON tree, validated on save; HTML appears only as an HTML embed's own content and runs only in its frame | Page-tree validation in API tests (Test Strategy section 5); TC-PLT-02, TC-BLK-10 |
| AC-10 | Global theme only; no per-block colour or font overrides | Changed: authors style blocks, with the theme as the default (PRD BLD-4) | TC-BLD-09, TC-BLD-10 |
| AC-11 | Full-text search across title, description, tags and all block text within 500 ms | Kept; block text is partial today (READ-4); speed is a load test (TRD PERF-5) | TC-READ-08, TC-READ-09 |
| AC-12 | MQTT blocks show the cached value at once, then updates within 2 s | Kept | TC-LIVE-07 |
| AC-13 | Internal Mosquitto and external-broker blocks both work | Changed: blocks read external brokers through mqtt-svc (PRD LIVE-1, LIVE-2) | TC-LIVE-01, TC-LIVE-05 |
| AC-14 | Internal Mosquitto bridges topics from external brokers | Dropped: mqtt-svc subscribes to each external broker itself (TAD) | None |
| AC-15 | De-duplication prevents double delivery from bridge and direct paths | Changed: one path remains; mqtt-svc's de-duplication is a unit test | mqtt-svc unit tests (Test Strategy section 5) |
| AC-16 | Video upload is transcoded in the background; the author is notified | Kept | TC-MED-03, TC-NTF-07 |
| AC-17 | A video over the admin-set limit is refused | Kept; the admin setting isn't applied today (MED-3) | TC-MED-05, TC-MED-07 |
| AC-18 | YouTube and Vimeo embed in a frame | Kept | TC-MED-08 |
| AC-19 | The workflow enforces author → editor → admin; no role skips a step | Changed: editors and admins push fixes to published tutorials live (PRD PUB-5) | TC-PUB-04 to TC-PUB-11, TC-PUB-14, TC-PUB-15 |
| AC-20 | Editors and admins edit any tutorial; authors only their own | Kept | TC-PUB-16, TC-PUB-17 |
| AC-21 | Restoring a version creates a new version without deleting history | Kept | TC-BLD-20 |
| AC-22 | Comparing versions lists blocks added, changed and removed | Kept | TC-BLD-19 |
| AC-23 | Workflow changes reach the people concerned over the WebSocket | Kept; not shown in the app today (FLOW-1) | TC-NTF-01 to TC-NTF-05, TC-NTF-10 |
| AC-24 | Simulation frames use `sandbox="allow-scripts"` | Changed: `allow-scripts allow-forms`, no referrer, `https` on another site only | TC-PLT-03 |
| AC-25 | HTML embeds use `sandbox="allow-scripts"` without `allow-same-origin` | Kept | TC-PLT-02 |
| AC-26 | `docker compose up` starts the five services, reachable on port 443 | Changed: nine services behind nginx and Kong; checked by the stack smoke test on every pull request | `scripts/ci/stack-smoke-test.sh` (Test Strategy section 3) |
| AC-27 | A systemd script installs the platform on bare-metal Ubuntu 22.04 | Dropped: TechLearn runs only in Docker Compose (Infrastructure Plan) | None |
| AC-28 | MQTT broker passwords are never returned by the API | Kept | TC-LIVE-03 |
| AC-29 | Every endpoint enforces roles; unauthorised requests get `403` | Kept, with `401` for requests without a valid session; checked route by route in API tests | Access tests (Test Strategy section 5); TC-PUB-04, TC-PUB-07, TC-PUB-09, TC-PUB-15, TC-ADM-05 |
| AC-30 | Readers' pages become one column below 768 px | Kept; the exact width follows Design Brief DES-11 | TC-READ-12 |

## 9. Expected to fail today

Grouped by the finding that explains each failure. Findings in other documents are linked; TPF findings are in section 10. A browser test of one of these cases carries out its steps up to the fault and says which finding it waits for (`test.fail` in `e2e/tests/`). When the fault is fixed that test fails, as a reminder to take the mark out and the case off this list.

| Finding | Where | Cases |
|---|---|---|
| TPF-2 | [This document](#10-findings) | TC-BLD-14 |
| TPF-5 | [This document](#10-findings) | TC-ADM-09 |
| TPF-6 | [This document](#10-findings) | TC-LRN-02 |
| TPF-7 | [This document](#10-findings) | TC-BLK-10 |
| TPF-8 | [This document](#10-findings) | TC-BLD-06 |
| TPF-12 | [This document](#10-findings) | TC-BLK-09 |
| TPF-14 | [This document](#10-findings) | TC-BLD-20 |
| TPF-18 | [This document](#10-findings) | TC-LIVE-05, TC-LIVE-06 |
| TPF-21 | [This document](#10-findings) | TC-MED-10 |
| TPF-25 | [This document](#10-findings) | TC-PLT-06 |
| FLOW-1 | [APD](../APD.md#9-findings) | TC-NTF-01, TC-NTF-02, TC-NTF-03, TC-NTF-04, TC-NTF-07, TC-NTF-08, TC-NTF-09 |
| FLOW-6 | [APD](../APD.md#9-findings) | TC-LIVE-05 |
| FLOW-7 | [APD](../APD.md#9-findings) | TC-NTF-05 |
| FLOW-9 | [APD](../APD.md#9-findings) | TC-BLD-15, TC-BLD-16 |
| FLOW-14 | [APD](../APD.md#9-findings) | TC-ACC-12 |
| FLOW-17 | [APD](../APD.md#9-findings) | TC-ACC-19 |
| FLOW-20 | [APD](../APD.md#9-findings) | TC-NTF-06, TC-ADM-12 |
| API-18 | [API spec](../api/README.md#12-findings) | TC-LIVE-04 |
| API-25 | [API spec](../api/README.md#12-findings) | TC-NTF-10 |
| DES-18 | [Design Brief](../DESIGN_BRIEF.md#12-findings) | TC-PLT-05 |
| ADM-6 partial | [PRD](../PRD.md#6-requirements) | TC-ADM-14 |
| BLD-11 partial | [PRD](../PRD.md#6-requirements) | TC-BLD-27 |
| MED-3 partial | [PRD](../PRD.md#6-requirements) | TC-MED-07 |
| READ-4 partial | [PRD](../PRD.md#6-requirements) | TC-READ-09 |
| READ-6 partial | [PRD](../PRD.md#6-requirements) | TC-READ-15 |

## 10. Findings

Found while writing the cases, against `main` at `c6ca915`. Severity as in the APD: **High** breaks a main journey or misleads people; **Medium** breaks a journey for some roles, or hides a failure; **Low** is confusing with a small effect. **Probable** means found by reading the code, not in a browser.

| ID | Severity | Status | Finding | Effect | Suggested fix |
|---|---|---|---|---|---|
| TPF-1 | Medium | Fixed on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60), 2026-12-18); closes when deployed | Nothing in the app calls `PUT /api/v1/tutorials/{id}`. A tutorial's title, description and track are set only when it is created on the Dashboard (`/builder/new` sets only title and description), and can't be changed afterwards. Difficulty, tags and the web address can't be set at all; the address is made from the title. The track is typed as free text ("Category") and isn't chosen from the tracks admins manage | PRD BLD-1 isn't met (PRD draft 5 marks it Partial). Tutorials made in the app have no difficulty or tags, so Learn's difficulty labels and search's filters miss them; a typo in a title stays in its address; Admin › Tracks and tutorials' tracks drift apart | A settings panel in the builder for title, address, track (from the tracks list), difficulty, tags and description, using the existing route. Decided 2026-12-18: authors change details only while the tutorial is a draft; after that only editors and admins do, live at once on a published tutorial (a review step stays P2-15). The address can change until the first publication |
| TPF-2 | Medium | Open (seen by TC-BLD-14, 2026-12-24) | The builder's Save never sends a version name (`saveManual()` is always called without one), and no screen can name or rename a version | PRD BLD-7's "save named versions" isn't possible. Under Data Schema D-1, unnamed versions that never went to review are pruned to the newest 50, so an author has no way to keep one | "Save as named version" with a name field, and rename in Versions |
| TPF-3 | Medium | Fixed in P2-16 | The poll block has no sign-in gate and stores nothing: anyone can vote, the vote exists only in the open page and is gone after a reload, the "results" show only the reader's own choice, and "Vote again" allows repeat votes | PRD LRN-5 fails for polls and LRN-6 fails; the PRD's LRN-6 note ("kept only in the reader's own browser") overstates what is kept | The decided `poll_votes` (Data Schema: the first vote is final), the same gate as quizzes, and the author's results setting (PRD LRN-6 decision) |
| TPF-4 | Medium | Fixed on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60), 2026-12-18); closes when deployed | The video block frames its external address exactly as entered, with no sandbox. Only the providers' embed addresses play (a `youtube.com/watch` or `youtu.be` address shows the provider's error), and any `https` page can be framed | Authors paste the address from the browser and get a broken video. An author can frame any site without the limits that HTML embeds and simulations have; the Security model's data-flow F12 doesn't list this frame | Accept watch, short and Vimeo page addresses and build the embed address; frame only `youtube-nocookie.com` and `player.vimeo.com`; give the frame a sandbox that video players allow |
| TPF-5 | Low | Open (probable) | The site name and description saved in Admin › Settings aren't read anywhere outside that page | PRD ADM-3 isn't met: changing them has no visible effect (PRD draft 5 marks it Partial) | Use them in the header, the footer, page titles and the home page's description, and in the server-built pages of TRD PERF-2 |
| TPF-6 | Medium | Open (found by TC-LRN-02, 2026-12-22) | Home offers "Continue where you left off" only to someone signed in, though a reader without an account has their place kept on the device | PRD LRN-1 is met on the tutorial's own page only. Most readers have no account, so most never see the offer | Read the place kept on the device when nobody is signed in |
| TPF-7 | Medium | Open (found by TC-BLK-10, 2026-12-22) | A page saved by an older version is upgraded when it opens in the builder (`utils/blockMigrations.ts`), but not when a reader opens it. Settings that were renamed since are ignored: the tabs of a page saved at 1.4, and a timeline's dates and texts of one saved at 1.6, are missing | A tutorial published before such a change loses part of its content for readers, until someone saves and publishes it again. The author sees it whole in the builder, so nobody notices | Upgrade the page on the reader's side too, or once for all stored pages. First check the 1.0 step: it gives images and videos names that the reader's blocks don't read |
| TPF-8 | Low | Open (found by TC-BLD-06, 2026-12-22) | The builder has no control for a block's width. The grid, the store and the reader's page support it, but no screen sets it, so every block is full width | PRD BLD-2's "resize" isn't possible | A width setting in the block's drawer |
| TPF-9 | Medium | Open (found while writing the browser tests, 2026-12-22) | `GET /api/v1/tutorials` returns at most 200 tutorials, the oldest first, and the Dashboard and Admin › Tutorials show no more | From the 201st tutorial on, new ones are missing from both lists | Newest first and in pages, as `/tutorials/published` does |
| TPF-10 | Low | Closed (contract 1.0.0) | Someone who signs up gets no welcome e-mail. Only an account that an admin makes with `POST /api/v1/users` sends one | NTF-7 isn't met for the usual way in | Taken out of NTF-7: the code e-mail is enough, and the e-mail went with `POST /api/v1/users` |
| TPF-11 | Low | Fixed (2026-12-22, P1-22) | The builder's preview showed hidden blocks; a first-time reader was told "Resuming at 5%"; an author's Dashboard was always empty; the builder's palette covered the top bar's title; five kinds of block showed changed settings only after a reload; "Add block" in tabs opened several menus; Safari kept the editing lock when the builder's tab was closed; a message shown while a page opened got lost on a slow connection; Kong kept a service's old address for ten minutes, so the API could answer 502 after a deploy | Found by the first run of the browser tests | — |
| TPF-12 | Medium | Open (found by TC-BLK-09, 2026-12-22) | The palette has no simulation blocks. The builder can show and change them, and readers get them, but no screen adds one | PRD BLK-1's simulations can't be used by an author | A Simulations group in the palette, and in the tabs' and accordion's choice of blocks |
| TPF-13 | Low | Open (found by a unit test, 2026-12-24) | `utils/blockMigrations.ts` upgrades only the page's own blocks. A block inside tabs or an accordion, which pages have since format 1.6, keeps its old settings | A timeline or button that an author put in a tab before format 1.8 loses its dates, texts or style, in the builder too | Upgrade `children` as well. `blockMigrations.spec.ts` has the test, marked `it.fails` |
| TPF-14 | Low | Open (found by TC-BLD-20, 2026-12-24) | Restoring a version closes the list of versions at once, and the message "Restored to v*n*" is inside that list | The author sees the page change but isn't told which version it now is, or that it was saved as a new one | Show the message outside the list |
| TPF-15 | Low | Fixed with the new Admin screens (2026-12-25); found by TC-MED-12, 2026-12-24 | In Admin › Asset library, a file's "Used in" links go to `/admin/tutorials/<id>`, a page that doesn't exist | An admin who wants to see where a file is used gets "page not found" | Link to `/builder/<id>`, or to the tutorial's page |
| TPF-16 | Medium | Fixed with the new look of the blocks (2026-12-25): the bar says "live", "connecting…" or "disconnected"; found by TC-LIVE-08, 2026-12-24 | When a live block loses its connection, only the colour of its dot changes. No words say that the values are old, on the screen or to a screen reader | A reader can take an old reading for the present one. Colour alone also breaks PRD PLT-3 | Say it: "Connection lost, showing the last value", with when that was |
| TPF-17 | High | Fixed on `main` ([PR #135](https://github.com/tajay59/techlearn/pull/135), 2026-12-25; found by TC-LRN-07); closes when deployed | My Learning is always empty. `pages/profile.vue` asks for `/progress/`, with a slash at the end, which the API answers with 404, and the page shows that as "No tutorials started yet". The list's shape has changed too: the records are under `data`, in pages. And each card asks for its tutorial by ID, which only its author, editors and admins may read, so a learner would see "Tutorial unavailable" | PRD LRN-3 isn't met: learners who have read for weeks are told they haven't started. The progress itself is kept, and each tutorial's page uses it | Read `/progress` with `allPages`, as `utils/seriesProgress.ts` does, let that answer carry each published tutorial's title and address, and say so when it can't be read |
| TPF-18 | Medium | Open (found by TC-LIVE-05, 2026-12-24) | In the builder's preview the live-data blocks show a dash, though their edit view promises "live data in preview" | An author can't see whether a topic is right until the tutorial is published, or in the preview of a saved version | Use the reader's blocks in the preview, as the preview of a version does |
| TPF-19 | Low | Open (found while writing TC-LIVE-03, 2026-12-24) | The form to edit an MQTT bridge doesn't load the user name, the QoS and the reconnect delay: it opens with an empty name, 1 and 3000. Saving any change writes that QoS and delay; an empty user name is ignored, so it can't be removed | An admin who corrects a bridge's name also changes how it connects | Fill the form from the bridge |
| TPF-20 | Low | Open (found by TC-MED-11, 2026-12-24) | A file's details in the asset library are read again after they open. A tag added before that answer comes disappears from the panel, though it is saved | On a slow connection an admin adds the tag twice | Drop the answer if something was changed meanwhile |
| TPF-21 | Low | Open (found by TC-MED-10, 2026-12-25) | A file that a reader downloads from a download block is saved as "true.pdf". `ViewerDownload.vue` writes `download="true"` when the block has no file name, which the builder never asks for, and `/media` sends no name | Whoever downloads three files has true.pdf, true (1).pdf and true (2).pdf | Leave the attribute empty and send the library's name for the file in `Content-Disposition`, or put that name in the attribute |
| TPF-22 | Medium | Open (found by TC-PLT-13, 2026-12-25) | While auth-svc is down, two groups see an empty page for about 12 seconds, also where nobody needs an account: whoever is signed in, and everyone whose browser has not been on the site before. The router waits for `auth.init()`, and so for the answer to `/auth/refresh`, before it shows anything. Someone signed in then looks signed out until a page is loaded with auth-svc back. Only a signed-out visitor who has been here before is spared | A newcomer or a learner takes the site for broken | Show public pages at once and renew the session beside them, or give up after two seconds |
| TPF-23 | Medium | Open (found by TC-PLT-13, 2026-12-25) | While redis-cache is down, every request takes about two seconds longer, because Kong looks for its counters there each time; a page with several requests after each other takes four seconds and more. `GET /settings/theme` answers 500, though the theme is in MongoDB, so pages opened meanwhile have the built-in look | Reading works, but slowly and in the wrong look | A shorter time limit for Redis in Kong, and settings-svc reading MongoDB when its cache doesn't answer |
| TPF-24 | Low | Open (seen by TC-MED-11, 2026-12-25) | In the asset library, and in the dialog that picks a file, the list shows whichever answer comes last (`composables/useAssets.ts`, `fetchPage`). A search typed before the first list has arrived can end with all files under the searched word | On a slow connection people pick from the wrong list, or think the search is broken | Drop an answer when a newer request has been sent |
| TPF-25 | Medium | Open (found while bringing the tests onto the new screens, 2026-12-25) | Three things need a mouse: moving a block in the builder (`pages/builder/[[tutorialId]].vue`), reading what a pin of an image hotspot says (`ViewerImageHotspot.vue`) and sorting a table (`ViewerTable.vue`) | People who use a keyboard can't do them (PRD PLT-3) | Design Brief section 10: move up and move down beside dragging; pins and column headings as buttons |

## 11. Follow-ups for other documents

| Document | Change | Owner |
|---|---|---|
| [PRD](../PRD.md) | Statuses that the cases show are too high: BLD-1 (TPF-1), BLD-7 (TPF-2), ADM-3 (TPF-5) and PUB-7 (DATA-11) to Partial; NTF-1, 2, 3 and 6 to Partial until the bell ships (FLOW-1); ACC-6 (FLOW-17) and SHOP-4 (API-1) as their findings say. Notes: LRN-5 and LRN-6 (TPF-3), MED-4 (TPF-4). PLT-2's note describes an older build: both frames are now sandboxed without `allow-same-origin` and authors can't change it (TC-PLT-02, TC-PLT-03) | Done in PRD draft 5, 2026-12-17, by the TAD session |
| [Test Strategy](../TEST_STRATEGY.md) | Section 6: add MED-3 to J-11 and ADM-6 to J-15; the PLT-2 frame checks to J-4 and the PLT-4 network check to J-1; READ-6's page titles to J-1. Section 7.2: the seed additions of section 4.3. Section 7.2: the five banner slides the server requires, instead of one. Section 9.4: the manual pass is recorded in the release issue (section 5.3). Section 6's text: test titles start with the case ID | Done in the same change |
| Roadmap | P1-22 includes the release-test issue template and case IDs in test titles. Fixes for TPF-1, TPF-2 and TPF-5 to be placed at the next monthly review; TPF-3 belongs with P2-16 (poll votes stored); TPF-4 joined P1-5 on 2026-12-17 (Security TH-61) | Done in the same change; placement at the review |
| [App Flow Document](../APD.md) | Section 5.4 and 6.13: no screen edits a tutorial's details (TPF-1) or names a version (TPF-2). Section 5.3: polls (TPF-3). Section 5.9: Settings' site name has no effect (TPF-5) | Open: at the APD's next update |
| Security and Threat Model | Add the video block's frame to data-flow F12 and the frame threats (TPF-4) | Done 2026-12-17: F12 and TH-61 |
| [Data Schema](../DATA_SCHEMA.md) | D-1 relies on version names that the app can't set today (TPF-2) | Open: at the Data Schema's next update |
| [Contribution Guide](../CONTRIBUTING.md) | Section 9: a change to behaviour a case describes updates that case | Done in the same change |

## 12. Defaults chosen while writing

| ID | Default |
|---|---|
| TPD-1 | Case IDs are `TC-<area>-<nn>`, numbered in file order, never reused |
| TPD-2 | One file per PRD section. Series (PRD 6.5) gets `cases/series.md` when it is built |
| TPD-3 | *Today* is a prediction from the code and the APD at `c6ca915`, not a run result; it changes when a fix or a regression is confirmed |
| TPD-4 | Until the bell ships, notification cases are checked through the API as the recipient and recorded as "pass (API only)", still linked to FLOW-1 |
| TPD-5 | An expected result describes the requirement as the PRD states it. Where a decision not yet built will change it, the case says "Changes with" and names the decision |
| TPD-6 | Each release runs the cases in section 5.2; the full manual set only on the release that ends a roadmap phase and on any major release, to keep an ordinary deploy near the Test Strategy's 30 minutes. *Changed 2026-12-17 by the product owner:* it said "tagged releases", which were then planned once per phase; since [changelog](../../CHANGELOG.md) CL-2 every deploy is tagged |
| TPD-7 | **Replaced by the product owner's decision of 2026-12-18:** Test Strategy TD-5 stands as written. An open S1 or S2 bug stops a deploy whether or not the release introduced it. A bug whose fix is in the release stops counting once the fix is merged and re-tested on the release's images; it is marked Fixed only after the deploy |
| TPD-8 | Manual phone checks alternate an iPhone with Safari and an Android phone with Chrome from release to release; a phase-end or major release uses both |
| TPD-9 | Results are kept only in the release issue. The case files keep the steps, the expected result and the *Today* prediction |
| TPD-10 | Expected results quote the app's own words, as found in the code at `c6ca915`; a change of wording updates the case |

## 13. Coverage of the index's requirements

| The index asks for | Where |
|---|---|
| The tests to run for each release (the plan) | Section 5: when, what to run, the issue template |
| Step-by-step cases, each with its expected result | Section 4 and the files in [`cases/`](cases/) |
| Test cases referencing PRD IDs | Every case's *Proves* line; section 6 maps each requirement to its cases |
| EngSpec section 31 as the starting list | Section 8 |
| Results and defects raised | Sections 5.4 and 5.5: in the release issue, with bugs as GitHub issues |
