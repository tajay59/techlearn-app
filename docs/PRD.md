# TechLearn: Product Requirements Document

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials, with a shop for the parts they use |
| **Product owner** | tajay59 |
| **Document status** | Draft 5, 2026-12-17: statuses checked against the code while writing the test cases. BLD-1, BLD-7, LRN-5, ACC-6, PUB-7, NTF-1, NTF-2, NTF-3, NTF-6, SHOP-4 and ADM-3 are Partial, not Live; notes corrected for LRN-6, MED-4 and PLT-2. Draft 4 (2026-12-16) brought PUB-4 and ACC-8 in line with the fixes released that day. Draft 3 (2026-12-15) added series tutorials (section 6.5) and the product owner's answers to the open questions. Only the store's payment, currency and taxes are still open (Q-3) |
| **Product status** | Live at https://tutorials.yanacreations.com since 2026-12-15 |
| **Release cadence** | Every merge to `main` produces tested images. A release is a version tag with release notes in [CHANGELOG.md](../CHANGELOG.md), and production is updated by hand when a release is ready |
| **Related** | [EngSpec v2](../TechLearn_EngSpec_v2_final.md) (original design) · Documentation index · Deployment |

This document says *what* TechLearn does and *why*, for each kind of user. How it is built belongs in the TAD and the TRD. Every requirement has a stable ID (`READ-3`, `PUB-4`, …), a priority and a status; test cases and the traceability matrix refer to those IDs.

| Priority | Meaning |
|---|---|
| **Must** | The product doesn't do its job without it |
| **Should** | Important; its absence hurts, but there is a workaround |
| **Could** | Worth doing when there is room |

| Status | Meaning |
|---|---|
| **Live** | In production today |
| **Partial** | In production with a gap; the gap is stated |
| **Planned** | Not built yet |

---

## 1. Objective

Make it easy to learn electronics, IoT and software engineering by building real things. TechLearn publishes free, hands-on tutorials that mix explanation with live sensor data, simulations, code and quizzes, and it links each tutorial to the parts needed to follow it. A project too big for one tutorial becomes a series of tutorials that readers follow one after another. Authors build those tutorials visually, without writing code, and every tutorial is reviewed before readers see it.

## 2. Background and strategic fit

**The problem.** Learners who want to build hardware projects piece things together from blog posts, videos, datasheets and forum threads. Few resources show live data from a real device next to the explanation, check understanding along the way, or say exactly which parts to buy. On the other side, people who teach this material have no tool that lets them build that kind of page without writing code, or that keeps quality up through a review step.

**What TechLearn does about it.** One platform where:
- **Readers** follow tutorials that combine text, code, diagrams, maths, video, simulations, live MQTT telemetry and quizzes. Bigger projects come as a **series**: a project page and several tutorials, released one at a time. Reading is free and needs no account.
- **Authors** (our team and invited instructors) build those tutorials in a drag-and-drop builder, and editors review them before an admin publishes.
- **The shop** lists the microcontrollers, sensors, boards, cables and tools the tutorials use, at cost, and points from each part to the tutorials that use it.

**Strategic fit.** The tutorials are free and are the reason people come. The shop turns that attention into the means to keep the platform going: today it is a catalogue, and later it becomes a store with checkout. Everything is self-hosted, so content, accounts and data stay on our own server.

**What changed since the EngSpec.** The [EngSpec](../TechLearn_EngSpec_v2_final.md) (v2.0) was the design before the build. The product owner made these decisions on 2026-12-15, and they replace the EngSpec where they differ:

