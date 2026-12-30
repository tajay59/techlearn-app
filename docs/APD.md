# TechLearn: App Flow Document

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-16. Records the product owner's decisions of 2026-12-16 (section 10). No questions remain open |
| **Describes** | The web app (SPA) on `main` at `07cb12e` (2026-12-16, PR #16). Written from the code in `frontend/src/` (pages, components, stores, router) and checked against the services it calls. Not walked through in a browser: findings marked "probable" were found by reading the code only |
| **Related** | [PRD](PRD.md) · [TRD](TRD.md) · TAD · [Data Schema](DATA_SCHEMA.md) · [API and Event Specification](api/README.md) · [CLAUDE.md](../CLAUDE.md) · Documentation index #6 |

This document shows what happens when someone clicks, and which page comes next. It maps every page of the web app, who can open it, how people move between pages, and the main journeys from start to finish, including where they fail. It is for designers, frontend developers, QA and the product owner, as one shared map of screens, navigation and decision points.

Each journey is drawn **as built**. Where a decision of 2026-12-16 changes a flow, the change is listed under the journey as **decided** (section 10). A pull request that adds a page, changes a route guard or changes where a button leads updates this document in the same pull request.

## Contents

1. [Reading this document](#1-reading-this-document)
2. [Roles](#2-roles)
3. [Site map](#3-site-map)
4. [Navigation](#4-navigation)
5. [Journeys](#5-journeys)
6. [Screens](#6-screens)
7. [States every screen shares](#7-states-every-screen-shares)
8. [Guards](#8-guards)
9. [Findings](#9-findings)
10. [Decisions and defaults](#10-decisions-and-defaults)
11. [Coverage of the index's requirements](#11-coverage-of-the-indexs-requirements)

## 1. Reading this document

- **Diagrams** are Mermaid flowcharts, which GitHub draws. Rectangles are screens or steps, diamonds are decisions or server answers, and labels on arrows are what the person does or what the server answered.
- Steps with a **red border** fail or mislead today (the finding is named). Steps with a **dashed border** are decided but not built.
- **Paths** are the browser's address, such as `/tutorial/esp32-temperature-logger`. `:slug` and `:id` stand for a value. API calls are written as `POST /auth/register/pre`; they are all under `/api/v1` and described in the [API specification](api/README.md).
- **Toast** means the short message that appears in a corner and goes away by itself.
- Findings are numbered `FLOW-n` (section 9) and decisions `F-n` (section 10). `DATA-n` and `D-n` refer to the [Data Schema](DATA_SCHEMA.md), `API-n` to the [API specification](api/README.md), and requirement IDs such as `PUB-2` to the [PRD](PRD.md).

## 2. Roles

| Role | Who | In the app |
|---|---|---|
| Anonymous | Anyone without an account, most readers | Reads published tutorials, searches, browses the shop. Progress is kept on the device |
| Learner (`viewer`) | Someone who signed up, or was invited as a reader | As anonymous, plus polls, saved quiz scores and saved progress |
| Author | Writes tutorials, often an invited instructor | Creates and edits their own tutorials, submits them for review |
| Editor | Reviews content | Edits any tutorial, approves or sends back, pushes fixes live, manages files and tracks |
| Admin | Runs the platform | Everything: publishing, people, settings, theme, brokers, shop, analytics |

**Who can open each page** (from the route guards, section 8):

| Page | Path | Anonymous | Learner | Author | Editor | Admin |
|---|---|:-:|:-:|:-:|:-:|:-:|
| Home | `/` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Learn | `/learn` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Search ("Reference") | `/search` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Shop | `/shop` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Tutorial | `/tutorial/:slug` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Terms of Use, Privacy Policy | `/terms`, `/privacy` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Log in, Register, Forgot password, Reset password | `/login`, `/register`, `/forgot-password`, `/reset-password` | ✓ | ✓ | ✓ | ✓ | ✓ |
| Accept invitation | `/accept-invite?token=…` | ✓ (with a valid link) | | | | |
| Profile | `/profile` | | ✓ | ✓ | ✓ | ✓ |
| Dashboard | `/dashboard` | | | ✓ | ✓ | ✓ |
| Builder | `/builder/:id`, `/builder/new` | | | ✓ (own tutorials) | ✓ | ✓ |
| Review | `/review/:id` | | | | ✓ | ✓ |
| Admin: Tutorials, Asset library | `/admin/tutorials`, `/admin/assets` | | | | ✓ | ✓ |
| Admin: Overview, Analytics, Products, Users, Audit log, MQTT brokers, Theme, Settings | `/admin`, `/admin/…` | | | | | ✓ |

## 3. Site map

The pages come from `frontend/src/pages/` (file-based routes): 28 pages. #83 added the series page and the series editor (5.10); P1-10 added the Terms of Use and the Privacy Policy (6.17).

```mermaid
flowchart LR
  subgraph PUB["Public: site header on Home, Learn and Shop"]
    home["/ Home"]
    learn["/learn Learn"]
    search["/search Search"]
    shop["/shop Shop"]
    tut["/tutorial/:slug Tutorial"]
    ser["/series/:slug Series"]
  end
  subgraph ACC["Account: full-screen, no header"]
    login["/login"]
    register["/register"]
    forgot["/forgot-password"]
    reset["/reset-password"]
    invite["/accept-invite"]
  end
  subgraph SIGNED["Signed in"]
    profile["/profile Profile"]
    dash["/dashboard Dashboard"]
    builder["/builder/:id Builder"]
    review["/review/:id Review"]
    sered["/series/edit/:id Series editor"]
  end
  subgraph ADM["Admin: sidebar layout"]
    aover["/admin Overview"]
    aana["/admin/analytics"]
    atut["/admin/tutorials Tutorials, Tracks, Locks"]
    aass["/admin/assets Asset library"]
    aprod["/admin/products"]
    ausers["/admin/users"]
    aaudit["/admin/audit"]
    amqtt["/admin/mqtt MQTT brokers"]
    atheme["/admin/theme"]
    aset["/admin/settings"]
  end
  home --> learn & search & shop & tut
  learn --> tut
  search --> tut
  shop --> tut
  home & search --> ser
  ser --> tut
  tut -->|"series bar"| ser
  dash --> sered
  sered -->|"preview"| ser
  tut -->|"Edit (authors and up)"| builder
  tut -->|"quiz: Sign in to save your score"| login
  login --> register & forgot
  forgot --> reset --> login
  dash --> builder & review & tut
  atut --> builder & review & tut
```

An unknown address shows the "Page not found" page (F-3).

## 4. Navigation

### 4.1 As built

| Where | What it offers |
|---|---|
| **Site header** (`SiteNav`), on Home, Learn and Shop only | Logo → Home; Home, Learn, Shop, Reference (→ Search); "Changelog" (greyed out, goes nowhere); a search box (also `Ctrl`/`⌘`+`K`) that opens Search with the words typed. Signed out: Log in, Register. Signed in: **Admin** (shown to editors and admins), **Dashboard** (shown to every role), Log out (→ `/login`) |
| **Other public pages** | Their own top bar: Search links to Home; a tutorial links back to Learn and shows **Edit** to authors, editors and admins |
| **Account pages** | No header (`App.vue` hides it); links between Log in, Register and Forgot password, and the logo to Home |
| **Dashboard, Profile** | A small top bar: Home, and Admin for admins on the Dashboard |
| **Builder** | Its own toolbar (section 6.13); "Back to Dashboard" from the locked screen |
| **Review** | Back to Admin › Tutorials |
| **Admin sidebar** (`AdminLayout`), on every `/admin` page | Overview, Analytics · Tutorials, Asset library, Products · Users, Audit log · MQTT brokers, Theme, Settings · Log out. Every item is shown to editors too |
| **Footers** of Home and Learn | Builder (authors and up), MQTT bridges, Assets, Theme, Admin (admins); the same words greyed out for others |

Where it fails (FLOW-4):

- An editor's **Admin** goes to `/admin`, which is admin-only, so the editor lands on Home without a word. In the admin sidebar, 8 of the 10 items do the same to an editor. Editors reach their two admin pages (Tutorials, Asset library) only by typing the address.
- A learner's **Dashboard** is author-only, so the learner lands on Home without a word.
- Nothing links to **Profile**, the only page that shows a learner's progress.
- The **header with the notification bell** (`AppHeader`) is commented out of `App.vue`, so no notifications appear anywhere (FLOW-1).

### 4.2 Decided (F-1, F-2)

One site header on every page except the account pages, with links by role:

| Role | Header links (besides Home, Learn, Shop, Reference and search) |
|---|---|
| Anonymous | Log in, Register |
| Learner | **My learning** (`/profile`: progress and account) · bell · account menu |
| Author | **Dashboard** · bell · account menu |
| Editor | **Dashboard**, **Review** (the admin area, showing only Tutorials and Asset library) · bell · account menu |
| Admin | **Dashboard**, **Admin** · bell · account menu |

- The **account menu** holds Profile and Log out, for every signed-in role.
- The **bell** (F-1) shows the unread count. It opens the list of notifications; each one links to its tutorial: the builder for its author, the review page for editors and admins. It reconnects after the connection drops (API-25).
- The admin sidebar shows each role only the sections it may open.

## 5. Journeys

### 5.1 Sign up

```mermaid
flowchart TD
  start(["Register: site header or Log in page"]) --> details["/register, step 1: username, e-mail, password"]
  details -->|"Create account"| pre{"POST /auth/register/pre"}
  pre -->|"403"| closed["Toast: Registration is currently closed"]
  pre -->|"409"| taken["Toast: Email or username already taken"]
  pre -->|"202"| code["Step 2: eight boxes for the code, 5-minute countdown"]
  code -->|"8th digit typed or code pasted"| verify{"POST /auth/register/verify"}
  verify -->|"wrong or expired"| wrong["Toast; boxes cleared"] --> code
  code -->|"Resend (after 60 s)"| pre
  verify -->|"201: signed in as viewer"| done["Step 3: Account created"]
  done -->|"Go to dashboard"| home["/ Home (FLOW-19)"]
  done -.-> copy["Copy this device's reading progress into the account (D-12)"]
  class home broken
  class copy planned
  classDef broken stroke:#c62828,stroke-width:3px
  classDef planned stroke-dasharray:5 5
```

- The browser asks for at least 8 characters, an uppercase letter and a symbol; the server checks only 8 to 72 (FLOW-13).
- The e-mailed code has 8 digits and is valid for 5 minutes, with 10 tries. Kong allows 5 sign-up starts a minute per client IP.
- An admin can turn sign-up off (Settings). The Register links stay, and the form answers "Registration is currently closed".

**Decided:** Data Schema D-12: at this point the reading progress kept on the device is copied into the new account. Not built: today, progress joins the account one tutorial at a time, when that tutorial is opened while signed in.

### 5.2 Sign in, sign out, password reset, invitation

```mermaid
flowchart TD
  any(["Any page"]) -->|"Log in, or a page that needs an account"| login["/login (?redirect=page)"]
  login -->|"Log in"| post{"POST /auth/login"}
  post -->|"200"| back["The redirect page, or Home"]
  post -->|"200, second step: code"| code["Enter your code (or a recovery code)"]
  code -->|"POST /auth/login/code"| back
  post -->|"200, second step: setup (admin or editor without an app)"| setup["Set up two-step sign-in: QR code, key, first code"]
  setup -->|"POST /auth/login/setup"| codes["Save your recovery codes"] --> back
  code -->|"Back, or the sign-in ended"| login
  post -->|"any failure"| invalid["Toast: Invalid email or password (FLOW-12)"]
  login -->|"Forgot password?"| forgot["/forgot-password: e-mail"]
  forgot -->|"Send (looks sent unless rate-limited)"| reset["/reset-password?email=… step 1: code"]
  reset -->|"POST /auth/verify-otp"| newpw["Step 2: new password"]
  newpw -->|"POST /auth/reset-password"| ok["Step 3: Password changed"] --> login
  mail(["Invitation e-mail"]) --> inv["/accept-invite?token=…"]
  inv -->|"link invalid or expired"| invbad["Ask an administrator for a new one; Log in link"]
  inv -->|"name and password; POST /auth/invite/accept"| invok{"Role?"}
  invok -->|"editor or admin: set up two-step sign-in first"| setup
  invok -->|"viewer"| learn["/learn"]
  invok -->|"author, editor or admin"| dash["/dashboard"]
  class invalid broken
  classDef broken stroke:#c62828,stroke-width:3px
```

- **Staying signed in.** The first navigation after the app loads asks for a new access token with the refresh cookie, so a returning person is signed in without seeing the Log in page. A page that needs an account sends a signed-out person to `/login?redirect=…`, and back there after signing in.
- **Sign-in failures** all show "Invalid email or password": a wrong password, a locked account (10 failures in 15 minutes), a deactivated account, or no network (FLOW-12). Kong's rate limit says "Too many attempts. Wait N seconds, then try again.", from its `Retry-After`.
- **Password reset** never says whether the address has an account. The page moves on to the code step after 2 seconds whatever happened. The code has 8 digits and is valid for 15 minutes.
- **Two-step sign-in** ([ADR-0031](adr/0031-second-factor-for-admins-and-editors.md)). After a right password, an admin, an editor, or anyone who turned it on gets a code step on the same page; admins and editors without an app set one up there first. A wrong code is said under the field and the field keeps the focus. "Use a recovery code instead" switches the field. When the step is over (5 minutes, or 5 wrong codes), the form asks for the password again with the reason. The profile has a "Two-step sign-in" part (turn on, another app, new recovery codes, turn off where the role allows it), and Admin › Users a "Two-step" column and "Reset two-step sign-in".
- **Log out** (site header or admin sidebar) signs out on the server and opens `/login`.
- **Session expiry.** When a request gets `401`, the app renews the token once and retries. If renewing fails, it signs out silently: the page stays as it is, and the waiting requests fail (FLOW-14). If the server can't be reached, it stays signed in.
- Opening `/login` while signed in shows the form again.

**Decided:** Data Schema D-12: when someone signs in on a device that holds reading progress, the app asks "Add the reading progress on this device to your account?". Not built.

### 5.3 Anonymous reader: search, read, quiz, log in

```mermaid
flowchart TD
  entry(["Home, Learn, Search, the shop, or a shared link"]) --> search["/search: words, category, difficulty, tags"]
  search -->|"result"| tut["/tutorial/:slug"]
  entry --> tut
  tut -->|"not published or no such tutorial"| learn["Page not found (F-3)"]
  tut --> read["Reading: progress bar; place and percentage kept on this device"]
  read --> quiz["Quiz block: the reader picks answers"]
  quiz -->|"Check answers"| result["Score and explanations shown; nothing saved"]
  quiz -->|"Sign in to save your score"| login["/login?redirect=/tutorial/:slug"]
  login -->|"signed in"| tut2["Back at the tutorial, scrolled to the last block; answers gone (FLOW-18)"]
  tut2 -->|"Check answers"| score["Score shown; result saved to the account"]
  class learn broken
  classDef broken stroke:#c62828,stroke-width:3px
```

- **Progress.** The page saves how far the reader got, the last block and the time spent, to the device every 15 seconds and when leaving; for a signed-in learner also to the account. On the next visit it scrolls back to the last block and says "Resuming at n%". Home offers "Resume" for the most recent tutorial.
- **Live blocks** (MQTT values, gauges, charts) work without an account (5.6).
- **Search** without words shows nothing until a filter is chosen. A search that fails shows "No results", like an empty one.

**Decided:** F-3: a tutorial that doesn't exist or isn't published shows the "Page not found" page, with search and links to Learn and Home.

### 5.4 Author: new tutorial, build, save, submit

```mermaid
flowchart TD
  dash["/dashboard"] -->|"New tutorial: title, description, track"| created{"POST /tutorials"}
  created --> open
  other(["New tutorial on Home, Learn or Admin › Tutorials"]) --> bnew["/builder/new: title and description"]
  bnew -->|"Create"| created2{"POST /tutorials"}
  created2 --> open
  open["/builder/:id opens"] --> idb{"Unsaved work in this browser?"}
  idb -->|"yes"| recover["Recovery dialog (5.7)"] --> lock
  idb -->|"no"| lock{"POST …/lock/acquire"}
  lock -->|"someone else holds it"| locked["Tutorial is locked: by whom, since when; Back to Dashboard"]
  lock -->|"acquired"| edit["Editing: every change kept in this browser; lock renewed every 5 minutes"]
  edit -->|"Save"| save{"PUT …/page-tree"}
  save -->|"200"| saved["Toast: Saved; a new version"] --> edit
  save -->|"fails (lock lost, offline)"| silent["Toast: Not saved, with the server's reason"]
  edit -->|"Submit for review (draft only)"| submit{"POST …/submit"}
  submit -->|"200"| inreview["Status: in review. What was on screen is saved and under review"]
  submit -->|"fails"| sfail["Toast: Submit failed"]
  edit -->|"lock lost"| banner["Red banner: session expired, refresh (FLOW-10)"]
  class inreview,banner broken
  classDef broken stroke:#c62828,stroke-width:3px
```

- **Two ways to create.** The Dashboard's dialog creates the tutorial and opens the builder properly. The "New tutorial" links elsewhere open `/builder/new`, whose dialog creates the tutorial and then opens it in the same way (FLOW-3, fixed in PR #60).
- **The toolbar** shows the status, a save indicator, Undo and Redo, Preview (desktop and mobile), Details, Versions, Assets, Fonts, Save, **Submit for review** (draft) and **Push live** (published). Submit is shown to editors and admins, and Push live to authors, although the server refuses them (FLOW-11).
- **The save indicator** shows "Saving…", "Saved", "Unsaved" while changes are only on this device, and "Save failed: try again" until a save succeeds. Nothing warns of leaving the builder with unsaved changes (FLOW-9).
- **Details** sets the title, web address, track, difficulty, tags and description. Authors change them, and the fonts, only while the tutorial is a draft; editors and admins can at any time, live at once on a published tutorial. The address is fixed from the first publication on.
- **Versions** lists saved versions, compares two, and restores one as a new version.
- **Leaving** releases the lock, also when the tab is closed. There is no warning about unsaved changes; they stay in the browser and come back through recovery (5.7).
- **Edit** on a published tutorial opens the builder for every author, editor and admin. An author who doesn't own the tutorial ends on the Dashboard with "Could not open builder" (FLOW-11).

**Decided:**

- F-6: **Submit saves first.** With unsaved changes, Submit saves them as a new version and submits that version in one step, and says which version number went to review.
- F-7: **Autosave stays in the browser, and becomes visible.** The indicator shows "Unsaved changes" whenever there are any, the builder warns before the author leaves with unsaved changes, and the PRD's BLD-7 says "kept on this device until you save".
- F-5: after changes are requested, the builder shows the editor's reason in a banner until the next submit (5.5).
- Default C-3: buttons appear only for roles the server allows.

### 5.5 Review, publish, notify

```mermaid
flowchart TD
  sub(["Author submits (5.4)"]) --> notifyE["Notification to every editor and admin (not shown: FLOW-1)"]
  notifyE -.-> bell["Bell: '…has been submitted for review' (F-1)"]
  sub --> queue["Editor: Dashboard list, or Admin › Tutorials › In review"]
  queue -->|"Review"| review["/review/:id: the version under review, read-only"]
  review -->|"Approve this version"| approved["Approved; admins notified"]
  review -->|"Request changes"| draft["Back to draft; no reason, author not notified (FLOW-7)"]
  approved -->|"Admin: Publish this version"| published["Published: readers see this version"]
  published --> notifyA["Author notified (not shown: FLOW-1)"]
  published -->|"Admin: Unpublish"| draft2["Back to draft; author notified"]
  published -->|"Editor or admin: Push live from the builder"| live["The saved version replaces the live one"]
  draft -.-> reason["Reason required, author notified, banner in the builder (F-5)"]
  class notifyE,notifyA,draft broken
  class bell,reason planned
  classDef broken stroke:#c62828,stroke-width:3px
  classDef planned stroke-dasharray:5 5
```

- **Who does what** (PRD PUB-1 to PUB-5): the author submits, whatever their role (an admin, once the author's account is deleted); another editor or admin approves or requests changes; only an admin publishes, unpublishes, archives or brings back from the archive; an editor or admin pushes fixes to a published tutorial live.
- **Where the actions are.** Approve and Request changes: the review page, the Dashboard and Admin › Tutorials. Publish: the review page, the Dashboard and Admin › Tutorials. Unpublish, Archive and Delete: the Dashboard (Delete only) and Admin › Tutorials, for admins.
- **Delete** is offered for an archived tutorial only: archive it first. It removes the tutorial for good with everything linked to it, all its versions included, and can't be undone (Data Schema 13.4, D-5). A series is the same.
- **A wrong state** (for example approving a tutorial someone else already sent back) shows the server's message in a toast.

**Decided:**

- F-1: **Notifications appear** in a bell in every signed-in header (4.2).
- F-5: **Request changes needs a reason.** The editor writes what to change, the author is notified, the builder shows the reason until the next submit, and the reason is kept in the tutorial's workflow history.

### 5.6 MQTT: admin adds a broker, author places a block, reader sees live values

```mermaid
flowchart TD
  admin["/admin/mqtt: Add broker"] -->|"name, mqtt:// or mqtts:// URL, username, password, QoS"| savebr{"POST /mqtt/brokers"}
  savebr --> test["Test connection; the page shows connection state, topics seen and the latest messages"]
  test --> active["Active broker: mqtt-svc reads the topics in use"]
  active --> author["Builder: MQTT Value, Gauge, Chart or Sensor feed block"]
  author --> panel["Block settings: Broker ID typed by hand, topic, JSON key"]
  panel --> noid["The broker's ID isn't shown anywhere in the app (FLOW-6)"]
  panel -.-> picker["Pick an active broker by name (F-8)"]
  noid --> reader["Reader opens the tutorial: 'Waiting for data…'"]
  reader -->|"/ws/mqtt"| values["Latest cached value, then each new value; status bar with Reconnect"]
  class noid broken
  class picker planned
  classDef broken stroke:#c62828,stroke-width:3px
  classDef planned stroke-dasharray:5 5
```

- The live connection needs no account (PRD LIVE-4). If a block's broker or topic is wrong, it stays at "Waiting for data…".
- A change to an active broker takes effect only after it is deactivated and reactivated (API-18).

**Decided:** F-8: the block's settings list the active brokers by name and the author picks one. Authors get names and IDs only, not addresses or usernames (which also closes API-7). The admin page shows each broker's ID as well.

### 5.7 Builder crash and recovery

```mermaid
flowchart TD
  edit["Editing in the builder"] -->|"each change"| idb[("This browser's IndexedDB")]
  edit -->|"crash, closed tab, lost power"| gone(["Builder closed without saving"])
  gone -->|"reopen /builder/:id on the same browser"| check{"Unsaved work for this tutorial?"}
  check -->|"no"| server["Load the last saved version"]
  check -->|"yes"| modal["Unsaved local changes found: from n minutes ago"]
  modal -->|"Recover"| local["The local work, marked unsaved"]
  modal -->|"Discard"| server
  server -->|"doesn't load, after Discard"| modal
  local --> lock{"Lock"}
  server --> lock
  lock -->|"acquired"| editing["Editing; Save sends it to the server"]
  lock -->|"held by someone else"| locked["Locked screen; the local work stays in the browser and is offered again next time"]
```

- Discard drops the local work only once the saved version has loaded. If it doesn't load, the dialog says so and stays, with the local work kept.
- Recovery works only on the **same browser** on the same device; another device or a cleared browser loses unsaved work (F-7 keeps this, and says so).
- After the lock is lost (red banner), the banner says to save and then refresh. Saving without the lock fails; refreshing brings the work back through this dialog (FLOW-10).

### 5.8 Shop

```mermaid
flowchart TD
  shop["/shop: parts with price and stock; filters: category, in stock, used in tutorials, bundles, search, sort"] -->|"a tutorial that uses the part"| tut["/tutorial/:slug"]
```

- Home's hardware cards link to `/shop?sku=…`, which scrolls to that part and marks it.
- The page says that nothing can be ordered yet.

**Built 2026-12-20:** F-4: the cart, Checkout and the demo items are gone. The shop is a catalogue until the store (PRD SHOP-6) is designed and built.

### 5.9 Admin tasks

| Task | Where | Flow |
|---|---|---|
| Invite someone | Admin › Users › Invite | Name, e-mail, role → invitation e-mail with a 7-day link (5.2) |
| Change a role | Admin › Users | Pick the role → confirm. Signs the person out everywhere; the new role applies when they sign in again, and the old one stops within 15 minutes |
| Deactivate, delete | Admin › Users | Confirm dialog. Deactivated people can't renew their session. Deleting erases the person's data, progress, notifications and e-mail records; their tutorials and files stay, with their name (Data Schema 13.3) |
| Release a lock | Admin › Overview, or Admin › Tutorials › Locks | Force-release. If the author's builder is still open, it takes the lock back at its next renewal, within 5 minutes, unless someone else took it first (FLOW-20). The author isn't notified (PRD NTF-5) |
| Publish, unpublish, archive, delete | Admin › Tutorials, Dashboard, Review | 5.5 |
| Tracks | Admin › Tutorials › Tracks | Add, edit, delete, order |
| Files | Admin › Asset library | Browse, details, where used, trash and restore, permanent delete; delete a file in use only with "force" |
| Products | Admin › Products | Add, edit, remove, stock overview |
| Site settings | Admin › Settings | Site name and description, sign-up on or off, home-page banners |
| Theme | Admin › Theme | Colours and fonts for the whole site |
| Usage | Admin › Analytics | Readers, completions and time per tutorial (signed-in learners only) |
| History | Admin › Audit log | Who did what, and when, from the audit log (Data Schema 5.18) |

### 5.10 Series (#83)

```mermaid
flowchart TD
  dash["/dashboard: Series, New series"] --> new["/series/edit/new: title, address, summary, what readers build, difficulty, track, cover, parts"]
  new -->|"Save"| ed["/series/edit/:id"]
  ed -->|"Save: refused if someone saved first"| ed
  ed -->|"Submit for review (the series' author, or an admin if the account is deleted)"| rev["in review"]
  rev -->|"Request changes (editors, admins)"| ed
  rev -->|"Approve (editors, admins)"| appr["approved"]
  appr -->|"Publish (admins)"| pub["published: /series/:slug"]
  pub -->|"Push changes live (editors, admins)"| pub
  pub --> part["/tutorial/:slug of a part, with the series bar"]
```

- **Parts.** The editor lists the author's own tutorials (editors and admins see all) to add, with Move up, Move down and Remove. A tutorial already in another series can't be added. An author can't add another author's tutorial; an editor or admin can.
- **Publishing the series doesn't publish its tutorials.** A part that isn't published shows as "Coming soon", without a link; a part that is archived or deleted is left out.
- **Readers** reach a series from Home's series section, the Series results in Search, and the series bar on each published part. The bar at the top says "Part n of m", links to the series, and notes an earlier part not finished yet; the bar at the bottom links to the previous and next parts, and from the last part back to the series.
- **Preview.** The editor shows the latest saved version, the one under review, or what readers see, in the public page's layout.
- No notification is sent when a series is submitted, approved or published.

## 6. Screens

For each screen: who can open it, how people get there, what they can do and where that leads, and its states. States not listed behave as section 7 describes.

#### 6.1 Home `/`
- **Who:** everyone. **Header:** site header.
- **From:** the logo and Home links; after signing in without a redirect; after signing up.
- **Actions:** banner → its link; search → Search; tutorial card → the tutorial; track card → `/search?track=…`, which shows that track's tutorials; hardware card → `/shop?sku=…`, which marks that part; Resume → the last tutorial read (or Search); Write a tutorial (authors and up) → `/builder/new` (FLOW-3).
- **Sections:** banners; the hero, with the library's counts beside it; up to four published series ("Build a project, part by part"; #83); the four newest tutorials ("all" → Learn); the tracks that have tutorials; parts; up to four beginner tutorials from the tracks; an invitation to write. The full, filterable library is the Learn page.
- **States:** loading placeholders; "no tutorials" with a Start a tutorial link for authors; a failed tutorial list says so and offers to try again; another failed section stays empty without a message.

#### 6.2 Learn `/learn`
- **Who:** everyone. **Header:** site header.
- **From:** header; tutorial pages; after accepting an invitation as a learner; the "Page not found" page.
- **Actions:** search → Search; a track → its tutorials; featured tutorial and list → the tutorial; paging. The track and page are kept in the address (`/learn?category=IoT&page=2`), so a list can be shared, reloaded and gone back to.
- **Sections:** search and the tracks, each with its count; one featured tutorial, the first published one among the home banner's slides, on the first page of the whole list only; the list, newest first, 12 to a page.
- **States:** loading placeholders; an empty track, with a link to every tutorial; "The tutorials couldn’t be loaded", with a button to try again.

#### 6.3 Search ("Reference") `/search`
- **Who:** everyone. **Header:** its own bar, back to Home.
- **From:** header search box and link, `Ctrl`/`⌘`+`K`, Home.
- **Actions:** words, category, difficulty, tags (kept in the address, so a search can be shared) → results → the tutorial; paging; clear filters.
- **Series** (#83): on the first page, up to six matching series above the tutorials → the series page. None when a tag is chosen.
- **States:** before any filter, a prompt; loading; "No results" (also when the search failed) when neither tutorials nor series match.

#### 6.4 Shop `/shop`
- **Who:** everyone. **Header:** site header.
- **Actions:** filters and sort; a part → the tutorials that use it.
- **States:** a failed catalogue load shows an empty catalogue without a message.

#### 6.5 Tutorial `/tutorial/:slug`
- **Who:** everyone; only published tutorials. **Header:** its own bar: back to Learn, progress bar, Edit (authors and up).
- **From:** Home, Learn, Search, Shop, Dashboard, Admin › Tutorials and Analytics, shared links.
- **Series bar** (#83): when the tutorial is a part of a published series, a bar at the top ("Part n of m", the series link, a note when an earlier part isn't finished) and previous and next links at the end (5.10).
- **Actions:** read; quizzes (anyone; signed out, "Sign in to save your score" → Log in and back); polls (signed out, "Log in to participate"; one final vote, and the results as the author set them, PRD LRN-6); live blocks; Edit → Builder (FLOW-11); at the end, back to Learn.
- **States:** loading; not found → "Page not found" (F-3); other errors → "This tutorial couldn’t be loaded" over an empty page; "Resuming at n%"; "complete".

#### 6.6 Log in `/login`
- **Who:** everyone; no header. **From:** header, any guarded page (with `redirect`), quizzes, end of password reset, the invitation page.
- **Actions:** Log in → the `redirect` page or Home; Register; Forgot password.
- **States:** field errors under the fields; every server failure → "Invalid email or password" (FLOW-12).

#### 6.7 Register `/register`
- **Who:** everyone; no header. Three steps: details, code, done (5.1).
- **States:** sign-up closed; e-mail or username taken; wrong or expired code; resend cooldown.

#### 6.8 Forgot password `/forgot-password` and Reset password `/reset-password`
- **Who:** everyone; no header. Forgot: e-mail → always "check your e-mail" → Reset. Reset: code → new password → done → Log in (5.2).
- **States:** "Invalid or expired code"; password rules; a Reset page opened without an e-mail goes back to Forgot.

#### 6.9 Accept invitation `/accept-invite?token=…`
- **Who:** whoever has the link; no header. Checks the link first.
- **Actions:** full name (optional), password → signed in → Learn (learners) or Dashboard (others).
- **States:** checking; link missing, invalid or expired → "Ask an administrator to send a new one" and a Log in link; password problems inline.

#### 6.10 Profile `/profile`
- **Who:** signed in. **From:** the Dashboard's header; F-2 makes it "My learning" (FLOW-4).
- **Shows:** the tutorials the person has started, with progress, time spent and quiz results → each tutorial. Read-only: no name, e-mail or password change, although PRD ACC-6 is marked Live (FLOW-17).
- **Actions:** Sign out everywhere → confirm → signed out on every device → `/login`. Other devices can stay signed in for up to 15 minutes.
- **States:** loading; a tutorial that was deleted or can't be read is left out.

#### 6.11 Dashboard `/dashboard`
- **Who:** authors, editors, admins. **From:** site header; after accepting an invitation; the builder's exits.
- **Shows:** the tutorials the person may work on, with status.
- **Actions:** New tutorial (dialog) → Builder; Edit → Builder; Submit (drafts; shown to editors and admins too, FLOW-11); Review → Review page; Approve, Request changes (editors, admins); Publish, Unpublish (admins); View → the tutorial; Delete (admins, archived ones only).
- **Series** (#83): a Series section above the tutorials, with New series and, per series, Edit (or Review, for editors and admins when it is in review) and View when published → the series editor or page.
- **States:** loading; "No tutorials yet"; action results and errors as toasts.

#### 6.12 Review `/review/:id`
- **Who:** editors, admins. **From:** Dashboard, Admin › Tutorials.
- **Shows:** the pinned version (under review, approved or published) read-only, with its number.
- **Actions:** Approve this version; Request changes (F-5 adds the reason); Publish this version (admins, when approved) → a confirmation line; back to Admin › Tutorials.
- **States:** loading; error message; no actions when the status allows none.

#### 6.13 Builder `/builder/:id` and `/builder/new`
- **Who:** authors (own tutorials), editors, admins. **From:** Dashboard, a tutorial's Edit, Admin › Tutorials and Audit log, "New tutorial" links.
- **Layout:** block palette, a 12-column page grid, the block settings drawer (Component and Container tabs), and the toolbar (5.4).
- **States:**
  - Opening ("Opening builder…").
  - New tutorial dialog (`/builder/new`).
  - Recovery dialog (5.7).
  - **Locked by someone else:** "Tutorial is locked: currently being edited by *name*, since *time*. Contact an admin to force-release the lock." → Back to Dashboard. Any other failure to take the lock shows the same screen with "another user".
  - **Lock lost:** red banner (FLOW-10).
  - Could not open → toast and Dashboard.
  - Preview, desktop or mobile.

#### 6.14 Admin pages `/admin/…`
- **Layout:** sidebar (4.1), shown in full to editors (FLOW-4).
- **Overview** (admins): counts of tutorials, users and files; active editing locks with Force release.
- **Tutorials** (editors, admins): tabs Tutorials (by status), Tracks, Locks; New tutorial → `/builder/new`; per tutorial Edit, Review, View and the workflow actions (5.5).
- **Asset library** (editors, admins): files with filters, details panel with "used in", bulk delete, which asks when a file is in use, trash, video processing state.
- **Products, Users, Audit log, MQTT brokers, Theme, Settings, Analytics** (admins): section 5.9.
- **States:** failures shown as toasts on most pages; Analytics shows its empty state on failure.

#### 6.15 Series `/series/:slug` (#83)
- **Who:** everyone; only published series. **Header:** site header.
- **From:** Home, Search, the series bar on a tutorial, the editor's View.
- **Shows:** title, summary, track, difficulty, number of parts and total reading time; what readers will build; the parts in order, each marked Done (read to the end on this device, or completed on the account), or Coming soon.
- **Actions:** Start or Continue → the first published part not finished; a part → the tutorial; the track → `/search?track=…`.
- **States:** loading; not found → "Page not found"; other errors → a message with Try again.

#### 6.16 Series editor `/series/edit/:id` and `/series/edit/new` (#83)
- **Who:** authors (their own series), editors, admins. **From:** Dashboard.
- **Shows:** the latest version's fields and parts, the status and what happens next.
- **Actions:** Save (the address is set when the series is created and never changes); Add, Move up, Move down, Remove parts; Preview (the latest saved version, the one under review, what readers see); View the series page once published; Submit, Request changes, Approve, Publish, Unpublish, Push changes live, Archive, by role and status (5.10). Leaving with unsaved changes asks first.
- **States:** loading; not allowed or not found → a message; "Someone saved this series meanwhile" when a save is refused; field errors from the service shown in the page.

#### 6.17 Terms of Use `/terms` and Privacy Policy `/privacy`
- **Who:** everyone. **From:** the footer of the public pages; the register and invitation pages, in a new tab.
- **Shows:** the text, with the date it last changed. Fixed pages: they load no data. The Privacy Policy describes what the site stores today, so a change to what is stored, for how long or who receives it changes the page too.

## 7. States every screen shares

| State | As built | Decided |
|---|---|---|
| **Loading** | Each page shows its own spinner or placeholders | |
| **Empty** | Most lists say so ("No tutorials yet", "No results") | |
| **Error** | A toast on most pages. Some fail silently: Home's sections, the shop's catalogue, Search (shows "No results", except when it is busy) | |
| **Offline** | Not detected anywhere. Requests fail as errors, or silently. The builder keeps changes in the browser while offline, but Save fails without a message (FLOW-15) | Default C-5: a banner "You're offline; changes are kept on this device" while offline |
| **Session ended** | Signed out silently; the page stays; waiting requests fail (FLOW-14) | Default C-6: say "Your session has ended", and offer Log in with a redirect back |
| **Locked by someone else** | Builder only: the locked screen (6.13). The Dashboard and tutorial pages don't say a tutorial is being edited | |
| **Wrong role** | Sent to Home without a word (section 8) | F-3: a "You don't have access" page that says which role is needed |
| **Not found** | Unknown address or missing tutorial: a "Page not found" page with search, Learn and Home (F-3) | As now |
| **Notifications** | Created and pushed, but not shown (FLOW-1) | F-1: the bell |

## 8. Guards

Each page states who may open it in a `<route lang="json">` block at its top, read by `router/index.ts` before every navigation:

1. The first navigation renews the session from the refresh cookie (once per page load).
2. `requiresAuth: true` and not signed in → `/login?redirect=<the page>`.
3. `roles` given and the person's role isn't in it → `/` (Home), without a message.
4. Otherwise the page opens.

| Page | `requiresAuth` | `roles` |
|---|---|---|
| `/profile` | true | any |
| `/dashboard` | true | author, editor, admin |
| `/builder/:id`, `/builder/new` | true | author, editor, admin |
| `/review/:id` | true | editor, admin |
| `/series/edit/:id`, `/series/edit/new` (#83) | true | author, editor, admin |
| `/admin/tutorials`, `/admin/assets` | true | editor, admin |
| `/admin`, `/admin/analytics`, `/admin/audit`, `/admin/mqtt`, `/admin/products`, `/admin/settings`, `/admin/theme`, `/admin/users` | true | admin |
| `/shop` | false | |
| Every other page | none | |

- Guards decide only which pages open. Each service checks the token and role again for every request (API specification, section 6), so a page that opens can still be refused data, as an author opening someone else's tutorial in the builder is.
- The role is read from the account when the session starts, so a role change shows in the menus after the next page load.

## 9. Findings

Found while mapping the flows, against `07cb12e`. Severity: **High** breaks a main journey or misleads people; **Medium** breaks a journey for some roles, or hides a failure; **Low** is confusing with a small effect. **Probable** means found by reading the code, not reproduced in a browser.

| ID | Severity | Status | Finding | Effect | Suggested fix |
|---|---|---|---|---|---|
| FLOW-1 | High | Decided (F-1) | No screen shows notifications. The only component that does (`AppHeader`, with the bell) is commented out of `App.vue`, and nothing else loads them | Editors don't learn of submissions, admins of approvals, authors of publication or of their videos, although the PRD marks NTF-1, -2, -3 and -6 as Live | The bell in every signed-in header (4.2); correct the PRD's statuses until it ships |
| FLOW-2 | High | Fixed on `main` (F-4, 2026-12-20); closes when deployed | The shop's Checkout empties the cart and says "Order submitted. Pickup at lab — 16:00 CET cutoff.", but sends nothing. The cart starts with two demo parts | Readers on the live site believe they ordered parts | Remove the cart and Checkout |
| FLOW-3 | High | Fixed on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60), 2026-12-18); closes when deployed | "New tutorial" on Home, Learn and Admin › Tutorials opens `/builder/new`. Creating there changes the address to `/builder/:id`, but the page is reused without loading the tutorial or taking the lock | The author builds on an empty page; nothing is kept in the browser, and Save says "Saved" while saving nothing. The work is lost on leaving | Load the tutorial when the address changes (or open the builder fresh), as the Dashboard's dialog does |
| FLOW-4 | Medium | Decided (F-2) | Menus show pages the role can't open, and hide pages it can: Admin for editors, Dashboard for learners, 8 sidebar items for editors; no link to Profile or, for editors, to their admin pages | People are sent to Home without a word; learners can't find their progress | Role-aware header and sidebar (4.2) |
| FLOW-5 | Medium | Partly built (F-3): "Page not found" since 2026-12-20 | A page the role can't open sends the reader to Home without a message | Broken links look like a broken site | "Page not found" and "You don't have access" pages |
| FLOW-6 | Medium | Decided (F-8) | The MQTT admin page never shows a broker's ID, and the block settings ask for it | Authors can't connect a live block without help from the browser's developer tools | A broker picker in the block settings |
| FLOW-7 | Medium | Decided (F-5) | Request changes takes no reason and sends no notification | The author finds the tutorial back in draft with no idea why | Required reason, notification, banner in the builder |
| FLOW-8 | Medium | Decided (F-6) | Submit for review submits the last saved version; changes made since aren't saved or mentioned | The reviewer sees an older version than the author thinks | Save, then submit, in one step |
| FLOW-9 | Medium | Partly fixed: save errors are shown ([PR #60](https://github.com/tajay59/techlearn/pull/60)), and the indicator shows unsaved changes and failed saves; the warning before leaving is decided (F-7) | Save failures show nothing, and the indicator shows nothing once there are unsaved changes after a save | Authors believe work is saved when it isn't | Show "Unsaved changes" and save errors; warn before leaving |
| FLOW-10 | Low | Open | After the lock is lost, the banner says to save and then refresh, but saving without the lock fails | Confusing; the work is safe in the browser and comes back after refreshing | Say "Refresh to continue; your changes are kept on this device" |
| FLOW-11 | Medium | Open | Buttons for actions the server refuses: Submit for editors and admins (builder, Dashboard; an admin may use it only when the author's account is deleted), Push live for authors (builder), Edit for authors on others' tutorials | "Submit failed" or "Push to live failed" after a save, or "Could not open builder" | Show actions only to roles that may take them (C-3) |
| FLOW-12 | Low | Partly fixed | Every sign-in failure says "Invalid email or password". Kong's rate limit now says how long to wait, on every page | A locked or deactivated person, or someone offline, retries in vain and may lock the account | Say when the account is locked (and for how long), deactivated, or the network is down |
| FLOW-13 | Low | Open | Password rules differ: Register and Reset ask for 8 characters, an uppercase letter and a symbol, in the browser only; the invitation page asks for 8 to 72 bytes; the server checks 8 to 72 everywhere | People meet different rules on different pages; the stricter ones aren't enforced | One rule, checked by the server and shown the same way on every page |
| FLOW-14 | Medium | Partly fixed | When the session can't be renewed, the app signs out silently. Requests queued during the renewal now fail instead of never finishing | Work in progress fails without explanation | Say the session ended, offer Log in with a redirect (C-6) |
| FLOW-15 | Low | Open | No offline detection | Failures look like bugs | An offline banner (C-5) |
| FLOW-16 | Low | Fixed on `main` (2026-12-20); closes when deployed | Links whose target ignored them: Home's track cards (`/search?track=…`) and hardware cards (`/shop?sku=…`) | The reader lands on an unfiltered page | Read `track` in Search, or link differently |
| FLOW-17 | Low | Open | Profile is read-only, although PRD ACC-6 ("edit my profile") is marked Live | People can't change their name; a password changes only through "Forgot password" | Add account settings to the profile, or correct the PRD |
| FLOW-18 | Low | Open | A reader who picks quiz answers and then signs in to save the score finds the answers gone, because signing in reloads the page | A small annoyance, and smaller since 2026-12-21: the quiz can be answered without an account | Keep the answers on the device across the sign-in |
| FLOW-19 | Low | Open | The last sign-up step's "Go to dashboard" leads to Home, and learners have no dashboard | Misleading label | "Start learning", to Learn or the tutorial the person came from |
| FLOW-20 | Medium | Open | A force-released lock is taken back silently: when the author's builder renews the lock and finds it gone, it acquires it again | Releasing a lock left by an open, forgotten tab lasts at most 5 minutes; the editor who needed it is locked out again unless they open the tutorial first | When a renewal finds the lock gone, stop and show the lock-lost banner instead of re-acquiring; notify the author (PRD NTF-5) |

## 10. Decisions and defaults

### 10.1 Decisions

Made by the product owner on 2026-12-16 while this document was written.

| ID | Question | Decision |
|---|---|---|
| F-1 | Where do in-app notifications appear? | A bell with an unread count in every signed-in header and in the admin sidebar, for every role. It opens a list; each item links to its tutorial (the builder for authors, the review page for editors and admins). The connection reconnects after a drop |
| F-2 | What does each role see in the navigation? | Role-aware links: learners "My learning" (the profile and progress page); authors "Dashboard"; editors "Dashboard" and "Review" (the admin area showing only Tutorials and Asset library); admins "Dashboard" and "Admin"; every signed-in role an account menu with Profile and Log out |
| F-3 | What happens at a dead end? | A "Page not found" page (also for missing or unpublished tutorials) with search and links to Learn and Home, and a "You don't have access" page that says which role is needed. Both keep the site header |
| F-4 | What does the shop offer until the store is built? | A catalogue only: the cart, Checkout and the demo items are removed until PRD SHOP-6 is designed and built |
| F-5 | What does requesting changes involve? | A required reason. The author is notified, the builder shows the reason in a banner until the next submit, and the reason is kept in the workflow history |
| F-6 | What does Submit do with unsaved changes? | Saves them as a new version and submits that version in one step, saying which version went to review |
| F-7 | What is automatic saving? | It stays in the browser (IndexedDB), made visible: "Unsaved changes" whenever there are any, a warning before leaving with unsaved changes, and the PRD's BLD-7 reworded to "kept on this device until you save" |
| F-8 | How does an author choose a broker for an MQTT block? | A picker of active brokers by name. Authors get names and IDs only, not addresses or usernames; the admin page also shows each broker's ID |

### 10.2 Defaults chosen while writing

| ID | Default |
|---|---|
| C-1 | Journeys are drawn as built; decided changes are listed under each journey and marked with dashed borders in the diagrams |
| C-2 | Diagrams are Mermaid flowcharts in the Markdown, so they live and change with the text |
| C-3 | A button appears only for roles the server allows to take the action (FLOW-11) |
| C-4 | A learner is one role, `viewer`, in every flow (PRD ACC-9) |
| C-5 | While offline, a banner says so, and the builder says changes are kept on this device |
| C-6 | When the session ends, the app says so and offers Log in, returning to the same page |

## 11. Coverage of the index's requirements

| The documentation index asks for | Where |
|---|---|
| Site map from `frontend/src/pages/`: public, signed-in and admin pages | Sections 2 and 3 |
| Register → OTP e-mail → verify → signed in | 5.1 |
| Anonymous reader → search → tutorial → quiz → result, with an offer to sign in and save it | 5.3 |
| Author → new tutorial → builder (lock acquired) → save → submit for review | 5.4 |
| Editor → review → request changes or approve → admin publishes → author notified | 5.5 |
| Admin → add MQTT broker → author places an MQTT block → reader sees live values | 5.6 |
| Builder crash → reopen → recover unsaved work from IndexedDB | 5.7 |
| Per screen: entry points, actions, next screen; error, empty, offline and "locked by someone else" states; roles | Section 6, with section 7 for the states all screens share |
| Guards: `requiresAuth` and `roles` in each page's `<route>` block | Section 8 |
