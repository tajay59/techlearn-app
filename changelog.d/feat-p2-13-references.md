### Changed

- **Capitals in an e-mail address make no difference.** `Ann@Example.org` and `ann@example.org` are one account: for signing in, signing up, resetting a password and inviting. Addresses are stored in small letters. (ACC-1)
- A default track that an admin deletes stays deleted. It came back at every restart.
- The address of a file follows a change of CDN. Older files kept the one from the day of their upload.
- Each service creates the database indexes of its own data, with new ones for the published list and the media library.

### Removed

- The *Mosquitto bridge* box in Admin › MQTT, which did nothing.
- `scripts/create-indexes.js`. The services create every index when they start.

### Upgrade

- After the deploy, with every service running, run the four migrations below in this order, each first without `--apply`, which only says what it would do. The site works the same before and after, and so does the previous release if you go back. After going back and forward again, run all four once more.
- First, `docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0006-author-references.py`: stores who wrote and reviewed a tutorial as a reference, not as text.
- Second, `docker exec -i techlearn-user-svc python - < scripts/migrations/0007-email-addresses.py`: stores addresses in small letters. It stops, and says which, if two accounts differ only in capitals. The capitals can't be brought back, except from a backup. After going back to the previous release, someone who typed capitals to sign in must type small letters.
- Third, `docker exec -i techlearn-user-svc python - < scripts/migrations/0008-surplus-indexes.py`: removes indexes that new ones replace.
- Fourth, `docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0009-leftover-fields.py`: removes fields that nothing uses.