| Topic | EngSpec v2 | Decision (2026-12-15) |
|---|---|---|
| Who reads | A single organisation | Public learners, students on courses, and hardware customers |
| Shop | Not in the EngSpec | Catalogue today; a full store (cart, checkout, payment) later, shipping worldwide |
| Courses | Standalone tutorials only | Still no course features: tracks are enough, and instructors share links to tracks, series or tutorials |
| Series | Standalone tutorials only | A project can be split into a series of tutorials with its own series page; each tutorial is reviewed and published on its own (section 6.5) |
| Who writes | Authors | Our team and invited outside instructors; all their work goes through review |
| Price | Not stated | Reading is always free; an account is needed only for polls, saved quiz scores and saved progress |
| Publishing | A published tutorial must be unpublished before it can change | Full review for first publication; editors and admins can push later fixes live without another review |
| Styling | Global theme only; no per-block colour or font overrides (AC-10) | Per-block styling is a feature; the theme sets the defaults |
| Polls | Login required to take part | Kept; in addition, votes are counted, and the author chooses for each poll who sees the results |
| Roles | Admin, author, editor, viewer / student | One reader role, `viewer`; the `student` role is removed |
| Search engines | Not stated | Public pages are delivered fully built by the server, so search engines and link previews read the whole page |
| Licence | Not stated | Text and images under CC BY-NC-SA 4.0, code under MIT; invited instructors keep copyright and license their tutorials to TechLearn |
| Notifications | In-app only, no e-mail | Workflow notifications stay in-app; e-mail is used only for account events (sign-up code, password reset, welcome, invitation) |

---

## 3. Success metrics

Year one runs from 2026-12-15 to 2027-12-15. The product owner confirmed these targets on 2026-12-15.

| ID | Goal | Metric | Target (year one) | Measurable today? |
|---|---|---|---|---|
| M-1 | A growing library | Published tutorials | 50 | Yes |
| M-2 | Reviews don't stall | Median time from first submission to publication | ≤ 7 days | Partly: needs the date of each status change |
| M-3 | Authors don't need code | Share of block settings an author can change in the builder | ≥ 90% (EngSpec goal) | By review |
| M-4 | People read | Unique readers per month, with or without an account | 1,000 by month 12 | No: anonymous reading isn't counted yet (ADM-6, the first of the year-one additions) |
| M-5 | People sign up | Registered learner accounts | 500 | Yes |
| M-6 | Readers finish | Share of tutorials started by signed-in learners that reach completion | ≥ 40% | Yes |
| M-7 | Readers come back | Share of signed-in learners active again within 30 days | ≥ 30% | Yes |
| M-8 | Readers check their understanding | Share of signed-in learners who submit a quiz they reach | ≥ 50% | Yes |
| M-9 | Tutorials lead to parts | Share of readers of a tutorial with listed parts who open one of those parts in the shop | ≥ 5% | No: needs SHOP-3 and SHOP-5 |
| M-10 | Readers finish projects | Share of signed-in learners who start a series and finish every published tutorial in it | ≥ 25% | No: series don't exist yet; needs SER-16 |

Speed and availability targets (page load, search time, live-data delay, uptime) are in the [TRD](TRD.md).

---

## 4. Users

| User | Who they are | What they need from TechLearn |
|---|---|---|
| **Public learner** | Hobbyists, makers and self-taught engineers who arrive from a search engine or a shared link | Find a good tutorial quickly, follow it on any device without signing up, and know which parts to get |
| **Student on a course** | A learner whose instructor points them at a track, series or tutorial | Follow the assigned tutorials, have their progress saved, and check their understanding with quizzes |
| **Hardware customer** | Someone who has bought, or will buy, parts and kits | Tutorials that use exactly those parts; a clear list of what to buy, for one tutorial or a whole project |
| **Author** | Our team, plus outside instructors whom an admin invites | Build rich tutorials without code, save safely, get feedback and see the tutorial published |
| **Editor** | A trusted reviewer | Review submissions, send them back with feedback or approve them, and fix published tutorials quickly |
| **Admin** | Runs the platform | Publish, manage people and roles, set the look of the site, connect MQTT brokers, run the shop catalogue, and see how tutorials are used |

Account roles today are `student` (everyone who signs up), `viewer`, `author`, `editor` and `admin`; `student` and `viewer` give the same access. The product owner decided on 2026-12-15 to keep one reader role, `viewer`, and to remove `student` (ACC-9).

---

## 5. Assumptions

- Readers come mainly from search engines and shared links, so pages must be findable and must preview well when shared (READ-6).
- Most readers never create an account. Everything except quizzes, polls and saved progress works without one.
- One organisation runs TechLearn. There is no need for several independent sites on one installation.
- The author team is small. Invited instructors are few, and every tutorial they write is reviewed.
- Readers often arrive in the middle of a series, from a search engine or a shared link. Each tutorial in a series must make sense on its own page and point back to the ones before it.
- Readers use phones as often as computers.
- Live-data tutorials depend on MQTT brokers that an admin has connected and that keep running.

