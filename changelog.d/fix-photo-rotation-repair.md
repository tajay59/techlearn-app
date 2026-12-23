### Upgrade

- After the deploy, turn the photos that were uploaded before and lie on their side. From `/opt/techlearn`, see which they are, then turn them:

  ```sh
  docker exec -i -u 10001 techlearn-asset-svc python - < scripts/migrations/0003-photo-rotation.py
  docker exec -i -u 10001 techlearn-asset-svc python - --apply < scripts/migrations/0003-photo-rotation.py
  ```

  It makes the copies shown on pages again from the file as uploaded, which it never changes. It can be run again at any time. Someone who has seen a photo before may keep seeing the old copy until their browser's cache is cleared.
