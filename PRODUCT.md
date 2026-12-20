# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Public learners come first** when needs conflict: hobbyists, makers and self-taught engineers who arrive from a search engine or a shared link. They want to find a good tutorial quickly, follow it on any device without signing up, and know which parts to get. Most never create an account, and readers use phones as often as computers.

Other confirmed users:

- **Students on a course** follow the track, series or tutorial an instructor points them to, save progress and take quizzes.
- **Hardware customers** look for tutorials that use the parts they have, and a clear list of what to buy.
- **Authors** (our team and invited instructors) build tutorials without writing code.
- **Editors** review submissions and fix published tutorials.
- **Admins** publish, manage people, set the look of the site, connect MQTT brokers and run the shop catalogue.

## Product Purpose

TechLearn makes it easier to learn electronics, IoT and software engineering by building real things. It publishes free, hands-on tutorials and links each one to the parts needed to follow it. Authors build tutorials in a visual builder, and every tutorial is reviewed before readers see it.

Success in the year to 2027-12-15 is measured by targets M-1 to M-10 in `docs/PRD.md`, among them 50 published tutorials, 1,000 unique readers a month by month 12, and 40% of tutorials started by signed-in learners completed.

## Positioning

**Live data inside the lesson.** Tutorials can show live readings from real devices beside the explanation, with simulations and quizzes on the same page, and the shop lists the parts they use, at cost.

Supporting differences: rich tutorials built without code, and a review step before anything is published.

## Operating Context

- Live at https://tutorials.yanacreations.com since 2026-12-15. One organisation runs it, self-hosted.
- The workflow is draft → in review → approved → published. Editors and admins can push later fixes to a published tutorial live without a second review.
- Live-data tutorials depend on MQTT brokers that an admin has connected and that keep running.
- Readers often land in the middle of the library from a search result, so each page must make sense alone.

## Capabilities and Constraints

- Reading is free and needs no account. An account is needed only for quizzes, polls and saved progress.
- The shop is a catalogue today. A store with cart, checkout and payment comes later; its payment provider, main currency and taxes are undecided.
- Series of tutorials, server-built public pages for search engines, and dark mode are decided but not built.
- There are no course features: tracks and shared links are enough.
- Tutorial text and images are to be licensed CC BY-NC-SA 4.0, and code MIT.
- Vocabulary: sign in, sign out, sign up; tutorial; track; block; broker, topic; learner. See `docs/DESIGN_BRIEF.md`, section 11.3.

## Brand Commitments

- The name is TechLearn.
- Voice: a senior engineer explaining something to a colleague. Precise, plain and friendly, without hype, emoji or exclamation marks. British English.
- Copy speaks to public readers: no "internal" or "single-org" wording (decision DD-1).
- The approved design direction is "B · Mainline", recorded in `docs/DESIGN_BRIEF.md` and `designpages/`. The brief is the visual authority and applies to every screen and e-mail (DD-7).

## Evidence on Hand

- Counts of tutorials, learners, reading hours and authors come from `GET /tutorials/public/stats`.
- **Real figures only.** Release version, build, uptime and status appear only when they are measured, and are otherwise left out (DD-1).
- The live site has no published tutorials, and four of its five home page banners have a picture (checked 2026-12-20).
- There are no testimonials, customer names, press or case studies on hand. Do not invent them.

## Product Principles

1. **The reader without an account comes first.** Nothing needed for reading waits behind sign-in.
2. **Show the real thing.** Prefer live readings, working code and actual parts to descriptions of them.
3. **Never show a made-up figure.** A missing value is left out or shown as "—" while loading.
4. **Phone and computer count equally.**
5. **Review protects the reader.** Readers see only what an editor approved or pushed live.

## Accessibility & Inclusion

The target is WCAG 2.1 AA on every page, with no sideways scrolling at 360 px. The detailed rules are in `docs/DESIGN_BRIEF.md`, sections 9 and 10.
