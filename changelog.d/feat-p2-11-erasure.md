### Changed

- **Deleting an account erases the person's data and keeps their name on what they wrote.** Their address, password, sign-ins, settings, progress, notifications and e-mail records go, and so do the editing locks they hold. Their tutorials, series and files stay as they are. Before, the byline went too. (ADM-1)
- **Only an archived tutorial or series can be deleted**: archive it first. The Delete button shows on archived tutorials only, and its dialog says what goes. Deleting is for good and takes every version along.

### Fixed

- A deleted tutorial leaves nothing behind: the list of files picked for it goes too, and a delete that was interrupted can be sent again.

### Upgrade

- Accounts deleted before this release left no record, so what those people wrote stays without a byline.
- After the deploy, run `scripts/migrations/0002-tutorial-orphans.py` once more, first without `--apply`: it also removes the lists of files that tutorials deleted earlier left behind.
