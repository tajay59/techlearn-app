// Runs before each spec file (vitest.config.mts). happy-dom has no IndexedDB;
// the builder keeps unsaved work there (composables/useBuilderIDB.ts).
import 'fake-indexeddb/auto'
