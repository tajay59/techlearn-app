### Upgrade

- shop-svc replaces its index on part numbers when it starts. Once a deleted product's number has been used again, an older version of shop-svc can't start on that database, because it asks for the old index: before going back to one, change one of the two numbers.

### Added

- Authors can move their own files to the trash when nothing uses them. The file is looked for in every saved version, cover, series, track and shop product and in the site's settings; if it is in use, they are told where. An admin can take it out of the trash for 7 days.
- New PDF uploads get a picture of their first page.

### Changed

- Pictures on public pages are always the web copies. The file as uploaded is for its uploader, editors and admins.
- A JPEG photo of more than 51 million pixels, or another picture of more than 20 million, is refused with the reason.
- The warning before deleting a file in use also names a shop product, a series, a track or the site's settings.

### Fixed

- The part number of a deleted product can be used again.
- A file that couldn't be deleted from the picker says so.
- The storage a trashed file took is free at once, not after a minute.
