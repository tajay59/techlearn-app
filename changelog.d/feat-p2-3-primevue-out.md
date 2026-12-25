### Changed

- The app uses one component library, Vuetify; PrimeVue is gone. The dashboard, *My Learning*, the builder and admin pages download less (about 40 KB), and a phone keypad's numbers, lists of tags, dialogs and messages behave the same everywhere. (DEP-4)
- Short messages appear at the bottom right, or at the top on a phone, and wait while they are pointed at.

### Fixed

- *Admin › Products*: every field of the product form is named for screen readers, each error is read out with its field, and closing a dialog puts the keyboard back where it was.
