### Added

- Admins can bring an archived tutorial or series back as a draft (Admin › Tutorials, and the series editor). It then needs a new review. A series takes its tutorials back, except those that joined another series meanwhile.
- Editors and admins can submit tutorials they wrote for review.

### Changed

- Someone else has to approve a tutorial or a series: neither its author nor the person who submitted it can. An admin still may while no other admin is active, and the tutorial or series records it.
- Archiving a tutorial or a series asks first, and says what readers lose.
- Approving and publishing on the review page ask first and name the version, and wait until that version is on the screen.
- Deleting several files in the asset library stops when one of them is in use, says where, and asks before going ahead.

### Fixed

- "Submit for Review" saves what is on the screen first, so the reviewer gets it, and says why when it can't.
- After undo or redo, an open block panel shows the block as it now is. Before, its next change could bring the undone text back.
- Typing in a large page no longer copies the whole undo history at each step.
- Leaving a tutorial on a slow connection no longer empties the next one, or loses its editing lock.

### Security

- Blocks are drawn inside the page's content area only, whatever their styling.
- Requests with a large body need a valid sign-in before a service reads them.