---

## 6. Requirements

### 6.1 Reading and discovery

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| READ-1 | reader | read any published tutorial without an account | Must | Live | |
| READ-2 | reader | see a home page with featured tutorials, banners and the tracks | Must | Live | |
| READ-3 | reader | browse tutorials by track, and see each one's difficulty and tags | Must | Live | |
| READ-4 | reader | search titles, descriptions, tags and the text inside tutorials, and filter by category, tag and difficulty | Must | Partial | Only some blocks are searched (hero, headings, paragraphs, code, quizzes, timelines). Text in callouts, notes, tables, tabs, accordions and other blocks is not. On `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60)), not yet deployed: carousels, flashcards, image hotspots, comparison tables, annotated code and quiz options are searched too |
| READ-5 | reader on a phone | read a tutorial that rearranges into one column on a small screen | Must | Live | |
| READ-6 | reader arriving from a search engine or a shared link | find TechLearn tutorials in search results, and see a title, summary and image when a link is shared | Must | Partial | Decision of 2026-12-15: public pages (home, tracks, series, tutorials, shop) are delivered fully built by the server, with a description, a preview image and a sitemap. Today pages set their browser title only and are built in the browser, which link previews and some search engines don't read |

### 6.2 Learning and progress

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| LRN-1 | reader without an account | have my place in a tutorial remembered on this device | Must | Live | Lost if the browser's data is cleared |
| LRN-2 | signed-in learner | have my progress saved to my account and resume where I left off on any device | Must | Live | |
| LRN-3 | signed-in learner | see the tutorials I have started and finished, and resume one from my profile | Should | Live | |
| LRN-4 | reader | answer quizzes and see my result, and have the score saved when I'm signed in | Must | Live | Until 2026-12-21 only signed-in learners could answer |
| LRN-5 | reader without an account | answer a quiz and be told that signing in saves the score; see "Log in to participate" on a poll, not an error | Must | Partial | Quizzes do. Polls don't ask anyone to sign in: anyone can vote (LRN-6) |
| LRN-6 | signed-in learner | vote in a poll and, where the author allows it, see how everyone voted | Should | Partial | A vote isn't saved anywhere, not even in the reader's browser: it is gone when the page reloads, the results show only the reader's own choice, and "Vote again" lets anyone vote as often as they like. Decision of 2026-12-15: in each poll's settings, the author chooses whether results are shown to everyone, to voters only, or to nobody |
| LRN-7 | signed-in learner | have my flashcard and step-by-step procedure progress saved | Should | Partial | Saving works, but tutorials that use the flashcard deck block can't be saved at the moment (BLK-1) |

### 6.3 Accounts and access

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| ACC-1 | reader | sign up with my e-mail, confirm it with a one-time code, and become a learner | Must | Live | |
| ACC-2 | admin | turn self sign-up off and on | Should | Live | |
| ACC-3 | user | log in, stay logged in across visits, and log out | Must | Live | |
| ACC-4 | user | reset a forgotten password with a code sent by e-mail | Must | Live | |
| ACC-5 | user | have my account protected from password guessing | Must | Live | Attempts are limited and repeated failures lock the account for a while |
| ACC-6 | user | edit my profile | Should | Partial | The profile page shows reading progress but can't change anything; only an admin can change a user's details |
| ACC-7 | user | delete my account and its data myself | Should | Planned | Only an admin can delete an account today |
| ACC-8 | admin | invite people by e-mail with a role, including outside instructors as authors | Must | Live | Since 2026-12-16 the invitation e-mail has a link, valid for 7 days, where the invited person sets a password. Before, the account had no password and an admin had to step in (TAD RISK-24) |
| ACC-9 | admin | have one reader role, `viewer`, that everyone who signs up gets | Should | Planned | Decision of 2026-12-15. Sign-up gives `student` today; `student` is removed and existing student accounts become viewers |
| ACC-10 | admin or editor | confirm every sign-in with a code from an authenticator app, and have recovery codes in case I lose my phone | Must | Live | Decision of 2026-12-15; editors too, and anyone may turn it on. How it works: [TRD](TRD.md) SEC-9, [ADR-0031](adr/0031-second-factor-for-admins-and-editors.md) |

### 6.4 Authoring

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| BLD-1 | author | create a tutorial with a title, web address, track, difficulty, tags and description | Must | Partial | Title, description and track are set when the tutorial is created, and nothing in the app changes them afterwards. Difficulty, tags and the web address can't be set. The track is typed as free text, not picked from the tracks admins manage (ADM-4). Built on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60)), Live once deployed: a Details panel in the builder; the address can change until the first publication and is fixed from then on; authors change the details only while the tutorial is a draft, editors and admins at any time |
| BLD-2 | author | build the tutorial by dragging blocks onto a page grid, then resizing and reordering them | Must | Live | |
| BLD-3 | author | set up every block through its settings panel, without code | Must | Live | See M-3 |
| BLD-4 | author | style a block (colours, fonts, borders, spacing, text effects), with the site theme as the default | Should | Live | Decision of 2026-12-15 |
| BLD-5 | author | give one tutorial its own theme | Could | Live | |
| BLD-6 | author | undo and redo my changes | Must | Live | |
| BLD-7 | author | have my work saved automatically, save named versions, and get unsaved work back after a crash | Must | Partial | Autosave and crash recovery work. Versions can't be named: the builder never asks for a name |
| BLD-8 | author | see a tutorial's version history, compare two versions, and restore one without losing history | Must | Live | |
| BLD-9 | author | be the only person editing a tutorial while I have it open, and see who holds it when someone else does | Must | Live | The builder renews the lock every 5 minutes while it is open; the lock expires 10 minutes after renewals stop, for example when the tab is closed. An admin can release it sooner (ADM-5) |
| BLD-10 | author | preview the tutorial as a reader will see it | Should | Live | |
| BLD-11 | author | be warned about accessibility problems such as poor text contrast | Should | Partial | Contrast is checked; other checks (missing alt text, heading order) are not |
| BLD-12 | author | make blocks react to readers (show, hide or change a block when something happens) without code | Should | Planned | EngSpec §11, "interactivity engine". Year one, second of the additions (decision of 2026-12-15) |

### 6.5 Series

A series is one project split into several tutorials, for example "Build a weather station" in five tutorials. The series has its own page. Each tutorial in it is an ordinary tutorial: it is written, reviewed and published on its own, and readers see its place in the series as "Part 2 of 5". A tutorial is either standalone or in exactly one series. Order is a recommendation: readers can open any published tutorial in a series. Decisions of 2026-12-15; series are a Must for year one.

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| SER-1 | reader | open a series page that shows the project (title, cover image, summary, what I'll build, difficulty, total time, track) and lists its tutorials in order | Must | Planned | Built on branch `feat/series` (the series pull request), Live once merged and deployed: `/series/<address>` with the published version; total time added up from the tutorials' reading times |
| SER-2 | reader | see, on each tutorial in a series, the series name and the tutorial's place in it ("Part 2 of 5"), with links to the previous and next tutorials and to the series page | Must | Planned | Built on branch `feat/series` (the series pull request), Live once merged and deployed: a bar above the tutorial and previous/next links after it |
| SER-3 | reader | open any published tutorial in a series directly, from search, a track or a shared link, and be told which earlier ones I haven't finished | Must | Planned | Order is guidance, not a lock. Without an account, "finished" is what this device remembers (LRN-1). Built on branch `feat/series` (the series pull request), Live once merged and deployed |
| SER-4 | reader | find series in search, in their track and on the home page, shown as series, while each tutorial in a series is still listed on its own too | Must | Planned | Built on branch `feat/series` (the series pull request), Live once merged and deployed: a section on the home page and series above the first page of search results, which a track's link opens. The Learn page doesn't list series yet |
| SER-5 | reader | see the tutorials of a series that aren't published yet listed as "coming soon", without being able to open them | Must | Planned | Shows the title approved with the series page (SER-8), never an unreviewed draft. Built on branch `feat/series` (the series pull request), Live once merged and deployed |
| SER-6 | author | create a series (title, web address, summary, cover image, what readers will build, difficulty, track) and add my tutorials to it in the order I choose, including ones that are still drafts | Must | Planned | Built on branch `feat/series` (the series pull request), Live once merged and deployed: from the Dashboard (New series); the address is fixed once the series is created |
| SER-7 | author | add a tutorial to a series, take it out, or change the order | Must | Planned | A tutorial belongs to one series at most. Built on branch `feat/series` (the series pull request), Live once merged and deployed |
| SER-8 | author | submit my series page for review, so that readers see it, and any later change to it, only after an editor or admin approves | Must | Planned | The series page covers its details and the list and order of its tutorials. Approving it publishes no tutorial. Once approved it can be shown before its first tutorial is published, as an announcement that readers can follow (decision of 2026-12-15). Built on branch `feat/series` (the series pull request), Live once merged and deployed |
| SER-9 | author | have each tutorial in a series reviewed and published on its own, so that a project can be released over several weeks | Must | Planned | The normal workflow (PUB-1 to PUB-5). Built on branch `feat/series` (the series pull request), Live once merged and deployed: nothing in a series changes a tutorial's status |
| SER-10 | editor or admin | review a series page and approve it or send it back, and add another author's tutorial to a series | Must | Planned | Each tutorial keeps its own author. Built on branch `feat/series` (the series pull request), Live once merged and deployed |
| SER-11 | signed-in learner | see how far I am through a series ("2 of 5 done") on the series page and on each of its tutorials, and continue the series from my profile and the home page | Must | Planned | |
| SER-12 | signed-in learner | earn a badge on my profile when I finish every published tutorial in a series | Should | Planned | If a tutorial is added to the series later, the learner keeps the badge; the series shows the new tutorial as new and not done, e.g. "5 of 6 done" (decision of 2026-12-15) |
| SER-13 | signed-in learner | follow a series and be told in the app when a new tutorial in it is published | Should | Planned | In-app only, like other notifications |
| SER-14 | hardware customer | see on the series page all the hardware the whole project needs, combined from each tutorial's list, with a link to each item in the shop | Should | Planned | Builds on SHOP-3 |
| SER-15 | hardware customer | buy one kit with everything a series needs | Could | Planned | Needs the store (SHOP-6) |
| SER-16 | admin | see how each series is used: how many learners start it, how many finish it, and the tutorial where most of them stop | Should | Planned | Needed for M-10; extends ADM-6 |

### 6.6 Blocks

| ID | Requirement | Priority | Status | Notes |
|---|---|---|---|---|
| BLK-1 | Authors can use these blocks, and readers see them: **content** (hero, section heading, heading, paragraph, callout, note, image, video, table, button, download, PDF viewer, carousel); **technical** (code, annotated code, maths, diagrams, serial monitor, HTML embed); **interactive** (quiz, poll, tabs, accordion, timeline, flashcard deck, step-by-step procedure, image hotspot, comparison table); **live data** (MQTT chart, value, gauge, sensor feed); **simulations** (electronics, physics, embedded, signal, weather, control; embedded from other sites) | Must | Partial | Tutorials that use the carousel, flashcard deck, image hotspot, comparison table or annotated code block are rejected when saved. Fixed on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60)); Live once deployed |
| BLK-2 | A 3D model viewer block and an interactive map block | Should | Planned | Year one, third of the additions (decision of 2026-12-15) |
| BLK-3 | The other new blocks proposed in [PLANNED_COMPONENTS.md](../frontend/src/components/builder/panels/PLANNED_COMPONENTS.md) | Could | Planned | |

### 6.7 Media

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| MED-1 | author | upload images that are optimised for the web automatically | Must | Live | |
| MED-2 | author | upload a video, have it converted for web playback in the background, be told when it is ready or has failed, and retry a failure | Must | Live | |
| MED-3 | admin | set the largest video file authors may upload | Must | Partial | The setting can be saved on the admin Settings page but isn't applied; uploads are checked against a server setting instead (500 MB by default) |
| MED-4 | author | embed a YouTube or Vimeo video | Must | Live | Only embed addresses play (`youtube.com/embed/…`, `player.vimeo.com/…`), as the field's hint says; an ordinary watch link or a `youtu.be` link shows the video site's error instead. The video frame takes any address and isn't sandboxed (PLT-2, TAD RISK-38). On `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60)), not yet deployed: watch, share and Vimeo page links work, only YouTube and Vimeo are framed, and the frame is sandboxed |
| MED-5 | author | add PDFs and files for readers to download | Should | Live | |
| MED-6 | author or admin | manage uploads in a library: tag, search, see where each file is used, move to trash, restore, delete for good | Should | Live | |

