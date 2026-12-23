### Fixed

- A tutorial opened for the first time no longer says "Resuming at 5%" while it is being read. The label is shown only when an earlier visit stopped part of the way. (LRN-1)
- Authors see their own tutorials on the Dashboard. `GET /api/v1/tutorials` answered them 403, so the list was always empty; it now returns the tutorials they wrote. (PUB-1)
- Builder:
  - The list of components no longer covers the back arrow, the title and the status in the top bar.
  - The preview leaves out hidden blocks, as the reader's page does.
