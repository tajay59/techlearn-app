# TechLearn: Requirements Traceability Matrix

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-17. Records the product owner's decisions of 2026-12-17 (section 2) and the defaults chosen while writing (section 11). No questions remain open |
| **Describes** | PRD draft 5 and TRD draft 3, as built on `main` at `c6ca915`; the cases of the [test plan](testing/README.md); the roadmap of 2026-12-17 |
| **Generated parts** | The Priority, PRD, TRD, Cases and Verified columns and sections 1, 7 and 8 come from `scripts/docs/rtm.py` (section 4). Everything else is written by hand |
| **Related** | [PRD](PRD.md) · [TRD](TRD.md) · TAD · [Test plan and cases](testing/README.md) · [Test Strategy](TEST_STRATEGY.md) · Roadmap · [Contribution Guide](CONTRIBUTING.md) |

This is #16 in the documentation index. Every requirement in the PRD and the TRD has one row here. A row shows where the requirement is designed and built, and which roadmap item changes it. It also lists the test cases that prove it and what those cases show today. The PRD and TRD say what must be true. The test plan says how to check it. This document joins them, so a requirement with no design, no code, no work item or no test stands out.

## Contents

1. [Summary](#1-summary)
2. [Decisions of 2026-12-17](#2-decisions-of-2026-12-17)
3. [Reading the matrix](#3-reading-the-matrix)
4. [Keeping it true](#4-keeping-it-true)
5. [PRD requirements](#5-prd-requirements)
6. [TRD requirements](#6-trd-requirements)
7. [Statuses the cases contradict](#7-statuses-the-cases-contradict)
8. [Not done, with no roadmap item](#8-not-done-with-no-roadmap-item)
9. [Findings](#9-findings)
10. [Follow-ups for other documents](#10-follow-ups-for-other-documents)
11. [Defaults chosen while writing](#11-defaults-chosen-while-writing)
12. [Coverage of the index's requirements](#12-coverage-of-the-indexs-requirements)

---

## 1. Summary

Generated from the PRD, the TRD, the case files and the automated tests:

<!-- rtm:summary -->
| | PRD | TRD | All |
|---|---|---|---|
| Requirements | 99 | 52 | 151 |
| Verified | 27 | 5 | 32 |
| Partly automated | 17 | 1 | 18 |
| Not yet verified | 14 | 1 | 15 |
| By hand | 0 | 0 | 0 |
| Failing | 24 | 2 | 26 |
| No case | 17 | 43 | 60 |
| Status in the PRD or TRD contradicted by a case | 8 | 0 | 8 |
| Not done, with no roadmap item | 3 | 3 | 6 |

227 test cases; 166 of them have an automated test.
<!-- /rtm:summary -->

- **Most journeys are verified by tests.** Since 2026-12-22 the browser tests cover J-1 to J-7 (P1-22), and since 2026-12-24 J-8 to J-14 (P2-21), besides the API tests of the critical modules (P1-20, P1-21). A case of a later journey is still a prediction made by reading the code (test plan section 4.2). Rows move to Verified as the tests of wave 3 (P3-7) carry the case IDs.
- **Every live or partial PRD requirement has cases.** The PRD requirements with no case are all planned. Most TRD requirements have none, because load tests, drills, reports and the infrastructure prove them instead; the Evidence column says how each will be shown.
- **Section 7 lists requirements the PRD or TRD calls Live or Met although a case is expected to fail.** The PRD's owner decides, row by row, whether the status or the case is wrong.
- **Section 8 lists requirements that aren't done and that no roadmap item changes.** Section 9 adds known work with no roadmap item where the row also has other work.

## 2. Decisions of 2026-12-17

| ID | Question | Decision |
|---|---|---|
| RT-1 | Which requirements does the matrix cover? | **Every PRD and TRD requirement.** TRD rows trace to the TAD, the Infrastructure Plan, the Test Strategy and the future test reports (index #19). The Security model's controls stay traced in SECURITY.md |
| RT-2 | How is it kept true? | **Links by hand, test columns generated.** People write each row's design, code and work links. `scripts/docs/rtm.py` (Python, standard library only) fills in the cases and the verification status from `docs/testing/cases/`, and fails when a requirement has no row or a case names an unknown ID |
| RT-3 | What does the status column mean? | **Test evidence, beside the PRD's or TRD's status.** The requirement's own status is copied; a second column says what the cases show. Where the PRD or TRD says done but a case fails, section 7 lists it for the document's owner |
| RT-4 | What does the "issue or PR" column link to? | **Roadmap items now, issues later.** A requirement that isn't done names its roadmap item. When the issues are created (roadmap RD-4), their numbers are added, then the PR that closes each one. Live requirements built before pull requests existed say "Initial build" |

## 3. Reading the matrix

### 3.1 Columns

| Column | Says | Written by |
|---|---|---|
| ID | The requirement's ID in the PRD (section 6) or the TRD (sections 3 to 12) | Hand |
| Requirement | A short name; the PRD or TRD has the full text | Hand |
| Priority | Must, Should or Could, from the PRD. TRD requirements have no priority | Script |
| PRD / TRD | The status in that document: Live, Partial or Planned in the PRD; Met, Partial, Not met, Not measured or Planned in the TRD | Script |
| Design | Where it is designed: TAD sections and ADRs, and sections of the other design documents (section 3.3) | Hand |
| Built in | Where it is built today (section 3.4); "—" when nothing is built | Hand |
| Work | What changes it next (section 3.5) | Hand |
| Evidence | TRD rows only: how the requirement is measured or shown, besides the cases | Hand |
| Cases | The test cases whose *Proves* line names the requirement, linked | Script |
| Verified | What those cases show (section 3.2) | Script |

### 3.2 Verified

| Value | Meaning |
|---|---|
| Verified | Every case that can be automated has a test on `main`, and no case is expected to fail. CI keeps `main` green, so a test there is taken to pass |
| Partly automated (n of m) | n of the m automatable cases have a test; none is expected to fail |
| Not yet verified | The cases exist, none has a test yet, and none is expected to fail |
| By hand | Every case is manual. Results are recorded in the release-test issues (test plan TP-2), not here |
| Failing: case (why) | At least one case is expected to fail today, or describes something not built. "Why" is the finding the case names |
| No case | No case proves the requirement. Planned requirements get cases when they are built; most TRD requirements are shown by their Evidence instead |

A case is expected to fail when its *Today* line says "fail" or "not built". When the behaviour is fixed, the case's *Today* changes to "pass" in the same pull request (Contribution Guide section 9), and the row changes when the script runs.

### 3.3 References in the Design column

| Reference | Document |
|---|---|
| TAD 10.6, TAD RISK-6, TQ-2 | Technical Architecture Document: a section, a risk, a question |
| ADR-0009 | [Architecture decision records](adr/README.md) |
| Data Schema 5.7, D-3 | [Data Schema](DATA_SCHEMA.md): a section, a decision |
| APD 5.4, F-1 | [App Flow Document](APD.md): a section, a decision |
| Design Brief 8, DD-3 | [Design Brief](DESIGN_BRIEF.md) |
| Security 7.3, SD-2 | Security and Threat Model |
| Infrastructure 11 | Infrastructure Plan |
| Test Strategy 4.6 | [Test Strategy](TEST_STRATEGY.md) |
| API 4.5 | [API specification](api/README.md) |

### 3.4 Notation in the Built in column

| Written as | Is |
|---|---|
| `/learn`, `/tutorial/[slug]` | A page of the SPA, in `frontend/src/pages/` |
| `GET /tutorials/published` | An API operation, under `/api/v1` ([ENDPOINTS.md](api/ENDPOINTS.md)) |
| `/media/{asset_id}`, `/ws/mqtt` | A path outside `/api/v1`: files and WebSockets |
| `tutorial.published` | A Kafka topic ([events.asyncapi.yaml](api/events.asyncapi.yaml)) |
| `quiz`, `mqtt_chart` | A block type in the page tree (Data Schema 6.3) |
| `stores/builder.ts` | A file in `frontend/src/`, named only where no page or operation says it better |

### 3.5 Notation in the Work column

| Written as | Means |
|---|---|
| P1-6 | A roadmap deliverable. Its GitHub issue will be titled with the same ID (roadmap RD-4) |
| P1-6 (#40), P1-6 (#40, PR #52) | The same, once its issue exists, and once a pull request closes it |
| Roadmap 5 | The small items before Q1 (roadmap section 5) |
| Roadmap 10 | Later: year two and beyond (roadmap section 10), not scheduled |
| PR #16 | Built by that pull request |
| Initial build | Built in the first commit, before pull requests were used |
| (FLOW-16), (TPF-1) | The finding that the work fixes |
| not yet placed | A known finding that no roadmap item covers yet; placed at the next monthly review |

## 4. Keeping it true

- **Run the script** after changing the PRD's or TRD's requirements, a test case, or a test that carries a case ID:

  ```sh
  python scripts/docs/rtm.py          # rewrite docs/RTM.md
  python scripts/docs/rtm.py --check  # write nothing; fail if RTM.md is out of date
  ```

  It needs Python 3 and nothing else, and runs from the repository root in under a second.
- **The script fails**, and writes nothing, when a PRD or TRD requirement has no row here, a row names no requirement, a row appears twice, a row has the wrong number of cells, or a case proves an ID that is neither a requirement nor a PRD metric (`M-1` to `M-10`).
- **It never changes** the Requirement, Design, Built in, Work or Evidence cells, or any text outside its markers. Keep each table row on one line, and don't put `|` inside a cell.
- **In CI:** `--check` is to run with the other documentation checks (roadmap P1-24). Until then, a pull request that changes a requirement, a case or a test runs the script itself.
- **Hand-written cells change in the pull request that changes what they describe** (Contribution Guide section 9): a new endpoint or page in Built in; a roadmap item, issue or PR in Work.
- **At each monthly review** (roadmap section 3.4), sections 7 and 8 are read. Each row there gets a roadmap item, a status change in the PRD or TRD, or a corrected case.

---

## 5. PRD requirements

### 5.1 Reading and discovery

PRD [section 6.1](PRD.md#61-reading-and-discovery).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| READ-1 | Read any published tutorial without an account | Must | Live | TAD 10.6; ADR-0006, ADR-0009; APD 5.3 | `/tutorial/[slug]`; `GET /tutorials/by-slug/{slug}`, `GET /tutorials/by-slug/{slug}/page-tree` | Initial build | [TC-PLT-01](testing/cases/platform.md#tc-plt-01-nothing-a-reader-needs-is-behind-an-account), [TC-READ-01](testing/cases/reading.md#tc-read-01-read-a-published-tutorial-without-an-account), [TC-READ-02](testing/cases/reading.md#tc-read-02-every-block-type-renders-for-a-reader), [TC-READ-03](testing/cases/reading.md#tc-read-03-an-unpublished-tutorial-is-never-shown) | Verified |
| READ-2 | Home page: featured tutorials, banners, tracks | Must | Live | TAD 6.2; APD 3 | `/`; `GET /tutorials/published`, `GET /tutorials/public/stats`, `GET /settings/banners`, `GET /tracks` | Initial build; P2-8 (FLOW-16) | [TC-ADM-10](testing/cases/admin.md#tc-adm-10-change-the-home-page-banners), [TC-ADM-11](testing/cases/admin.md#tc-adm-11-create-edit-order-and-delete-tracks), [TC-READ-04](testing/cases/reading.md#tc-read-04-the-home-page-shows-banners-featured-tutorials-and-tracks), [TC-READ-05](testing/cases/reading.md#tc-read-05-home-links-lead-where-they-say) | Partly automated (2 of 4) |
| READ-3 | Browse by track, with difficulty and tags | Must | Live | TAD 6.2; Data Schema 5.4, 5.6; APD 5.3 | `/learn`, `/search`; `GET /tutorials/published`, `GET /tracks` | Initial build; P2-8 (FLOW-16); P2-13 (tracks by ID) | [TC-READ-05](testing/cases/reading.md#tc-read-05-home-links-lead-where-they-say), [TC-READ-06](testing/cases/reading.md#tc-read-06-learn-filters-by-track-and-shows-difficulty), [TC-READ-07](testing/cases/reading.md#tc-read-07-learn-pages-through-long-lists) | Verified |
| READ-4 | Search the text inside tutorials, and filter | Must | Partial | TAD 6.1 (search-svc), 7.2; ADR-0016 | `/search`; `GET /search`; `tutorial.saved`, `tutorial.published` | P2-17 | [TC-READ-08](testing/cases/reading.md#tc-read-08-search-by-words-in-the-title-description-and-tags), [TC-READ-09](testing/cases/reading.md#tc-read-09-search-finds-text-inside-the-tutorial), [TC-READ-10](testing/cases/reading.md#tc-read-10-filter-by-category-difficulty-and-tags-and-share-the-search), [TC-READ-11](testing/cases/reading.md#tc-read-11-search-with-nothing-to-match) | Failing: TC-READ-09 (READ-4 partial) |
| READ-5 | One column on a phone | Must | Live | Design Brief 9 | `/tutorial/[slug]` (12-column grid, one column below `md`) | Initial build | [TC-READ-12](testing/cases/reading.md#tc-read-12-a-tutorial-becomes-one-column-on-a-phone), [TC-READ-13](testing/cases/reading.md#tc-read-13-reading-on-a-real-phone) | Verified |
| READ-6 | Found by search engines; previews of shared links | Must | Partial | TAD 15; ADR-0021; TRD PERF-2 | Page titles set in the browser; no server-rendered HTML | P3-6 | [TC-READ-14](testing/cases/reading.md#tc-read-14-each-page-has-its-own-title), [TC-READ-15](testing/cases/reading.md#tc-read-15-a-shared-link-shows-a-title-summary-and-image) | Failing: TC-READ-15 (not built) |

### 5.2 Learning and progress

PRD [section 6.2](PRD.md#62-learning-and-progress).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| LRN-1 | Place remembered on this device | Must | Live | Data Schema 9, D-12; APD 5.3 | `/tutorial/[slug]` (browser storage) | Initial build; Data Schema D-12 not yet placed | [TC-LRN-01](testing/cases/learning.md#tc-lrn-01-an-anonymous-reader-resumes-where-they-stopped), [TC-LRN-02](testing/cases/learning.md#tc-lrn-02-home-offers-to-resume-the-last-tutorial), [TC-LRN-03](testing/cases/learning.md#tc-lrn-03-clearing-the-browsers-data-forgets-the-place), [TC-LRN-05](testing/cases/learning.md#tc-lrn-05-reading-done-before-signing-in) | Failing: TC-LRN-02 (TPF-6) |
| LRN-2 | Progress saved to the account, on any device | Must | Live | TAD 8.1; Data Schema 5.7 | `GET /progress/resume`, `GET /progress/{tutorial_id}`, `PUT /progress/{tutorial_id}` | Initial build | [TC-LRN-04](testing/cases/learning.md#tc-lrn-04-progress-follows-a-learner-to-another-device), [TC-LRN-05](testing/cases/learning.md#tc-lrn-05-reading-done-before-signing-in), [TC-LRN-06](testing/cases/learning.md#tc-lrn-06-finishing-a-tutorial-marks-it-complete) | Verified |
| LRN-3 | My started and finished tutorials | Should | Live | Data Schema 5.7; APD F-2 | `/profile`; `GET /progress` | Initial build; P2-8 (FLOW-4: a link to the profile) | [TC-LRN-06](testing/cases/learning.md#tc-lrn-06-finishing-a-tutorial-marks-it-complete), [TC-LRN-07](testing/cases/learning.md#tc-lrn-07-profile-lists-started-and-finished-tutorials), [TC-LRN-08](testing/cases/learning.md#tc-lrn-08-a-learner-who-hasnt-started-anything), [TC-LRN-09](testing/cases/learning.md#tc-lrn-09-a-started-tutorial-that-is-no-longer-published) | Verified |
| LRN-4 | Quizzes and their results | Must | Live | Data Schema 5.7 | `quiz`; `POST /progress/{tutorial_id}/quiz` | Initial build | [TC-LRN-10](testing/cases/learning.md#tc-lrn-10-answer-a-quiz-and-see-the-result), [TC-LRN-11](testing/cases/learning.md#tc-lrn-11-try-a-quiz-again), [TC-LRN-12](testing/cases/learning.md#tc-lrn-12-a-signed-out-reader-answers-a-quiz) | Verified |
| LRN-5 | Signed-out readers on quizzes and polls | Must | Partial | APD 5.3 | `quiz` (open; score saved when signed in), `poll` (voting when signed in) | P2-16 (TPF-3) | [TC-LRN-12](testing/cases/learning.md#tc-lrn-12-a-signed-out-reader-answers-a-quiz), [TC-LRN-13](testing/cases/learning.md#tc-lrn-13-a-signed-out-reader-sees-log-in-to-participate-on-a-poll) | Verified |
| LRN-6 | Vote in polls and see the results | Should | Planned | Data Schema 5.19, D-7 | `poll`; `GET /tutorials/{tutorial_id}/polls/{block_id}`, `POST …/votes` | P2-16 | [TC-LRN-14](testing/cases/learning.md#tc-lrn-14-vote-in-a-poll-and-see-how-everyone-voted) | Verified |
| LRN-7 | Flashcard and procedure progress saved | Should | Partial | Data Schema 5.7 | `procedure`, `flashcard_deck`; `GET`/`POST`/`PUT /progress/{tutorial_id}/flashcards/{block_id}/progress`, `…/procedure/{block_id}/progress` | Deploy PR #60 (P1-1); P2-16 | [TC-LRN-15](testing/cases/learning.md#tc-lrn-15-procedure-steps-stay-ticked), [TC-LRN-16](testing/cases/learning.md#tc-lrn-16-flashcard-progress-is-kept) | Verified |

### 5.3 Accounts and access

PRD [section 6.3](PRD.md#63-accounts-and-access).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| ACC-1 | Sign up with an e-mailed code | Must | Live | TAD 9.2, 10.7; ADR-0017; APD 5.1; Security SD-11, SD-12 | `/register`; `POST /auth/register/pre`, `POST /auth/register/verify`; `email.otp`, `email.account_notice` | Initial build; P1-10 (built in #54, not merged) | [TC-ACC-01](testing/cases/accounts.md#tc-acc-01-sign-up-with-an-e-mail-code-and-become-a-learner), [TC-ACC-02](testing/cases/accounts.md#tc-acc-02-a-wrong-code-is-refused-and-repeated-wrong-codes-stop), [TC-ACC-03](testing/cases/accounts.md#tc-acc-03-a-code-expires-after-5-minutes), [TC-ACC-04](testing/cases/accounts.md#tc-acc-04-resend-a-code), [TC-ACC-05](testing/cases/accounts.md#tc-acc-05-an-address-or-username-already-in-use), [TC-ACC-06](testing/cases/accounts.md#tc-acc-06-password-and-username-rules), [TC-NTF-11](testing/cases/notifications.md#tc-ntf-11-each-account-e-mail-arrives-with-what-it-needs) | Partly automated (5 of 7) |
| ACC-2 | Turn self sign-up off and on | Should | Live | Data Schema 5.12 | `/admin/settings`; `PUT /settings` (`open_registration`) | Initial build | [TC-ACC-07](testing/cases/accounts.md#tc-acc-07-an-admin-closes-and-reopens-sign-up) | Not yet verified |
| ACC-3 | Log in, stay logged in, log out | Must | Live | TAD 9.2, 10.1; ADR-0005; Security SD-1 | `/login`; `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout` | Initial build; P1-6; P2-8 (FLOW-14) | [TC-ACC-08](testing/cases/accounts.md#tc-acc-08-log-in-and-return-to-the-page-asked-for), [TC-ACC-09](testing/cases/accounts.md#tc-acc-09-stay-signed-in-across-visits), [TC-ACC-10](testing/cases/accounts.md#tc-acc-10-sign-out), [TC-ACC-11](testing/cases/accounts.md#tc-acc-11-wrong-password), [TC-ACC-12](testing/cases/accounts.md#tc-acc-12-a-session-that-cant-be-renewed), [TC-ADM-03](testing/cases/admin.md#tc-adm-03-deactivate-someone) | Failing: TC-ACC-12 (FLOW-14) |
| ACC-4 | Reset a forgotten password | Must | Live | TAD 9.2; APD 5.2 | `/forgot-password`, `/reset-password`; `POST /auth/forgot-password`, `POST /auth/verify-otp`, `POST /auth/reset-password`; `email.otp` | Initial build | [TC-ACC-13](testing/cases/accounts.md#tc-acc-13-reset-a-password-with-an-e-mailed-code), [TC-ACC-14](testing/cases/accounts.md#tc-acc-14-reset-for-an-address-with-no-account), [TC-ACC-15](testing/cases/accounts.md#tc-acc-15-wrong-and-expired-reset-codes), [TC-ACC-16](testing/cases/accounts.md#tc-acc-16-the-reset-page-opened-directly), [TC-ACC-31](testing/cases/accounts.md#tc-acc-31-password-reset-doesnt-get-round-it), [TC-NTF-11](testing/cases/notifications.md#tc-ntf-11-each-account-e-mail-arrives-with-what-it-needs) | Partly automated (5 of 6) |
| ACC-5 | Protection from password guessing | Must | Live | TAD 9.2; Security 7.1; TRD SEC-3 | `POST /auth/login` (lockout); Kong's rate limits | Initial build; P1-10 (lockout per account and address) | [TC-ACC-02](testing/cases/accounts.md#tc-acc-02-a-wrong-code-is-refused-and-repeated-wrong-codes-stop), [TC-ACC-15](testing/cases/accounts.md#tc-acc-15-wrong-and-expired-reset-codes), [TC-ACC-17](testing/cases/accounts.md#tc-acc-17-repeated-failures-lock-the-account-for-15-minutes-from-that-address-only), [TC-ACC-23](testing/cases/accounts.md#tc-acc-23-many-failed-sign-ins-in-a-day-e-mail-the-owner), [TC-ACC-18](testing/cases/accounts.md#tc-acc-18-too-many-attempts-from-one-address), [TC-ACC-28](testing/cases/accounts.md#tc-acc-28-wrong-codes-are-limited) | Partly automated (4 of 6) |
| ACC-6 | Edit my profile | Should | Partial | APD 5.2 | `/profile` (read-only) | P2-8 (FLOW-17) | [TC-ACC-19](testing/cases/accounts.md#tc-acc-19-change-my-name-e-mail-address-and-password) | Failing: TC-ACC-19 (FLOW-17) |
| ACC-7 | Delete my own account and its data | Should | Planned | Data Schema 13.3, D-2; Security 10 | — | P4-2 | — | No case |
| ACC-8 | Invite people with a role | Must | Live | TAD 6.1 (user-svc); ADR-0017; APD 5.2 | `/admin/users`, `/accept-invite`; `POST /users/invite`, `POST /auth/invite/check`, `POST /auth/invite/accept`; `email.user_invited` | Initial build | [TC-ACC-20](testing/cases/accounts.md#tc-acc-20-invite-an-outside-instructor-as-an-author), [TC-ACC-21](testing/cases/accounts.md#tc-acc-21-invite-a-learner), [TC-ACC-22](testing/cases/accounts.md#tc-acc-22-a-used-expired-or-damaged-invitation-link), [TC-NTF-11](testing/cases/notifications.md#tc-ntf-11-each-account-e-mail-arrives-with-what-it-needs) | Not yet verified |
| ACC-9 | One reader role, `viewer` | Should | Planned | Data Schema 5.3 | `/register`, `/admin/users`; `scripts/migrations/0010-reader-role.py` | P2-16 | [TC-ACC-35](testing/cases/accounts.md#tc-acc-35-every-reader-is-a-viewer) | Not yet verified |
| ACC-10 | Authenticator-app codes for admins | Must | Live | TRD SEC-9; Security SD-10 | — | P1-8 | [TC-ACC-24](testing/cases/accounts.md#tc-acc-24-an-admin-or-editor-without-an-app-sets-it-up-at-sign-in), [TC-ACC-25](testing/cases/accounts.md#tc-acc-25-sign-in-with-a-code), [TC-ACC-29](testing/cases/accounts.md#tc-acc-29-recovery-codes), [TC-ACC-32](testing/cases/accounts.md#tc-acc-32-turning-it-on-changing-the-app-turning-it-off), [TC-ACC-33](testing/cases/accounts.md#tc-acc-33-lost-phone-reset-by-an-admin-or-on-the-server) | Verified |

### 5.4 Authoring

PRD [section 6.4](PRD.md#64-authoring).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| BLD-1 | Create a tutorial with its details | Must | Partial | TAD 10.2; APD 5.4 | `/dashboard`, `/builder/[[tutorialId]]`; `POST /tutorials`, `PUT /tutorials/{tutorial_id}` | Deploy PR #60 (P1-2, TPF-1) | [TC-BLD-01](testing/cases/builder.md#tc-bld-01-create-a-tutorial-from-the-dashboard), [TC-BLD-02](testing/cases/builder.md#tc-bld-02-create-a-tutorial-from-the-other-new-tutorial-links), [TC-BLD-03](testing/cases/builder.md#tc-bld-03-set-difficulty-tags-and-the-web-address), [TC-BLD-04](testing/cases/builder.md#tc-bld-04-two-tutorials-with-the-same-title) | Partly automated (3 of 4) |
| BLD-2 | Drag, resize and reorder blocks on a grid | Must | Live | TAD 8.4; ADR-0006; Data Schema 6 | `/builder/[[tutorialId]]`; `PUT /tutorials/{tutorial_id}/page-tree` | Initial build | [TC-BLD-05](testing/cases/builder.md#tc-bld-05-add-blocks-to-the-page), [TC-BLD-06](testing/cases/builder.md#tc-bld-06-resize-and-move-blocks), [TC-BLD-07](testing/cases/builder.md#tc-bld-07-remove-and-hide-blocks), [TC-BLD-29](testing/cases/builder.md#tc-bld-29-duplicate-a-block) | Failing: TC-BLD-06 (TPF-8) |
| BLD-3 | Set up every block without code | Must | Live | Data Schema 6.3; Design Brief 7 | The settings panel of each block type in the builder | Initial build | [TC-BLD-08](testing/cases/builder.md#tc-bld-08-every-block-is-set-up-through-its-settings-panel) | Not yet verified |
| BLD-4 | Style a block, with the theme as default | Should | Live | Design Brief 7.1, DD-6 | Each block's `style` in the page tree | Initial build; P2-5 | [TC-BLD-09](testing/cases/builder.md#tc-bld-09-style-a-block), [TC-BLD-10](testing/cases/builder.md#tc-bld-10-the-site-theme-is-the-default), [TC-BLD-30](testing/cases/builder.md#tc-bld-30-take-a-look-to-other-blocks) | Partly automated (2 of 3) |
| BLD-5 | A tutorial's own theme | Could | Live | Design Brief 3.5 | `PATCH /tutorials/{tutorial_id}/theme`; `GET /font-pairings` | Initial build | [TC-ADM-08](testing/cases/admin.md#tc-adm-08-manage-font-pairings), [TC-BLD-11](testing/cases/builder.md#tc-bld-11-give-one-tutorial-its-own-fonts) | Partly automated (1 of 2) |
| BLD-6 | Undo and redo | Must | Live | TAD 6.2 | `stores/builder.ts` | Initial build | [TC-BLD-12](testing/cases/builder.md#tc-bld-12-undo-and-redo-with-buttons-and-keys) | Verified |
| BLD-7 | Autosave, named versions, recovery after a crash | Must | Partial | TAD 10.2; ADR-0008; Data Schema 5.5, 13.2; APD 5.7 | `stores/builder.ts`, `useBuilderIDB.ts` (browser); `PUT /tutorials/{tutorial_id}/page-tree` | P2-8 (FLOW-9); P2-12 (D-1); TPF-2 not yet placed | [TC-BLD-13](testing/cases/builder.md#tc-bld-13-save-makes-a-new-version), [TC-BLD-14](testing/cases/builder.md#tc-bld-14-name-a-version-when-saving), [TC-BLD-15](testing/cases/builder.md#tc-bld-15-unsaved-changes-are-visible), [TC-BLD-16](testing/cases/builder.md#tc-bld-16-a-failed-save-is-reported), [TC-BLD-17](testing/cases/builder.md#tc-bld-17-get-unsaved-work-back-after-a-crash), [TC-BLD-18](testing/cases/builder.md#tc-bld-18-recovery-is-per-browser-and-person), [TC-BLD-28](testing/cases/builder.md#tc-bld-28-a-newer-version-isnt-replaced-without-asking) | Failing: TC-BLD-14 (TPF-2); TC-BLD-15 (FLOW-9); TC-BLD-16 (FLOW-9) |
| BLD-8 | Version history, compare, restore | Must | Live | TAD 10.2; ADR-0008; Data Schema 5.5 | `GET /tutorials/{tutorial_id}/versions`, `…/versions/compare`, `…/versions/{version_id}`, `POST …/versions/{version_id}/restore` | Initial build | [TC-BLD-13](testing/cases/builder.md#tc-bld-13-save-makes-a-new-version), [TC-BLD-19](testing/cases/builder.md#tc-bld-19-compare-two-versions), [TC-BLD-20](testing/cases/builder.md#tc-bld-20-restore-an-earlier-version) | Verified |
| BLD-9 | One editor at a time, and who holds the lock | Must | Live | TAD 10.2; ADR-0007 | `GET …/lock`, `POST …/lock/acquire`, `PUT …/lock/heartbeat`, `DELETE …/lock/release` | Initial build; P2-8 (FLOW-20) | [TC-ADM-12](testing/cases/admin.md#tc-adm-12-see-and-force-release-editing-locks), [TC-BLD-28](testing/cases/builder.md#tc-bld-28-a-newer-version-isnt-replaced-without-asking), [TC-BLD-21](testing/cases/builder.md#tc-bld-21-a-second-editor-sees-who-holds-the-lock), [TC-BLD-22](testing/cases/builder.md#tc-bld-22-the-lock-lasts-while-the-builder-is-open), [TC-BLD-23](testing/cases/builder.md#tc-bld-23-leaving-the-builder-releases-the-lock), [TC-BLD-24](testing/cases/builder.md#tc-bld-24-a-lock-left-behind-expires-after-10-minutes) | Failing: TC-ADM-12 (FLOW-20) |
| BLD-10 | Preview as a reader will see it | Should | Live | APD 5.4 | `/builder/[[tutorialId]]` (preview) | Initial build | [TC-BLD-25](testing/cases/builder.md#tc-bld-25-preview-on-a-computer-and-a-phone) | Verified |
| BLD-11 | Warnings about accessibility problems | Should | Partial | Design Brief 10, DD-6 | `utils/wcagContrast.ts`, `utils/accessibilityChecks.ts` (title panel only) | P2-5 | [TC-BLD-26](testing/cases/builder.md#tc-bld-26-poor-text-contrast-is-flagged), [TC-BLD-27](testing/cases/builder.md#tc-bld-27-missing-alt-text-and-skipped-heading-levels-are-flagged) | Failing: TC-BLD-27 (not built) |
| BLD-12 | Blocks that react to readers, without code | Should | Planned | Data Schema 5.4 | — | P4-3 | — | No case |

### 5.5 Series

PRD [section 6.5](PRD.md#65-series). SER-1 to SER-10 are built in #83, not deployed yet; storage is Data Schema 5.20 (decision D-6). SER-11 to SER-16 aren't built; 5.21 designs their storage.

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| SER-1 | A series page | Must | Planned | Data Schema 5.20 | `GET /series/by-slug/{slug}`; `pages/series/[slug].vue`, `SeriesView.vue` | P3-2; #83 | [TC-SER-01](testing/cases/series.md#tc-ser-01-a-reader-opens-a-published-series-page) | Not yet verified |
| SER-2 | "Part 2 of 5" and previous and next links on each tutorial | Must | Planned | Data Schema 5.20 | `GET /series/for-tutorial/{tutorial_id}`; `SeriesBar.vue` | P3-2; #83 | [TC-SER-02](testing/cases/series.md#tc-ser-02-a-tutorial-in-a-series-shows-its-place-and-its-neighbours) | Not yet verified |
| SER-3 | Open any tutorial of a series directly, told what came before | Must | Planned | Data Schema 5.7, 5.20 | `SeriesBar.vue`, `utils/seriesProgress.ts` | P3-2; P3-3; #83 | [TC-SER-04](testing/cases/series.md#tc-ser-04-a-reader-arriving-at-a-later-part-is-told-what-came-before) | Not yet verified |
| SER-4 | Series in search, tracks and the home page | Must | Planned | Data Schema 5.20 | `GET /series/published`; search-svc `find_series`; `SeriesCard.vue`, `index.vue`, `search.vue` | P3-2; #83 | [TC-SER-13](testing/cases/series.md#tc-ser-13-search-lists-matching-series-above-the-tutorials), [TC-SER-14](testing/cases/series.md#tc-ser-14-the-home-page-shows-published-series) | Partly automated (1 of 2) |
| SER-5 | Unpublished parts shown as "coming soon" | Must | Planned | Data Schema 5.20 | `utils/series.py` `public_parts` | P3-2; #83 | [TC-SER-03](testing/cases/series.md#tc-ser-03-unpublished-parts-show-as-coming-soon-under-the-reviewed-title) | Verified |
| SER-6 | Create a series | Must | Planned | Data Schema 5.20 | `POST /series`, `PUT /series/{series_id}/content`; `pages/series/edit/[id].vue` | P3-1; #83 | [TC-SER-05](testing/cases/series.md#tc-ser-05-the-avr-basics-series-page-fits-the-fields), [TC-SER-06](testing/cases/series.md#tc-ser-06-an-author-adds-their-own-tutorials-drafts-included), [TC-SER-17](testing/cases/series.md#tc-ser-17-a-save-made-from-an-older-version-is-refused) | Partly automated (2 of 3) |
| SER-7 | Add, remove and reorder its tutorials | Must | Planned | Data Schema 5.20 | `routers/series.py` `_claim`, `_release_unlisted`; `SeriesPartsEditor.vue` | P3-1; #83 | [TC-SER-07](testing/cases/series.md#tc-ser-07-a-tutorial-is-in-one-series-at-most), [TC-SER-08](testing/cases/series.md#tc-ser-08-two-series-claiming-one-tutorial-at-once), [TC-SER-16](testing/cases/series.md#tc-ser-16-reorder-and-take-out-from-the-keyboard), [TC-SER-17](testing/cases/series.md#tc-ser-17-a-save-made-from-an-older-version-is-refused), [TC-SER-19](testing/cases/series.md#tc-ser-19-an-archived-series-comes-back) | Partly automated (3 of 5) |
| SER-8 | The series page reviewed before readers see it | Must | Planned | Data Schema 5.20; ADR-0009 | `POST /series/{series_id}/submit`, `…/approve`, `…/publish`, `…/push-live` | P3-1; #83 | [TC-SER-09](testing/cases/series.md#tc-ser-09-a-series-needs-a-title-a-summary-and-a-tutorial-before-review), [TC-SER-10](testing/cases/series.md#tc-ser-10-only-the-series-author-submits-it), [TC-SER-18](testing/cases/series.md#tc-ser-18-an-admin-submits-a-deleted-authors-series), [TC-SER-11](testing/cases/series.md#tc-ser-11-readers-see-a-series-only-once-approved-and-published), [TC-SER-19](testing/cases/series.md#tc-ser-19-an-archived-series-comes-back), [TC-SER-20](testing/cases/series.md#tc-ser-20-nobody-approves-their-own-series), [TC-SER-21](testing/cases/series.md#tc-ser-21-the-author-takes-back-a-series-page-they-submitted) | Verified |
| SER-9 | Each tutorial reviewed and published on its own | Must | Planned | ADR-0009 | `routers/series.py` (changes no tutorial's status) | P3-1; #83 | [TC-SER-15](testing/cases/series.md#tc-ser-15-approving-and-publishing-a-series-publishes-none-of-its-tutorials) | Not yet verified |
| SER-10 | Editors review series and add others' tutorials | Must | Planned | Data Schema 5.20 | `utils/series.py` `check_items`, `check_transition`; `GET /series/{series_id}/preview` | P3-1; #83 | [TC-SER-11](testing/cases/series.md#tc-ser-11-readers-see-a-series-only-once-approved-and-published), [TC-SER-12](testing/cases/series.md#tc-ser-12-editors-and-admins-add-another-authors-tutorial) | Verified |
| SER-11 | Progress through a series | Must | Planned | Data Schema 5.7 | — | P3-3 | — | No case |
| SER-12 | A badge for finishing a series | Should | Planned | Data Schema 5.21 | — | P3-5 | — | No case |
| SER-13 | Follow a series | Should | Planned | Data Schema 5.21 | — | P3-5 | — | No case |
| SER-14 | The hardware a whole series needs | Should | Planned | Data Schema 6.3 (`parts_list`) | — | P3-4 | — | No case |
| SER-15 | Buy a kit for a series | Could | Planned | Security SD-6 | — | Roadmap 10 | — | No case |
| SER-16 | How each series is used | Should | Planned | Data Schema 5.17 | — | P4-1 | — | No case |

### 5.6 Blocks

PRD [section 6.6](PRD.md#66-blocks).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| BLK-1 | The block set authors and readers have | Must | Partial | TAD 8.4; ADR-0006; Data Schema 6.3; Design Brief 7.3 | 38 block types accepted on save (`KNOWN_BLOCK_TYPES`) | Deploy PR #60 (P1-1); P2-8 (FLOW-6) | [TC-BLK-01](testing/cases/blocks.md#tc-blk-01-text-and-layout-blocks), [TC-BLK-02](testing/cases/blocks.md#tc-blk-02-media-and-file-blocks), [TC-BLK-03](testing/cases/blocks.md#tc-blk-03-carousel), [TC-BLK-04](testing/cases/blocks.md#tc-blk-04-code-maths-diagrams-serial-monitor-and-html-embed), [TC-BLK-05](testing/cases/blocks.md#tc-blk-05-annotated-code), [TC-BLK-06](testing/cases/blocks.md#tc-blk-06-quiz-poll-tabs-accordion-timeline-and-procedure), [TC-BLK-07](testing/cases/blocks.md#tc-blk-07-flashcard-deck-image-hotspot-and-comparison-table), [TC-BLK-08](testing/cases/blocks.md#tc-blk-08-live-data-blocks), [TC-BLK-09](testing/cases/blocks.md#tc-blk-09-simulation-blocks), [TC-BLK-10](testing/cases/blocks.md#tc-blk-10-a-tutorial-saved-by-an-older-version-still-opens), [TC-LRN-16](testing/cases/learning.md#tc-lrn-16-flashcard-progress-is-kept), [TC-LIVE-05](testing/cases/live-data.md#tc-live-05-place-a-chart-value-gauge-and-sensor-feed), [TC-PLT-02](testing/cases/platform.md#tc-plt-02-an-html-embed-cant-reach-the-readers-account), [TC-PLT-03](testing/cases/platform.md#tc-plt-03-a-simulation-frame-is-held-to-the-same-limits), [TC-READ-02](testing/cases/reading.md#tc-read-02-every-block-type-renders-for-a-reader) | Failing: TC-BLK-09 (TPF-12); TC-BLK-10 (TPF-7); TC-LIVE-05 (FLOW-6) |
| BLK-2 | 3D model viewer and map blocks | Should | Planned | ADR-0026 | — | P4-4 | — | No case |
| BLK-3 | The other planned blocks | Could | Planned | `frontend/src/components/builder/panels/PLANNED_COMPONENTS.md` | — | Roadmap 10 | — | No case |

### 5.7 Media

PRD [section 6.7](PRD.md#67-media).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| MED-1 | Images optimised for the web on upload | Must | Live | TAD 6.1 (asset-svc); TRD PERF-9 | `POST /assets` (resized to fit 1920 × 1920, WebP) | Initial build | [TC-BLK-02](testing/cases/blocks.md#tc-blk-02-media-and-file-blocks), [TC-MED-01](testing/cases/media.md#tc-med-01-an-uploaded-image-is-optimised-for-the-web), [TC-MED-02](testing/cases/media.md#tc-med-02-a-file-of-a-type-that-isnt-allowed) | Verified |
| MED-2 | Videos converted in the background; told when ready; retry | Must | Live | TAD 10.5; ADR-0014 | `POST /assets`, `GET /assets/{asset_id}/status`, `POST /assets/{asset_id}/retry-transcode`; the Celery worker; `asset.ready`, `asset.failed` | Initial build; P2-8 (FLOW-1) | [TC-MED-03](testing/cases/media.md#tc-med-03-a-video-is-converted-in-the-background), [TC-MED-04](testing/cases/media.md#tc-med-04-a-video-that-fails-and-its-retry), [TC-MED-05](testing/cases/media.md#tc-med-05-a-file-over-the-size-limit), [TC-MED-06](testing/cases/media.md#tc-med-06-videos-play-in-every-supported-browser), [TC-MED-16](testing/cases/media.md#tc-med-16-captions-on-an-uploaded-video), [TC-NTF-07](testing/cases/notifications.md#tc-ntf-07-the-uploader-hears-that-a-video-is-ready), [TC-NTF-08](testing/cases/notifications.md#tc-ntf-08-the-uploader-hears-that-a-video-failed) | Failing: TC-NTF-07 (FLOW-1); TC-NTF-08 (FLOW-1) |
| MED-3 | Admins set the largest video size | Must | Partial | TRD SEC-4 | `/admin/settings` (`video_max_upload_mb`), not read by asset-svc, which uses its own 500 MB setting | P2-20 | [TC-MED-05](testing/cases/media.md#tc-med-05-a-file-over-the-size-limit), [TC-MED-07](testing/cases/media.md#tc-med-07-an-admin-changes-the-largest-video-size) | Verified |
| MED-4 | Embed a YouTube or Vimeo video | Must | Live | Security 7.3, TH-61; TAD RISK-38 | `video` (`embedUrl`) | Deploy PR #60 (P1-5: TPF-4, TH-61) | [TC-BLK-02](testing/cases/blocks.md#tc-blk-02-media-and-file-blocks), [TC-MED-08](testing/cases/media.md#tc-med-08-embed-a-youtube-or-vimeo-video) | Verified |
| MED-5 | PDFs and files to download | Should | Live | Data Schema 8.2 | `pdf_viewer`, `download`; `/media/{asset_id}` | Initial build | [TC-BLK-02](testing/cases/blocks.md#tc-blk-02-media-and-file-blocks), [TC-MED-02](testing/cases/media.md#tc-med-02-a-file-of-a-type-that-isnt-allowed), [TC-MED-09](testing/cases/media.md#tc-med-09-show-a-pdf-in-the-page), [TC-MED-10](testing/cases/media.md#tc-med-10-offer-a-file-to-download) | Verified |
| MED-6 | A media library: tags, search, usage, trash | Should | Live | Data Schema 5.9, 8.4 | `/admin/assets`; `GET /assets`, the tag, usage, trash and restore operations, `DELETE /assets/{asset_id}/permanent`, `POST /assets/bulk-delete` | Initial build; PR #22 | [TC-MED-11](testing/cases/media.md#tc-med-11-tag-search-and-sort-files), [TC-MED-12](testing/cases/media.md#tc-med-12-see-where-a-file-is-used), [TC-MED-13](testing/cases/media.md#tc-med-13-move-to-trash-and-restore), [TC-MED-14](testing/cases/media.md#tc-med-14-a-file-in-use-needs-confirmation), [TC-MED-15](testing/cases/media.md#tc-med-15-delete-for-good) | Verified |

### 5.8 Review and publishing

PRD [section 6.8](PRD.md#68-review-and-publishing).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| PUB-1 | Submit for review; get it back with changes requested | Must | Live | TAD 10.3; ADR-0009; APD 5.4, F-5, F-6 | `POST /tutorials/{tutorial_id}/submit`, `…/request-changes`; `tutorial.submitted` | Initial build; P2-8 (FLOW-7, FLOW-8) | [TC-PUB-01](testing/cases/publishing.md#tc-pub-01-an-author-submits-a-saved-draft), [TC-PUB-02](testing/cases/publishing.md#tc-pub-02-submitting-a-tutorial-that-was-never-saved), [TC-PUB-03](testing/cases/publishing.md#tc-pub-03-changes-requested-then-resubmitted), [TC-PUB-04](testing/cases/publishing.md#tc-pub-04-only-the-author-submits), [TC-PUB-19](testing/cases/publishing.md#tc-pub-19-an-admin-submits-a-deleted-authors-tutorial), [TC-PUB-20](testing/cases/publishing.md#tc-pub-20-editors-and-admins-submit-their-own-and-someone-else-approves), [TC-PUB-23](testing/cases/publishing.md#tc-pub-23-the-author-takes-back-what-they-submitted) | Verified |
| PUB-2 | Review, then approve or send back | Must | Live | TAD 10.3; APD 5.5 | `/review/[id]`; `POST …/approve`, `POST …/request-changes`; `tutorial.approved` | Initial build | [TC-PUB-03](testing/cases/publishing.md#tc-pub-03-changes-requested-then-resubmitted), [TC-PUB-20](testing/cases/publishing.md#tc-pub-20-editors-and-admins-submit-their-own-and-someone-else-approves), [TC-PUB-05](testing/cases/publishing.md#tc-pub-05-an-editor-reviews-and-approves), [TC-PUB-06](testing/cases/publishing.md#tc-pub-06-an-action-on-a-tutorial-in-the-wrong-status), [TC-PUB-07](testing/cases/publishing.md#tc-pub-07-authors-and-learners-cant-review), [TC-PUB-22](testing/cases/publishing.md#tc-pub-22-send-back-an-approved-tutorial) | Partly automated (5 of 6) |
| PUB-3 | Publish, unpublish, archive | Must | Live | TAD 10.3; Data Schema 12.1; API A-8 | `/admin/tutorials`; `POST …/publish`, `…/unpublish`, `…/archive`; `tutorial.published`, `tutorial.unpublished` | Initial build; P1-23 (409 for a wrong state) | [TC-PUB-06](testing/cases/publishing.md#tc-pub-06-an-action-on-a-tutorial-in-the-wrong-status), [TC-PUB-07](testing/cases/publishing.md#tc-pub-07-authors-and-learners-cant-review), [TC-PUB-08](testing/cases/publishing.md#tc-pub-08-an-admin-publishes-an-approved-tutorial), [TC-PUB-09](testing/cases/publishing.md#tc-pub-09-editors-cant-publish), [TC-PUB-10](testing/cases/publishing.md#tc-pub-10-unpublish), [TC-PUB-11](testing/cases/publishing.md#tc-pub-11-archive-from-any-status), [TC-PUB-21](testing/cases/publishing.md#tc-pub-21-bring-an-archived-tutorial-back) | Partly automated (6 of 7) |
| PUB-4 | Readers see only reviewed content | Must | Partial | ADR-0009; TAD RISK-6, TQ-4 | The published-version pointer; `PUT /tutorials/{tutorial_id}` changes the title and description at once | P2-15 | [TC-PUB-08](testing/cases/publishing.md#tc-pub-08-an-admin-publishes-an-approved-tutorial), [TC-PUB-10](testing/cases/publishing.md#tc-pub-10-unpublish), [TC-PUB-21](testing/cases/publishing.md#tc-pub-21-bring-an-archived-tutorial-back), [TC-PUB-12](testing/cases/publishing.md#tc-pub-12-saving-during-review-doesnt-change-what-readers-get), [TC-PUB-13](testing/cases/publishing.md#tc-pub-13-settings-outside-the-page-tree-on-a-published-tutorial), [TC-READ-03](testing/cases/reading.md#tc-read-03-an-unpublished-tutorial-is-never-shown) | Partly automated (5 of 6) |
| PUB-5 | Push fixes live without a new review | Must | Live | ADR-0009 | `POST …/push-live` | Initial build | [TC-PUB-14](testing/cases/publishing.md#tc-pub-14-an-editor-pushes-a-fix-live), [TC-PUB-15](testing/cases/publishing.md#tc-pub-15-authors-cant-push-live) | Verified |
| PUB-6 | Authors edit only their own tutorials | Must | Live | TAD 9.3; Security 6 | Access checks in tutorial-svc | Initial build; P2-8 (FLOW-11) | [TC-PUB-04](testing/cases/publishing.md#tc-pub-04-only-the-author-submits), [TC-PUB-16](testing/cases/publishing.md#tc-pub-16-an-author-edits-only-their-own-tutorials), [TC-PUB-17](testing/cases/publishing.md#tc-pub-17-editors-and-admins-edit-any-tutorial) | Verified |
| PUB-7 | A record of who did what | Should | Partial | Data Schema 5.18, D-3 | `/admin/audit`; `GET /audit-log` | P2-10 | [TC-PUB-18](testing/cases/publishing.md#tc-pub-18-see-who-did-what) | Not yet verified |

### 5.9 Notifications

PRD [section 6.9](PRD.md#69-notifications). The services create in-app notifications, but no screen shows them (APD FLOW-1).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| NTF-1 | A tutorial is submitted (editors, admins) | Must | Partial | TAD 7.2, 7.3; ADR-0011; APD F-1 | `tutorial.submitted`; `GET /notifications`; `/ws/notifications` | P2-8 (FLOW-1, API-25) | [TC-NTF-01](testing/cases/notifications.md#tc-ntf-01-editors-and-admins-hear-of-a-submission), [TC-NTF-09](testing/cases/notifications.md#tc-ntf-09-mark-notifications-as-read), [TC-NTF-10](testing/cases/notifications.md#tc-ntf-10-notifications-arrive-after-the-connection-drops) | Failing: TC-NTF-01 (FLOW-1); TC-NTF-09 (FLOW-1); TC-NTF-10 (API-25) |
| NTF-2 | A tutorial is approved (admins) | Must | Partial | TAD 7.2; APD F-1 | `tutorial.approved` | P2-8 (FLOW-1) | [TC-NTF-02](testing/cases/notifications.md#tc-ntf-02-admins-hear-of-an-approval), [TC-NTF-09](testing/cases/notifications.md#tc-ntf-09-mark-notifications-as-read), [TC-NTF-10](testing/cases/notifications.md#tc-ntf-10-notifications-arrive-after-the-connection-drops) | Failing: TC-NTF-02 (FLOW-1); TC-NTF-09 (FLOW-1); TC-NTF-10 (API-25) |
| NTF-3 | My tutorial is published or unpublished | Must | Partial | TAD 7.2; APD F-1 | `tutorial.published`, `tutorial.unpublished` | P2-8 (FLOW-1) | [TC-NTF-03](testing/cases/notifications.md#tc-ntf-03-the-author-hears-that-their-tutorial-is-published), [TC-NTF-04](testing/cases/notifications.md#tc-ntf-04-the-author-hears-that-their-tutorial-is-unpublished), [TC-NTF-09](testing/cases/notifications.md#tc-ntf-09-mark-notifications-as-read), [TC-NTF-10](testing/cases/notifications.md#tc-ntf-10-notifications-arrive-after-the-connection-drops) | Failing: TC-NTF-03 (FLOW-1); TC-NTF-04 (FLOW-1); TC-NTF-09 (FLOW-1); TC-NTF-10 (API-25) |
| NTF-4 | Changes are requested on my tutorial | Must | Partial | APD F-5 | — (no notification is sent) | P2-8 (FLOW-7) | [TC-NTF-05](testing/cases/notifications.md#tc-ntf-05-the-author-hears-that-changes-are-requested), [TC-NTF-09](testing/cases/notifications.md#tc-ntf-09-mark-notifications-as-read), [TC-NTF-10](testing/cases/notifications.md#tc-ntf-10-notifications-arrive-after-the-connection-drops) | Failing: TC-NTF-05 (NTF-4 partial, FLOW-7); TC-NTF-09 (FLOW-1); TC-NTF-10 (API-25) |
| NTF-5 | My editing lock is force-released | Should | Partial | APD 5.9 | — (no notification is sent) | P2-8 (FLOW-20) | [TC-NTF-06](testing/cases/notifications.md#tc-ntf-06-the-author-hears-that-an-admin-released-their-lock), [TC-NTF-09](testing/cases/notifications.md#tc-ntf-09-mark-notifications-as-read), [TC-NTF-10](testing/cases/notifications.md#tc-ntf-10-notifications-arrive-after-the-connection-drops) | Failing: TC-NTF-06 (NTF-5 partial, FLOW-20); TC-NTF-09 (FLOW-1); TC-NTF-10 (API-25) |
| NTF-6 | My video is ready, or has failed | Must | Partial | TAD 10.5; APD F-1 | `asset.ready`, `asset.failed` | P2-8 (FLOW-1) | [TC-MED-03](testing/cases/media.md#tc-med-03-a-video-is-converted-in-the-background), [TC-MED-04](testing/cases/media.md#tc-med-04-a-video-that-fails-and-its-retry), [TC-NTF-07](testing/cases/notifications.md#tc-ntf-07-the-uploader-hears-that-a-video-is-ready), [TC-NTF-08](testing/cases/notifications.md#tc-ntf-08-the-uploader-hears-that-a-video-failed), [TC-NTF-09](testing/cases/notifications.md#tc-ntf-09-mark-notifications-as-read), [TC-NTF-10](testing/cases/notifications.md#tc-ntf-10-notifications-arrive-after-the-connection-drops) | Failing: TC-NTF-07 (FLOW-1); TC-NTF-08 (FLOW-1); TC-NTF-09 (FLOW-1); TC-NTF-10 (API-25) |
| NTF-7 | Account e-mails | Must | Live | ADR-0017; Design Brief 11.4 | notif-svc; `email.otp`, `email.account_notice`, `email.user_invited` | Initial build | [TC-ACC-01](testing/cases/accounts.md#tc-acc-01-sign-up-with-an-e-mail-code-and-become-a-learner), [TC-ACC-13](testing/cases/accounts.md#tc-acc-13-reset-a-password-with-an-e-mailed-code), [TC-ACC-20](testing/cases/accounts.md#tc-acc-20-invite-an-outside-instructor-as-an-author), [TC-NTF-11](testing/cases/notifications.md#tc-ntf-11-each-account-e-mail-arrives-with-what-it-needs), [TC-NTF-12](testing/cases/notifications.md#tc-ntf-12-e-mails-reach-a-real-inbox) | Partly automated (2 of 4) |

### 5.10 Live data (MQTT)

PRD [section 6.10](PRD.md#610-live-data-mqtt).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| LIVE-1 | Connect external brokers; passwords encrypted | Must | Live | TAD 10.4; ADR-0012; TRD SEC-5 | `/admin/mqtt`; `POST /mqtt/brokers`, `PUT /mqtt/brokers/{broker_id}`, `DELETE …`, `POST …/test` | Initial build; P1-12 (address check, #50); API-18 not yet placed | [TC-LIVE-01](testing/cases/live-data.md#tc-live-01-add-a-broker-and-test-the-connection), [TC-LIVE-02](testing/cases/live-data.md#tc-live-02-a-wrong-password-or-address), [TC-LIVE-03](testing/cases/live-data.md#tc-live-03-broker-passwords-are-never-shown-again), [TC-LIVE-04](testing/cases/live-data.md#tc-live-04-change-a-brokers-settings) | Failing: TC-LIVE-04 (API-18) |
| LIVE-2 | Place live-data blocks and pick broker and topic | Must | Live | TAD 10.4; Design Brief 8; APD F-8 | `mqtt_chart`, `mqtt_value`, `mqtt_gauge`, `sensor_feed`; `GET /mqtt/brokers` | P2-8 (FLOW-6); P1-13 (charts) | [TC-BLK-08](testing/cases/blocks.md#tc-blk-08-live-data-blocks), [TC-LIVE-05](testing/cases/live-data.md#tc-live-05-place-a-chart-value-gauge-and-sensor-feed), [TC-LIVE-06](testing/cases/live-data.md#tc-live-06-a-block-with-a-wrong-topic) | Failing: TC-LIVE-05 (FLOW-6) |
| LIVE-3 | The latest value at once, then live within 2 seconds | Must | Live | TAD 10.4; ADR-0011, ADR-0012; TRD PERF-7 | `/ws/mqtt`; the cached latest values | Initial build | [TC-LIVE-07](testing/cases/live-data.md#tc-live-07-the-latest-value-at-once-then-updates-within-2-seconds), [TC-LIVE-08](testing/cases/live-data.md#tc-live-08-live-data-after-the-connection-drops) | Verified |
| LIVE-4 | Live data for readers without an account | Should | Live | Security 7.5, SD-2 | `/ws/mqtt` without sign-in, for any topic | P1-11 (only topics in published tutorials) | [TC-LIVE-09](testing/cases/live-data.md#tc-live-09-signed-out-readers-see-live-data), [TC-LIVE-11](testing/cases/live-data.md#tc-live-11-signed-out-readers-get-only-the-topics-published-tutorials-use), [TC-LIVE-12](testing/cases/live-data.md#tc-live-12-mqtt-svc-subscribes-only-to-the-topics-in-use), [TC-PLT-01](testing/cases/platform.md#tc-plt-01-nothing-a-reader-needs-is-behind-an-account) | Partly automated (3 of 4) |
| LIVE-5 | Active topics and the latest messages | Should | Live | TAD 10.4 | `/admin/mqtt`; `GET /mqtt/brokers/topics`, `…/payload-tail`, `…/bridges/state` | Initial build | [TC-LIVE-12](testing/cases/live-data.md#tc-live-12-mqtt-svc-subscribes-only-to-the-topics-in-use), [TC-LIVE-10](testing/cases/live-data.md#tc-live-10-see-active-topics-and-the-latest-messages) | Partly automated (1 of 2) |
| LIVE-6 | The internal broker relays external topics | Could | Planned | ADR-0013; TAD TQ-2 | — | Roadmap 10 | — | No case |

### 5.11 Shop

PRD [section 6.11](PRD.md#611-shop).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| SHOP-1 | The parts catalogue, with filters | Must | Live | Data Schema 5.15, D-11; APD 5.8, F-4 | `/shop`; `GET /shop/products`, `GET /shop/categories`, `GET /shop/warehouse` | P2-8 (FLOW-2); Data Schema D-11 not yet placed | [TC-SHOP-01](testing/cases/shop.md#tc-shop-01-browse-parts-with-prices-and-stock), [TC-SHOP-02](testing/cases/shop.md#tc-shop-02-filter-and-sort-the-catalogue), [TC-SHOP-03](testing/cases/shop.md#tc-shop-03-the-shop-takes-no-orders) | Not yet verified |
| SHOP-2 | From a part to the tutorials that use it | Must | Live | Data Schema 5.15 | `/shop` (`tutorial_paths`) | P2-8 (FLOW-16); P3-4 | [TC-SHOP-04](testing/cases/shop.md#tc-shop-04-open-the-tutorials-that-use-a-part), [TC-SHOP-05](testing/cases/shop.md#tc-shop-05-from-a-tutorial-or-the-home-page-to-a-part) | Not yet verified |
| SHOP-3 | A tutorial's parts list | Should | Planned | Data Schema 6.3 (`parts_list`) | — | P3-4 | — | No case |
| SHOP-4 | Manage products; a stock overview | Must | Partial | Data Schema 5.15 | `/admin/products`; `POST /shop/products`, `PUT …/{product_id}`, `DELETE …/{product_id}` | Deploy PR #60 (P1-3: API-1, TAD RISK-39) | [TC-SHOP-06](testing/cases/shop.md#tc-shop-06-add-a-product), [TC-SHOP-07](testing/cases/shop.md#tc-shop-07-edit-and-remove-a-product), [TC-SHOP-08](testing/cases/shop.md#tc-shop-08-a-product-with-missing-or-wrong-details), [TC-SHOP-09](testing/cases/shop.md#tc-shop-09-see-the-stock-overview) | Not yet verified |
| SHOP-5 | Part views and click-throughs | Should | Planned | Data Schema 5.17 | — | P4-1 | — | No case |
| SHOP-6 | Cart, checkout, payment | Could | Planned | Security SD-6; PRD Q-3 | — | Roadmap 10 | — | No case |

### 5.12 Administration

PRD [section 6.12](PRD.md#612-administration).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| ADM-1 | People: roles, deactivation, deletion | Must | Live | TAD 6.1 (user-svc); Data Schema 13.3, D-2 | `/admin/users`; `GET /users`, `PUT /users/{user_id}`, `DELETE /users/{user_id}`; `user.deleted` | — | [TC-ADM-01](testing/cases/admin.md#tc-adm-01-list-and-find-people), [TC-ADM-02](testing/cases/admin.md#tc-adm-02-change-a-role), [TC-ADM-03](testing/cases/admin.md#tc-adm-03-deactivate-someone), [TC-ADM-04](testing/cases/admin.md#tc-adm-04-delete-someone), [TC-ADM-05](testing/cases/admin.md#tc-adm-05-only-admins-manage-people) | Not yet verified |
| ADM-2 | The site's colours, fonts and pairings | Must | Live | Design Brief 3.3, 3.5 | `/admin/theme`; `GET /settings/theme`, `PUT /settings`, the font-pairing operations; `stores/theme.ts` | P2-1 (DES-2) | [TC-ADM-05](testing/cases/admin.md#tc-adm-05-only-admins-manage-people), [TC-ADM-06](testing/cases/admin.md#tc-adm-06-change-the-brand-colour), [TC-ADM-07](testing/cases/admin.md#tc-adm-07-change-the-corner-radius-and-the-site-font), [TC-ADM-08](testing/cases/admin.md#tc-adm-08-manage-font-pairings), [TC-BLD-10](testing/cases/builder.md#tc-bld-10-the-site-theme-is-the-default) | Partly automated (1 of 5) |
| ADM-3 | Site name, description and banners | Must | Partial | Data Schema 5.12 | `/admin/settings`; `PUT /settings`, `PUT /settings/banners` | TPF-5 not yet placed | [TC-ADM-05](testing/cases/admin.md#tc-adm-05-only-admins-manage-people), [TC-ADM-09](testing/cases/admin.md#tc-adm-09-change-the-site-name-and-description), [TC-ADM-10](testing/cases/admin.md#tc-adm-10-change-the-home-page-banners) | Failing: TC-ADM-09 (TPF-5) |
| ADM-4 | Tracks | Should | Live | Data Schema 5.6 | `/admin/tutorials`; `POST /tracks`, `PUT /tracks/{track_id}`, `DELETE /tracks/{track_id}` | Initial build | [TC-ADM-05](testing/cases/admin.md#tc-adm-05-only-admins-manage-people), [TC-ADM-11](testing/cases/admin.md#tc-adm-11-create-edit-order-and-delete-tracks) | Not yet verified |
| ADM-5 | Every editing lock, and force-release | Must | Live | ADR-0007 | `/admin/tutorials`; `GET /tutorials/admin/locks`, `DELETE /tutorials/admin/locks/{tutorial_id}` | Initial build; P2-8 (FLOW-20) | [TC-ADM-05](testing/cases/admin.md#tc-adm-05-only-admins-manage-people), [TC-ADM-12](testing/cases/admin.md#tc-adm-12-see-and-force-release-editing-locks), [TC-NTF-06](testing/cases/notifications.md#tc-ntf-06-the-author-hears-that-an-admin-released-their-lock) | Failing: TC-ADM-12 (FLOW-20); TC-NTF-06 (NTF-5 partial, FLOW-20) |
| ADM-6 | How each tutorial is used | Should | Partial | Data Schema 5.17; Security SD-13 | `/admin/analytics`; `GET /tutorials/admin/analytics` (signed-in learners only) | P2-18; P4-1 | [TC-ADM-05](testing/cases/admin.md#tc-adm-05-only-admins-manage-people), [TC-ADM-13](testing/cases/admin.md#tc-adm-13-see-readers-progress-completions-and-time), [TC-ADM-14](testing/cases/admin.md#tc-adm-14-anonymous-reading-is-counted) | Failing: TC-ADM-14 (not built) |

### 5.13 Product qualities

PRD [section 6.13](PRD.md#613-product-qualities).

| ID | Requirement | Priority | PRD | Design | Built in | Work | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| PLT-1 | Reading is free | Must | Live | APD 8 | No paywall; sign-in only for polls, saved quiz scores and saved progress | Initial build | [TC-LRN-12](testing/cases/learning.md#tc-lrn-12-a-signed-out-reader-answers-a-quiz), [TC-LIVE-09](testing/cases/live-data.md#tc-live-09-signed-out-readers-see-live-data), [TC-PLT-01](testing/cases/platform.md#tc-plt-01-nothing-a-reader-needs-is-behind-an-account), [TC-READ-01](testing/cases/reading.md#tc-read-01-read-a-published-tutorial-without-an-account) | Verified |
| PLT-2 | Embedded content can't act as TechLearn | Must | Partial | ADR-0010; Security 7.3, SD-3, SD-7; TRD SEC-7 | `html_embed`, the `sim_*` blocks | P1-11; P1-5 (TH-13) | [TC-BLK-09](testing/cases/blocks.md#tc-blk-09-simulation-blocks), [TC-LIVE-11](testing/cases/live-data.md#tc-live-11-signed-out-readers-get-only-the-topics-published-tutorials-use), [TC-PLT-02](testing/cases/platform.md#tc-plt-02-an-html-embed-cant-reach-the-readers-account), [TC-PLT-03](testing/cases/platform.md#tc-plt-03-a-simulation-frame-is-held-to-the-same-limits), [TC-PLT-04](testing/cases/platform.md#tc-plt-04-text-from-authors-cant-run-scripts-in-the-page) | Failing: TC-BLK-09 (TPF-12) |
| PLT-3 | WCAG 2.1 AA | Should | Partial | Design Brief 10; TRD CMP-3 | — | P2-1; P2-6 | [TC-PLT-05](testing/cases/platform.md#tc-plt-05-no-serious-accessibility-faults-on-any-page), [TC-PLT-06](testing/cases/platform.md#tc-plt-06-everything-can-be-done-with-the-keyboard), [TC-PLT-07](testing/cases/platform.md#tc-plt-07-a-screen-reader-can-read-a-tutorial-and-take-a-quiz), [TC-PLT-08](testing/cases/platform.md#tc-plt-08-motion-can-be-reduced) | Failing: TC-PLT-05 (DES-18); TC-PLT-06 (TPF-25) |
| PLT-4 | Our own server; readers' data stays there | Must | Live | Infrastructure 4, 7; ADR-0020 | Fonts and icons come from TechLearn itself (DES-5, #51, P2-2) | P1-5 (#51); P1-13; P2-2; P1-18 | [TC-PLT-09](testing/cases/platform.md#tc-plt-09-pages-load-nothing-from-other-sites-by-default), [TC-PLT-12](testing/cases/platform.md#tc-plt-12-the-api-reference-is-public-and-loads-nothing-from-other-sites), [TC-PLT-10](testing/cases/platform.md#tc-plt-10-readers-data-stays-on-the-server) | Verified |
| PLT-5 | People see their data and get it deleted | Should | Planned | Security 10; Data Schema 13.1, 13.3 | — | P4-2 | — | No case |
| PLT-6 | The licence notice on every tutorial | Must | Planned | — | — | P2-9 | — | No case |
| PLT-7 | Instructors keep their copyright | Must | Planned | Data Schema 13.3 | — | P2-9 | — | No case |

---

## 6. TRD requirements

The TRD measures most of these with load tests, drills, monitoring or the code itself. The Evidence column says how; their results will be the reports of documentation index #19.

### 6.1 Performance

TRD [section 3](TRD.md#3-performance).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| PERF-1 | Published tutorials feel fast | Not measured | TAD 13.1 | — | P4-1 (field data); Lighthouse CI not yet placed | Field data in the analytics service; Lighthouse CI on each release (Test Strategy 4.6) | — | No case |
| PERF-2 | Public pages arrive fully built | Planned | ADR-0021; TAD 15 | — | P3-6 | The stack smoke test fetches pages without JavaScript | [TC-READ-15](testing/cases/reading.md#tc-read-15-a-shared-link-shows-a-title-summary-and-image) | Failing: TC-READ-15 (not built) |
| PERF-3 | API reads are fast | Met on a local copy of the shared server | TAD 13.1 | — | P1-18 | k6 under the CAP-1 load; Kong's latency in production | — | No case |
| PERF-4 | API writes are fast | Met on a local copy | TAD 13.1 | — | P1-18 | As PERF-3 | — | No case |
| PERF-5 | Search is fast with 10,000 tutorials | Met on a local copy | ADR-0016 | `GET /search` | None yet (Test Strategy 4.6) | k6 against a seeded database | — | No case |
| PERF-6 | Few server errors under load | Met on a local copy | TAD 13.1 | — | P1-18 | k6; production logs | — | No case |
| PERF-7 | Live data is live | Met on a local copy | ADR-0011, ADR-0012 | `/ws/mqtt` | P1-22 (the test broker); P1-18 | A timed test message read by a WebSocket client | [TC-LIVE-07](testing/cases/live-data.md#tc-live-07-the-latest-value-at-once-then-updates-within-2-seconds) | Verified |
| PERF-8 | Videos are ready soon after upload | Not measured | ADR-0014 | The Celery worker, FFmpeg | None yet (Test Strategy 4.6) | Asset timestamps, upload to ready | — | No case |
| PERF-9 | Images are optimised on upload | Met | TAD 6.1 (asset-svc) | `POST /assets` | Initial build | The code | [TC-MED-01](testing/cases/media.md#tc-med-01-an-uploaded-image-is-optimised-for-the-web) | Verified |

### 6.2 Availability and recovery

TRD [section 4](TRD.md#4-availability-and-recovery).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| AVL-1 | Reading is available 99.5% of each month | Not measured | Infrastructure 12 | — | P1-16 | The uptime check (OPS-1) | — | No case |
| AVL-2 | At most 24 hours of data lost | Partial | Infrastructure 11 | `scripts/backup/techlearn-backup.sh`: nightly, encrypted; `pull-backups.ps1` (PC) and `pull-backups.sh` (NAS) copy them off over a read-only SFTP account (`sshd-techlearn-pull.conf`) | PR #16; #49 (the pulls); P1-16 (the NAS) | Backup job reports; the restore drill (AVL-3) | — | No case |
| AVL-3 | Back within 4 hours | Not met | Infrastructure 8, 9 | — | P1-18 | A timed restore drill | — | No case |
| AVL-4 | A bad release undone in 15 minutes | Not measured in production; rollbacks with the deploy script took 17 to 55 s on a local copy of the shared server on 2026-12-17 | ADR-0018, ADR-0019; deployment.md | `TECHLEARN_TAG` and pull + up | None yet (a timed rollback) | Deploy records | — | No case |
| AVL-5 | One failing part doesn't stop reading | Met on the test stack | TAD 13.2 | — | P2-21 (the fault test) | A fault test in the stack smoke test | [TC-PLT-14](testing/cases/platform.md#tc-plt-14-readers-go-on-reading-while-a-part-is-down), [TC-PLT-13](testing/cases/platform.md#tc-plt-13-an-open-tab-says-when-it-needs-a-reload) | Verified |

### 6.3 Capacity

TRD [section 5](TRD.md#5-capacity).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| CAP-1 | 500 readers at once | Partial | TAD 13.1; ADR-0020 | — | P1-18 | HTTP and WebSocket load test with k6 | — | No case |
| CAP-2 | 10,000 published tutorials | Partial | Data Schema 14 | — | None yet (Test Strategy 4.6) | k6 against a seeded database | — | No case |
| CAP-3 | Room for media | Not measured | Infrastructure 15.2; ADR-0015 | Local Docker volumes | Roadmap 5 (disk check); Roadmap 10 (R2) | The disk alert (OPS-4) | — | No case |
| CAP-4 | Inside the memory budget | Met on the shared server at idle | ADR-0020; Infrastructure 15.1 | `docker-compose.shared-host.yml` (memory limits, `techlearn.slice`) | PR #1; P1-18 (own server) | `systemd-cgtop`, `docker stats` | — | No case |

### 6.4 Compatibility and accessibility

TRD [section 6](TRD.md#6-compatibility-and-accessibility).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| CMP-1 | Supported browsers | Met | Test Strategy 4.4 | Vite's default build target | Initial build; P1-22 (Firefox and WebKit on `main`) | The build target; a check by hand before a major release | [TC-MED-06](testing/cases/media.md#tc-med-06-videos-play-in-every-supported-browser), [TC-PLT-11](testing/cases/platform.md#tc-plt-11-the-supported-browsers), [TC-READ-13](testing/cases/reading.md#tc-read-13-reading-on-a-real-phone) | Not yet verified |
| CMP-2 | From 360 px wide | Not measured | Design Brief 9 | The 12-column grid, one column on phones | P1-22 (phone profile) | Lighthouse mobile run; a check by hand | [TC-PLT-11](testing/cases/platform.md#tc-plt-11-the-supported-browsers), [TC-READ-12](testing/cases/reading.md#tc-read-12-a-tutorial-becomes-one-column-on-a-phone), [TC-READ-13](testing/cases/reading.md#tc-read-13-reading-on-a-real-phone) | Partly automated (1 of 2) |
| CMP-3 | WCAG 2.1 AA | Not measured | Design Brief 10; Test Strategy 4.5 | — | P1-22 (axe); P2-1; P2-6 | axe in the Playwright suite; an audit by hand | [TC-MED-16](testing/cases/media.md#tc-med-16-captions-on-an-uploaded-video), [TC-PLT-05](testing/cases/platform.md#tc-plt-05-no-serious-accessibility-faults-on-any-page), [TC-PLT-06](testing/cases/platform.md#tc-plt-06-everything-can-be-done-with-the-keyboard), [TC-PLT-07](testing/cases/platform.md#tc-plt-07-a-screen-reader-can-read-a-tutorial-and-take-a-quiz) | Failing: TC-PLT-05 (DES-18); TC-PLT-06 (TPF-25) |

### 6.5 Security

TRD [section 7](TRD.md#7-security). The threats and controls behind these are in the Security and Threat Model.

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| SEC-1 | Access and refresh tokens | Met | TAD 9.2; ADR-0005, ADR-0029, ADR-0030; Security SD-1, SD-9 | auth-svc (`utils/sessions.py`, `utils/jwt.py`); `utils/auth.py` in every service; the shared package | Initial build; P1-6; P1-7 | `test_sessions.py`, `test_token_contract.py` (auth-svc), `test_ending_sessions.py` (user-svc), `test_session_sockets.py` (tutorial-svc), `test_auth.py` (shared package) | — | No case |
| SEC-2 | Argon2id password hashing | Met | Security 7.1 | `utils/passwords.py` in auth-svc and user-svc; `scripts/seed-admin.py` | P1-9 | Code review | — | No case |
| SEC-3 | Rate limits in Kong | Met | TAD 5.2 | `kong/kong.yml` | Initial build | `kong/kong.yml`; the stack smoke test | — | No case |
| SEC-4 | Uploads checked by their content | Met | Security 7.4 | asset-svc (content sniffing; 500 MB server setting) | P2-20 | API tests | — | No case |
| SEC-5 | Broker passwords encrypted, never returned | Met | ADR-0012; Security 7.5 | mqtt-svc (`FERNET_KEY`) | Initial build | Code review | [TC-LIVE-03](testing/cases/live-data.md#tc-live-03-broker-passwords-are-never-shown-again) | Verified |
| SEC-6 | HTTPS everywhere | Met | Infrastructure 4.2, 7.2 | The shared server's edge nginx; certbot | Initial build; P1-18 (own nginx and Let's Encrypt) | The certificate renewal log | — | No case |
| SEC-7 | Embedded content isolated | Not met | ADR-0010; Security 7.3 | `sandbox` on the embed and simulation frames | P1-11 | Playwright checks of the frames' attributes and limits (J-4, TC-PLT-02 and TC-PLT-03) | — | No case |
| SEC-8 | Secrets only in `.env`; gitleaks | Partial | Security 7.8 | gitleaks in CI | P1-12 (TH-51) | gitleaks on every pull request | — | No case |
| SEC-9 | Admins confirm sign-in with TOTP | Partial | Security SD-10 | — | P1-8 | API tests | [TC-ACC-24](testing/cases/accounts.md#tc-acc-24-an-admin-or-editor-without-an-app-sets-it-up-at-sign-in), [TC-ACC-25](testing/cases/accounts.md#tc-acc-25-sign-in-with-a-code), [TC-ACC-26](testing/cases/accounts.md#tc-acc-26-a-challenge-works-once-and-expires), [TC-ACC-27](testing/cases/accounts.md#tc-acc-27-a-code-works-once-with-a-little-clock-difference), [TC-ACC-28](testing/cases/accounts.md#tc-acc-28-wrong-codes-are-limited), [TC-ACC-29](testing/cases/accounts.md#tc-acc-29-recovery-codes), [TC-ACC-30](testing/cases/accounts.md#tc-acc-30-a-role-that-needs-it-cant-do-without-it), [TC-ACC-31](testing/cases/accounts.md#tc-acc-31-password-reset-doesnt-get-round-it), [TC-ACC-33](testing/cases/accounts.md#tc-acc-33-lost-phone-reset-by-an-admin-or-on-the-server), [TC-ACC-34](testing/cases/accounts.md#tc-acc-34-nothing-secret-leaves) | Verified |
| SEC-10 | Password hashing within the memory limits | Partial | Security 7.1 | `utils/passwords.py` (2 at once); `docker-compose.shared-host.yml` (320 MB) | P1-9 | A load test of sign-in | — | No case |
| SEC-11 | Containers with only the rights they need | Met | Security SD-8 | `docker-compose.yml` (`x-hardened`) | P2-19 | The stack smoke test | — | No case |
| SEC-12 | Each service its own user in MongoDB, Redis and Kafka | Met | ADR-0033; Security SD-8 | `mongo/init/`; `redis/`; `kafka/start.sh` | P2-19 | Every API test (`techlearn_common.testing`); `test_kafka_login.py`; the stack smoke test (`kafka_login_check.py`) | — | No case |

### 6.6 Environments

TRD [section 8](TRD.md#8-environments).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| ENV-1 | TechLearn on its own server by 2027-03-31 | Planned | Infrastructure 7 to 9 | — | P1-18 | The move | — | No case |
| ENV-2 | The same images everywhere | Met | ADR-0018 | `release.yml`; `docker-compose.prod.yml` | PR #1 | Release runs | — | No case |

### 6.7 Operations

TRD [section 10](TRD.md#10-operations).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| OPS-1 | An external check every minute | Planned | Infrastructure 12 | — | P1-16 | Uptime Kuma's history | — | No case |
| OPS-2 | One error tracker for the browser and every service | Dropped on 2026-12-22 | — | Built in #52, removed before it was ever switched on | P1-19 (dropped) | — | — | No case |
| OPS-3 | Logs rotate | Met | Infrastructure 5 | `docker-compose.prod.yml` | PR #1 | The compose file | — | No case |
| OPS-4 | An alert when the disk is 80% full | Partial | Infrastructure 12 | `scripts/backup/techlearn-diskcheck.sh` and its timer | #49 | The alert, tested once | — | No case |
| OPS-5 | Build once, promote by tag, deploy a merged release | Built; automatic deploys are switched off | ADR-0018, ADR-0032 | `release.yml`, `deploy-watch.yml`, `auto-deploy.sh`; deployment.md | PR #1 | Release runs | — | No case |

### 6.8 Build and dependencies

TRD [section 11](TRD.md#11-build-and-dependencies).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| DEP-1 | Python 3.15 and Node 26 everywhere | Met | — | The Dockerfiles; CI reads the versions from them | PR #14 | CI | — | No case |
| DEP-2 | A lock file for each Python service | Planned | ADR-0022 | `uv.lock` in every service; Dependabot's `uv` updates | PR #16 | The Dockerfiles install with `uv sync --frozen` | — | No case |
| DEP-3 | Frontend packages locked | Met | — | `frontend/package-lock.json`; `npm ci` | Initial build | CI | — | No case |
| DEP-4 | PrimeVue removed | Built | ADR-0025 | — | P2-2, P2-3 | `src/test/libraries.spec.ts`, `src/test/icons.spec.ts` | — | No case |
| DEP-5 | The pull-request checks | Met | [Contribution Guide](CONTRIBUTING.md) | `.github/workflows/ci.yml` | PR #1; P1-24 (more checks) | CI | — | No case |
| DEP-6 | Kafka without ZooKeeper | Met | ADR-0023 | `docker-compose.yml` (`kafka`, KRaft); `scripts/deploy/deploy.sh` (going back) | P1-14 | The compose files | — | No case |
| DEP-7 | PyMongo's async API everywhere | Met | ADR-0024 | `techlearn_common.mongo` in every service | P2-20 | `libs/techlearn-common/tests/test_mongo.py`, run through every service | — | No case |
| DEP-8 | MongoDB 9.0 | Partial | ADR-0024 | `mongo:9.0`; the step check in `scripts/deploy/deploy.sh` | P1-15; #47 (8.0), #48 (9.0) | The compose files; the upgrade tried on a copy of a database (#47) | — | No case |

### 6.9 Testing

TRD [section 12](TRD.md#12-testing).

| ID | Requirement | TRD | Design | Built in | Work | Evidence | Cases | Verified |
|---|---|---|---|---|---|---|---|---|
| TST-1 | Playwright covers every live journey | Partial | Test Strategy 4.4, 6 | — | P1-22; P2-21; P3-7 | This matrix: every live requirement Verified | — | No case |
| TST-2 | Chromium, Firefox and WebKit | Met | Test Strategy 4.4, 9 | — | P1-22 | CI runs | — | No case |
| TST-3 | The suite on every pull request | Met | Test Strategy 9, 10 | — | P1-22 | CI runs | — | No case |
| TST-4 | Repeatable runs from a known seed | Met | Test Strategy 7.2 | — | P1-22 | The seed in `tests/seed/` | — | No case |

---

## 7. Statuses the cases contradict

Requirements the PRD calls Live, or the TRD calls Met, although at least one of their cases is expected to fail. Most fail on a smaller part of the requirement. The PRD's or TRD's owner decides whether the status changes, or the case is wrong. Generated:

<!-- rtm:mismatches -->
| Requirement | Status | What the cases show |
|---|---|---|
| LRN-1 | PRD: Live | Failing: TC-LRN-02 (TPF-6) |
| ACC-3 | PRD: Live | Failing: TC-ACC-12 (FLOW-14) |
| BLD-2 | PRD: Live | Failing: TC-BLD-06 (TPF-8) |
| BLD-9 | PRD: Live | Failing: TC-ADM-12 (FLOW-20) |
| MED-2 | PRD: Live | Failing: TC-NTF-07 (FLOW-1); TC-NTF-08 (FLOW-1) |
| LIVE-1 | PRD: Live | Failing: TC-LIVE-04 (API-18) |
| LIVE-2 | PRD: Live | Failing: TC-LIVE-05 (FLOW-6) |
| ADM-5 | PRD: Live | Failing: TC-ADM-12 (FLOW-20); TC-NTF-06 (NTF-5 partial, FLOW-20) |
<!-- /rtm:mismatches -->

## 8. Not done, with no roadmap item

Requirements that aren't done, or that a case contradicts, whose Work cell names no roadmap item, issue or pull request. Generated:

<!-- rtm:no-work -->
| Requirement | Status | Verified |
|---|---|---|
| LRN-1 | PRD: Live | Failing: TC-LRN-02 (TPF-6) |
| BLD-2 | PRD: Live | Failing: TC-BLD-06 (TPF-8) |
| ADM-3 | PRD: Partial | Failing: TC-ADM-09 (TPF-5) |
| PERF-8 | TRD: Not measured | No case |
| AVL-4 | TRD: Not measured in production; rollbacks with the deploy script took 17 to 55 s on a local copy of the shared server on 2026-12-17 | No case |
| CAP-2 | TRD: Partial | No case |
<!-- /rtm:no-work -->

---

## 9. Findings

| ID | Severity | Finding | Where |
|---|---|---|---|
| RTF-1 | Medium | **Known work with no roadmap item.** Section 8 lists the rows whose Work cell names no item at all, including TPF-5 (ADM-3). These rows have other work, so section 8 doesn't show them, but one of their findings has no item: TPF-1 (BLD-1; merged in PR #60), TPF-2 (BLD-7), API-18 (LIVE-1), Lighthouse CI (PERF-1), and the Data Schema's decisions D-11 (prices in cents, one store currency; SHOP-1) and D-12 (device progress copied at sign-up and offered at sign-in; LRN-1) | Roadmap |
| RTF-2 | Low | **The TRD's status for DEP-2 is out of date.** It says Planned, but every service has a `uv.lock`, the images install from it, and Dependabot updates it (PR #16, ADR-0022). The roadmap already says so (section 4) | [TRD](TRD.md) section 11 |
| RTF-3 | Low | **The TRD's status for AVL-2 is out of date.** It says "Not met: nothing is backed up", but `scripts/backup/techlearn-backup.sh` makes encrypted nightly backups on the server. Copies off the server are still missing, so "Partial" fits | [TRD](TRD.md) section 4 |
| RTF-4 | Low | **Three TRD measurements have no roadmap item** (the TRD rows of section 8): the search load test with 10,000 tutorials (PERF-5, CAP-2), video processing times (PERF-8), and a timed rollback (AVL-4). The Test Strategy describes the first two (section 4.6) | Roadmap |

## 10. Follow-ups for other documents

| Document | Change | Owner |
|---|---|---|
| [TRD](TRD.md) | DEP-2 → Met (RTF-2); AVL-2 → Partial (RTF-3) | The TAD session (owner of the PRD and TRD) |
| [PRD](PRD.md) | Review each row of section 7 | Same |
| Roadmap | P1-24 runs `scripts/docs/rtm.py --check` with the documentation checks; P1-5 takes TH-61 (TPF-4, TAD RISK-38), the roadmap's RC-9 | Done in this change |
| Roadmap | Place the work of RTF-1 and RTF-4 | At the next monthly review |
| [Test plan](testing/README.md) | Section 6 points here for the verification status; its PRD status column is replaced by this matrix | Done in this change |
| [Contribution Guide](CONTRIBUTING.md) section 9 | A row for this matrix | Done in this change |

## 11. Defaults chosen while writing

| ID | Default | Why |
|---|---|---|
| RTD-1 | The Design column cites sections ("TAD 10.6") rather than linking each one; section 3.3 links every document once | Rows stay readable in a text editor; anchors change more often than section numbers |
| RTD-2 | Built in names stable things: pages, API operations without `/api/v1`, topics and block types. Files are named only where nothing else fits, and never with line numbers | They change less often than file paths and match the API specification |
| RTD-3 | Rows group by the PRD's and TRD's sections, in their order | A reader coming from either document finds the row where they expect it |
| RTD-4 | "Verified" takes a test on `main` to pass, because CI keeps `main` green. The script doesn't read CI results or GitHub | It must run offline, in a second, with nothing installed; main is red only briefly, and the `main-red` report (P1-24) says when |
| RTD-5 | Manual cases count as "By hand" with no date; their results stay in the release-test issues | The test plan records manual results there (TP-2); copying them here would go stale |
| RTD-6 | A test counts for a case when the case ID is on a line that doesn't skip it (`.skip(`, `.fixme(`, `mark.skip`, `mark.xfail`) | Simple to check, and matches the test plan's rule that test titles start with the case ID |
| RTD-7 | Metrics (`M-1` to `M-10`) may appear in *Proves* but get no rows | They are goals, not requirements; PRD section 3 and roadmap P4-5 track them |
| RTD-8 | A TRD status is copied up to its first colon or bracket ("Not measured: nothing monitors the site" → "Not measured") | Keeps the column short; the TRD has the rest |
| RTD-9 | "Initial build" without a link for what was in the first commit (2026-12-15); PR numbers where a later pull request built it (#1, #14, #16, #22) | Decision RT-4: nearly all features predate pull requests |
| RTD-10 | Section 8 checks only whether the Work cell names an item; it doesn't check that the item really covers the requirement | That needs judgement; section 9 records the known cases |

## 12. Coverage of the index's requirements

The documentation index asks for:

| The index asks for | Where |
|---|---|
| Requirement ID | The ID column of sections 5 and 6, one row for each of the PRD's and TRD's requirements |
| TAD section | The Design column: TAD sections and ADRs, and the other design documents |
| Endpoint / topic / block type | The Built in column (section 3.4) |
| Issue or PR | The Work column: roadmap items now, their issues and closing PRs as they are created (RT-4) |
| Test cases | The Cases column, generated from the case files |
| Status | The PRD and TRD columns (the document's status) and Verified (what the cases show), RT-3 |
| Shows that nothing has been missed | Sections 7 and 8, and the script's refusal to run when a requirement has no row |