### 6.8 Review and publishing

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| PUB-1 | author | submit my tutorial for review, and get it back with requested changes if it isn't ready | Must | Live | |
| PUB-2 | editor or admin | review a submitted tutorial, then approve it or send it back | Must | Live | |
| PUB-3 | admin | publish an approved tutorial, unpublish a published one, and archive any tutorial | Must | Live | Only admins can publish, unpublish or archive |
| PUB-4 | reader | never see a tutorial, or a change, that hasn't been through review or been pushed live by an editor or admin | Must | Partial | Since 2026-12-16, readers and search get only the version an editor approved or pushed live, even if the author saved again during review ([ADR-0009](adr/0009-publish-the-reviewed-version.md)). The gap: a published tutorial's title, description, tags and theme still change as soon as they are edited (TAD RISK-6, question TQ-4). With PR #60, merged and not yet deployed, only editors and admins can make such a change after submission, so nothing an author does reaches readers without review |
| PUB-5 | editor or admin | push fixes to a published tutorial live without sending it through review again | Must | Live | Decision of 2026-12-15 |
| PUB-6 | author | edit only my own tutorials, while editors and admins can edit any | Must | Live | |
| PUB-7 | admin | see a record of who did what in the workflow | Should | Partial | Each tutorial keeps who last did each step, but not earlier rounds. The admin audit page lists notifications instead, which don't say who acted and leave out requesting changes, archiving and pushing live. An audit log is decided ([Data Schema](DATA_SCHEMA.md) DATA-11, D-3) |

