### Changed

- When someone else saved a series meanwhile, the series editor keeps your changes in the form and offers two ways on: save yours on top, or load the newer version.
- Unsaved builder work kept in the browser is offered only to the person who made it. The copy is deleted once the page is saved.

### Fixed

- A short loss of connection no longer ends an editing session in the builder: the lock is asked for again every 30 seconds.
- Leaving the builder while a save is under way no longer makes that save fail.
- The builder said "Saved locally" even if the browser refused to keep a copy. It now says so, and asks you to save.
- What you type in the series editor while it saves is no longer replaced, and a save that worked is reported as saved even if the page can't be read again.
