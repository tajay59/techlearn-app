### Upgrade

- **After the deploy, restart Kong** so that it reads the new `kong/kong.yml`: from `/opt/techlearn`, `docker compose restart kong` (plain `docker compose`, no `-f`).

### Changed

- A public page opens after two seconds at most when the sign-in service doesn't answer; the account appears when it does. Pages that need an account still wait for the answer.
- Kong waits half a second, not two, for its rate-limit counters.

### Fixed

- A live-data block that loses its connection says so, with the time of the last value, and screen readers announce it.
- The value a live-data block starts with has the time it came, so charts no longer draw an old value as a new one.
- A message sent while a page is still loading is shown.
- The builder's preview shows live values, from the same blocks readers get.
- The site's theme and banners load from the database when the cache doesn't answer.
- A file from a download block is saved under the block's label instead of "true".
- Editing an MQTT bridge starts from its saved user name, QoS and reconnect delay, and an emptied user name is removed.
- "Restored to v*n*" stays on the screen after the list of versions closes.
- In the asset library, a tag added early stays in the file's panel, and a search is no longer replaced by an older answer.
- A poll has at most 50 options. A page with a longer one isn't saved, and says why.
- The tab style "Boxed" looks different from "Underline" again: the open tab is a box that joins its panel.