### 6.9 Notifications

| ID | As a… | I want to be told, in the app and as it happens, when… | Priority | Status | Notes |
|---|---|---|---|---|---|
| NTF-1 | editor or admin | a tutorial is submitted for review | Must | Partial | The notification is stored, but nobody sees it: the bell that shows notifications is switched off (the header is commented out in `App.vue`). The same applies to NTF-2, NTF-3 and NTF-6 |
| NTF-2 | admin | an editor approves a tutorial | Must | Partial | Stored but not shown (NTF-1) |
| NTF-3 | author | my tutorial is published or unpublished | Must | Partial | Stored but not shown (NTF-1) |
| NTF-4 | author | changes are requested on my tutorial | Must | Partial | The status changes, but the author isn't notified |
| NTF-5 | author | an admin force-releases my editing lock | Should | Partial | The lock is released, but the author isn't notified |
| NTF-6 | author | my video has finished processing, or has failed | Must | Partial | Stored but not shown (NTF-1) |
| NTF-7 | user | I receive account e-mails: sign-up code, password-reset code, welcome, invitation | Must | Live | The only e-mails TechLearn sends |

### 6.10 Live data (MQTT)

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| LIVE-1 | admin | connect TechLearn to external MQTT brokers and test the connection, with passwords stored encrypted and never shown again | Must | Live | |
| LIVE-2 | author | place a chart, value, gauge or sensor-feed block and pick its broker and topic without code | Must | Live | |
| LIVE-3 | reader | see the latest value as soon as the page opens, then live updates within 2 seconds | Must | Live | Measured as [TRD](TRD.md) PERF-7 |
| LIVE-4 | reader without an account | see live data on public topics | Should | Live | |
| LIVE-5 | admin | see which topics are active and the latest messages, to check that data is arriving | Should | Live | |
| LIVE-6 | admin | have the internal broker relay topics from external brokers | Could | Planned | EngSpec AC-14. TechLearn connects to external brokers directly instead. Kept for later, for example for a broker that limits how many clients may subscribe (decision of 2026-12-15) |

