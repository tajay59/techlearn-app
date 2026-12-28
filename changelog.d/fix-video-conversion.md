### Upgrade

- After the deploy, go through the videos that were converted earlier. Without `--apply` it only lists them:

  ```bash
  docker exec -i -u 10001 techlearn-asset-svc python - < scripts/migrations/0011-converted-videos.py
  docker exec -i -u 10001 techlearn-asset-svc python - --apply < scripts/migrations/0011-converted-videos.py
  ```

### Changed

- Readers get a video once it is converted. Until then its place says to try again in a few minutes.
- A video that can't be converted tells its uploader what to do, instead of showing FFmpeg's output.

### Fixed

- Videos from phones and screen recorders (10-bit colour, 4:4:4, odd sizes) convert, and play in every browser. Upright videos keep up to 1080 × 1920.
- Long videos are no longer converted several times over, and a conversion that a restart cut off starts again by itself.
- Readers never get a converted video that is only half written.

### Security

- Converted videos no longer carry the camera's metadata.
