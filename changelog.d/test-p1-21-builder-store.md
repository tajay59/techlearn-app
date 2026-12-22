### Fixed

- Builder, unsaved work kept on the device (BLD-7):
  - A block that was just added, removed, moved or hidden is in the local copy at once. It used to be missing until the next change, so a crash straight after it lost it.
  - A change made while a save is under way stays unsaved, on the screen and in the local copy. It used to count as saved, so leaving the page lost it without a word.
  - Discarding local edits opens the builder only when the saved version has loaded, and keeps the edits if it doesn't. It could open an empty page, which Save would have stored as the newest version.
  - A save the server accepted is reported as saved in a browser that keeps nothing on the device, where it used to say "Not saved".
  - Typing just before Save no longer turns the page back to unsaved a moment later.
  - Recovered work of an older format is upgraded with its undo history, not only the page.
- Builder, undo (BLD-6): typing followed straight away by another change is a step of its own, and the canvas width can be undone.
- Builder, blocks (BLD-2):
  - Delete in the settings drawer removes a block inside tabs or an accordion. It used to close the drawer and leave the block.
  - A block added after others were removed comes last for readers too, as it does in the builder.
  - Two tabs blocks added in one visit no longer write into each other's settings.
- Builder, editing lock (BLD-9): leaving a tutorial while its lock is being taken or renewed gives the lock back. It could stay taken for 10 minutes, or be reported lost in the tutorial opened next.

### Changed

- The builder's store is tested to 99% of its branches, and CI now holds it at 90% or more. (P1-21 step 4)
- The sign-in and notification stores have unit tests.
- Typing in the builder is lighter on a large page: its undo history is copied faster.