### 6.11 Shop

| ID | As a… | I want to… | Priority | Status | Notes |
|---|---|---|---|---|---|
| SHOP-1 | reader | browse the parts catalogue with prices, stock status, categories and tags, and filter to parts used in tutorials | Must | Live | |
| SHOP-2 | reader | go from a part to the tutorials that use it | Must | Live | |
| SHOP-3 | reader | see, in a tutorial, the parts it needs, with a link to each one in the shop | Should | Planned | The shop promises parts "hot-linked from the tutorials that use them"; tutorials don't link to parts yet |
| SHOP-4 | admin | add, edit and remove products, and see a stock overview | Must | Partial | The stock overview works. Adding, editing or removing a product saves the change, but the request never finishes: after 60 seconds the admin page gets an error (TAD RISK-39). Fixed on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60)); Live once deployed |
| SHOP-5 | admin | see how often parts are viewed and how often readers click through from tutorials | Should | Planned | Needed for M-9 |
| SHOP-6 | reader | put parts in a cart, check out and pay | Could | Planned | Decisions of 2026-12-15: a full store later, shipping worldwide. Orders are shipped by our team from our own stock, shipped directly by suppliers, or collected locally. Payment provider, currency and taxes are open (Q-3) |

### 6.12 Administration

| ID | As an admin, I want to… | Priority | Status | Notes |
|---|---|---|---|---|
| ADM-1 | list people, change their role, deactivate or delete them | Must | Live | |
| ADM-2 | set the site's colours, fonts and font pairings | Must | Live | |
| ADM-3 | set the site name and description and the home-page banners | Must | Partial | Banners work. The site name and description can be saved on the Settings page, but nothing in the app shows them |
| ADM-4 | create, edit and order the tracks | Should | Live | |
| ADM-5 | see every editing lock and force-release one | Must | Live | |
| ADM-6 | see how each tutorial is used: readers, how far they read, completions, time spent | Should | Partial | Counts only signed-in learners; anonymous reading isn't measured. Counting all reading is the first of the year-one additions (decision of 2026-12-15) and is needed for M-4 |

