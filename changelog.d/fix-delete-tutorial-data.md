### Upgrade

- After the deploy, remove what earlier deletions of tutorials left behind. From `/opt/techlearn`, see what would go, then remove it:

  ```sh
  docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0002-tutorial-orphans.py
  docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0002-tutorial-orphans.py
  ```

  It removes only versions, progress and notifications whose tutorial no longer exists, and it can be run again at any time. Run it again whenever tutorial-svc logs `tutorial_cleanup_failed`, which means a delete's clean-up stopped part way. A lock left behind expires by itself.

### Fixed

- **Deleting a tutorial deletes what belongs to it.** Its versions, readers' progress, the notifications about it and its editing lock stayed in the database, pointing at nothing, although both delete dialogs say they go. They are now deleted with the tutorial, as DATA_SCHEMA 13.4 (D-5) decided. A reader who still has the tutorial open no longer brings their progress back by reading on, and a late event about it no longer brings a notification back. Still to come from D-5: deleting only archived tutorials, an audit entry and a `tutorial.deleted` event.
