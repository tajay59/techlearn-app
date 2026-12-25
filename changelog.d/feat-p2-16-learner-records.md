### Added

- Votes in polls are kept and counted. A signed-in reader votes once, and that vote is final; a signed-out reader is asked to log in. In a poll's settings the author chooses who sees the results: everyone, people who have voted, or nobody. Votes stay with an option that is moved or reworded.

### Changed

- There is one role for readers, viewer. Whoever signs up gets it, and people who were students are viewers now. Nothing changes in what they can do.
- Progress, quiz scores, flashcards and procedures are recorded for published tutorials only.

### Fixed

- Starting a flashcard deck over, or reviewing the cards still being learned, is saved with the rest of the progress. When a card or a step couldn't be saved, the page says so.
- Ticking the steps of a procedure quickly no longer records them twice.
- The counts of a deck or a procedure leave out cards and steps that the author has removed.
- The builder leaves a tutorial saved by a later release as it is, instead of emptying its accordions.

### Upgrade

- After the deploy, run `scripts/migrations/0010-reader-role.py` as its first lines say, first without `--apply`. It changes the accounts that hold the older name of the reader's role. Everything works before it has run. Run it again if you went back to an earlier release and returned.