### 6.13 Product qualities

| ID | Requirement | Priority | Status | Notes |
|---|---|---|---|---|
| PLT-1 | Reading is free. No tutorial is behind a paywall, and an account is needed only for polls, saved quiz scores and saved progress | Must | Live | Decision of 2026-12-15 |
| PLT-2 | Content embedded from other sites (HTML embeds, simulations) can't act as TechLearn or reach a reader's account | Must | Partial | Since 2026-12-16, HTML embeds and simulations always run in sandboxed frames, and simulations must come from another site over https ([ADR-0010](adr/0010-sandboxed-iframes-for-simulations-and-embeds.md)). The gap: the video block frames whatever address the author enters, without a sandbox (MED-4), and links in buttons, heroes and images take any address too. A `javascript:` address would run as TechLearn (TAD RISK-38). Details: Security and Threat Model |
| PLT-3 | The site meets WCAG 2.1 AA, so people using keyboards or screen readers can read and take part | Should | Partial | Not yet audited |
| PLT-4 | TechLearn runs on our own server, and readers' data stays there | Must | Live | Cloud storage, a CDN and error reporting are optional extras |
| PLT-5 | Readers can find out what data is kept about them, and get it deleted | Should | Planned | See ACC-7 and the Privacy Policy |
| PLT-6 | Every published tutorial says that its text and images are under CC BY-NC-SA 4.0 and its code is under the MIT licence | Must | Planned | Decision of 2026-12-15 |
| PLT-7 | Invited instructors keep the copyright in their tutorials and grant TechLearn a permanent licence to publish them under PLT-6, edit them (including pushing fixes live) and keep them published after they leave; they accept these terms when they accept their invitation | Must | Planned | Decision of 2026-12-15. The wording belongs in the Terms of Service |

---

## 7. User interaction and design

Screen flows are in the App Flow Document, and the visual direction is in the Design Brief (both planned; see the documentation index). The public pages follow design direction "B · Mainline" ([handoff-home.md](../designpages/handoff-home.md)).

Series (section 6.5) have a first design on branch `feat/series`, made with the Mainline tokens: the series page, the series bar on each tutorial in a series (place in the series, previous and next, unfinished earlier parts), and the series card used on the home page and in search. The Design Brief doesn't describe them yet.

