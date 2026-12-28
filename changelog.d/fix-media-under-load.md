### Changed

- Pictures over 20 MB and PDFs over 50 MB are refused by the server too, and an upload over 600 MB before it is read (it was 2 GB).

### Fixed

- A browser no longer keeps the unconverted copy of a video that its author opened early.
- While a large file is stored, the site's other pictures and videos no longer wait for it.
- The nightly backup, and the one before a deployment, no longer fail when a video is converted or uploaded at that moment.
