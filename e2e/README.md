# Browser tests

[Playwright](https://playwright.dev) tests of TechLearn's journeys, against the whole stack in its production images. What they cover and why is in the [Test Strategy](../docs/TEST_STRATEGY.md) (sections 4.4 to 7); the steps of each case are in [docs/testing/cases/](../docs/testing/cases/). A test's title starts with its case's ID.

CI runs them inside the *Stack smoke test* job: in Chromium, on a computer's and a phone's screen, for every pull request, and in Firefox and WebKit too on `main`, before the images are promoted. The slow tests tagged `@main` don't run for a pull request.

## Run them on your PC

You need Docker, Node 24 or later, Python 3 and about 4 GB of free memory. The test stack is a second one beside your development stack: other names, other ports, nothing on port 80. Run it from a clean worktree (`git worktree add ../techlearn-smoke`), because it writes its own `.env` and refuses to touch yours.

```sh
cd ../techlearn-smoke
export COMPOSE_PROJECT_NAME=techlearn-e2e EXTRA_LAYER=e2e/compose.local.yml KEEP_STACK=1
export BASE_URL=http://localhost:8180 TEST_HTTP_PORT=8180 TEST_HTTPS_PORT=8181 TEST_MAIL_PORT=8182 TEST_BROKER_PORT=8183
scripts/ci/stack-smoke-test.sh build                 # once: builds the images and starts the stack

cd e2e && npm ci && npx playwright install chromium && cd ..
scripts/ci/browser-tests.sh chromium                 # adds the test layer and the seed, then runs the tests
scripts/ci/browser-tests.sh chromium -g TC-PUB       # only the cases of publishing
```

On Windows, run these in Git Bash, with `export PYTHON=python`.

While the stack is up, `cd e2e` and use Playwright itself: `BASE_URL=https://localhost:8181 MAIL_URL=http://127.0.0.1:8182 BROKER_URL=mqtt://127.0.0.1:8183 npx playwright test --project=chromium --ui`. The tests that move the clock of a lock-out also call `docker compose`, so keep `COMPOSE_PROJECT_NAME` set. `WORKERS=1` is easier on a small PC. `npm run report` opens the last report, with the trace of each failure.

Take the stack down with `docker compose -p techlearn-e2e down -v` and delete the worktree's `.env`.

The site is at `https://localhost:8181` (its certificate is the test stack's own), and every e-mail it sends at `http://localhost:8182`. The seed's people are `smoke-admin@example.com`, `smoke-editor@…`, `smoke-author@…` and so on; their passwords are in `scripts/ci/seed_smoke_users.py`.

## Write one

- **Start from the case**, and carry out all of it: a test that names a case counts as its proof in the [traceability matrix](../docs/RTM.md). Then run `python scripts/docs/rtm.py`.
- **Import `test` from `helpers/test.ts`.** Its fixtures make what a test needs and clean up: `newPerson('author')`, `newTutorial(author.api, { status: 'published' })`, `openAs(session)`. No test needs another to have run, and none changes the seed.
- **Each visitor has an address of its own** (`X-Forwarded-For`), because the limits per address stay on.
- **Admins and editors sign in with a second factor**, and a code works once per account. `newPerson` signs in through the API; use `signInOnPage` only where signing in is what is tested.
- **Find things as a person does**, by role, label and text. Don't change a screen for a test.
- **Wait for what a person would see**, never for a time.
- **Call `expectAccessible(page, 'name')`** once a page or dialog shows. A fault that isn't in `a11y-known.json` fails the test; an entry that no longer occurs fails the run, so the list only shrinks. Each entry names its [Design Brief](../docs/DESIGN_BRIEF.md#12-findings) finding.
- **A known fault in the product:** carry out the steps up to it, then `test.fail(true, 'FLOW-7: …')` just before the check that fails, and list the case in section 9 of the [test plan](../docs/testing/README.md#9-expected-to-fail-today). The test fails when the fault is fixed, so that the mark is taken out.
- **Tag a reader's journey `@phone`** to run it on a phone's screen as well, and a test of more than half a minute that no pull request needs to wait for `@main`. `scripts/ci/browser-tests.sh chromium` leaves those out; `all`, or Playwright itself, runs them.
- **Upload with `freshFile`** (`helpers/files.ts`), not the seed's own file, if the test is about the upload: TechLearn stores the same bytes once, and a clip it knows is ready at once.
- **A setting of the whole site** (the theme, the size limit for videos) is seen by every test that runs beside yours. Change one that no other test looks at, keep it short, and put the old value back in a `finally`.

## The fault test

`tests/faults.spec.ts` stops one part of the stack at a time (Kafka, the search service, Redis and so on), reads a published tutorial without it, starts it again, and checks that what the part does works again, including what people did meanwhile (TRD AVL-5). It runs as a project of its own, because nothing else may use the stack meanwhile:

```sh
npx playwright test --project=faults --workers=1
npx playwright test --project=faults --workers=1 -g search-svc   # one part
```

`scripts/ci/browser-tests.sh` runs it after the others on `main` (`all`), and not for a pull request, because it takes a quarter of an hour or more. After each test every part is started again, also when the test failed. If you interrupt a run, do it yourself: `docker compose start`.

## After a deploy

The tests tagged `@prod` (`tests/prod.spec.ts`) check the live site: they only read, need no account and make nothing. From your PC:

```sh
cd e2e
BASE_URL=https://tutorials.yanacreations.com npm run test:prod
```

In PowerShell: `$env:BASE_URL = 'https://tutorials.yanacreations.com'; npm run test:prod`. A failure means rolling back (Test Strategy 9.5).