---

## 8. Not doing

| Not doing | Why |
|---|---|
| Paid or premium tutorials | Reading stays free (decision of 2026-12-15); the store is the source of revenue |
| Classes, enrolment, and instructor views of their students' progress | Tracks are enough (decision of 2026-12-15) |
| E-mails about workflow events, and newsletters to readers | Notifications stay in-app (decision of 2026-12-15) |
| Open sign-up for authors | Authors are our team and invited instructors only |
| Several independent organisations on one installation | One organisation runs TechLearn |
| Tutorials split across several pages | A tutorial is one scrolling page (EngSpec §5). A project too big for one page becomes a series (section 6.5) |
| Making readers finish earlier tutorials in a series before they can open the next | Order is guidance (decision of 2026-12-15). A lock would also shut out readers without an account |
| A tutorial in more than one series | One series per tutorial (decision of 2026-12-15) keeps numbering and progress simple |
| AI-assisted authoring (EngSpec §29) in year one | After year one; usage analytics, the interactivity engine and the 3D viewer and map come first (decision of 2026-12-15) |

---

## 9. Questions

### Decided

| Question | Outcome |
|---|---|
| Who are the readers? | Public learners, students on courses, and hardware customers (2026-12-15) |
| What is the shop for? | A catalogue now, a full store later (2026-12-15) |
| Must changes to a published tutorial be reviewed again? | No: editors and admins can push fixes live (2026-12-15) |
| Can authors style individual blocks? | Yes, as built (2026-12-15) |
| Do course students need course features? | No: tracks are enough (2026-12-15) |
| Is reading free? | Always (2026-12-15) |
| What should polls do? | Count votes; the author chooses for each poll whether results are shown to everyone, to voters only, or to nobody (2026-12-15, Q-8) |
| Who writes tutorials? | Our team and invited outside instructors (2026-12-15) |
| Should workflow events be e-mailed? | No: in-app only (2026-12-15) |
| Should a project be split into several tutorials? | Yes: series, with their own series page; a Must for year one (2026-12-15) |
| How are series released and read? | Each tutorial is reviewed and published on its own, and unpublished ones show as "coming soon". Readers can open any tutorial and are guided on the order. A tutorial is in one series at most (2026-12-15) |
| Who manages a series? | Its author creates it; an editor or admin approves the series page and every later change to it (2026-12-15) |
| What do series offer learners and hardware customers? | Progress through the series, a badge when it is finished, following for new tutorials, a hardware list for the whole project, and later a kit in the store (2026-12-15) |
| Q-1: Are the success-metric targets right? | Yes, all of M-1 to M-10 as proposed (2026-12-15) |
| Q-2: Is the `viewer` role needed alongside `student`? | Keep `viewer` as the one reader role and remove `student` (2026-12-15, ACC-9) |
| Q-3 (in part): Where will the store ship, and who fulfils orders? | Worldwide. Our team ships from our own stock, suppliers ship some items directly, and customers can collect locally (2026-12-15, SHOP-6) |
| Q-4: Is the internal broker relay (LIVE-6) still needed? | Not now; kept as a Could (2026-12-15) |
| Q-5: How important are search engines? | Very: public pages are delivered fully built by the server (2026-12-15, READ-6 raised to Must) |
| Q-6: Licence and ownership of tutorials? | Text and images CC BY-NC-SA 4.0, code MIT (PLT-6); invited instructors keep copyright and grant TechLearn a permanent licence (PLT-7) (2026-12-15) |
| Q-7: Which later features in year one, and in what order? | 1. usage analytics (ADM-6), 2. interactivity engine (BLD-12), 3. 3D viewer and map (BLK-2). AI-assisted authoring after year one (2026-12-15) |
| Q-9: Can a series page appear before its first tutorial is published? | Yes, as an announcement readers can follow (2026-12-15, SER-8) |
| Q-10: What happens to a finished series when a tutorial is added? | The learner keeps the badge; the new tutorial shows as new and not done (2026-12-15, SER-12) |

### Open

| ID | Question | Owner |
|---|---|---|
| Q-3 | For the future store, which ships worldwide: which payment provider, which main currency, and how are sales taxes and import duties handled? | Product owner |
