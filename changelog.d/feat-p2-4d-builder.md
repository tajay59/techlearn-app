### Changed

- The builder has the look of the rest of the site: its bar, the list of components, the canvas, every block's settings, version history, details, fonts and the asset library. (DES-9)
- A block's settings use the same few controls everywhere, with a label on each. (DES-17)
- When the editing session has expired, the builder stays in view under the message, so that the work can still be read.

### Fixed

- Version history opens beside a wide page; it could lie outside the window.
- Version history and the asset library say when they couldn't be loaded, instead of that they are empty.
- The asset library: the arrow keys work in the search field again, "Load more" keeps to the kind of file that was asked for, and every file can be chosen with the keyboard.
- The builder's controls have the right roles and names for screen readers, and its small text is dark enough to read. (DES-1, DES-17)
- Videos and PDF pages in a tutorial have a name for screen readers, and a PDF can be scrolled with the keyboard. (DES-17)
- A carousel's dots have a row of their own under the picture; they lay over the caption. (DES-9)
- Admin › MQTT brokers says that passwords are stored encrypted, without naming a method that isn't the one used.
