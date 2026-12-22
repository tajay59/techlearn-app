### Fixed

- Saving a page that is nested too deeply or is larger than 16 MB is refused with the reason (`422`), where it used to fail as a server error. (Test Strategy section 5)
- Opening a tutorial in the builder at the moment its editing lock ends takes the lock, where it could fail as a server error.

### Changed

- tutorial-svc's critical files (publishing, versions, locks, page trees and who may edit) are tested to 99%, and CI now holds them at 90% or more. (P1-21 step 1)
