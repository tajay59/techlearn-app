### Changed

- Deleting an account in Admin › Users also deletes the person's reading progress, notifications and the records of e-mails sent to them. The tutorials they wrote keep their status, so published ones stay with readers, where they used to be archived. The confirmation says so. (Data Schema 13.3, D-2)
- Notifications are deleted after 12 months, and the records of sent e-mails after 90 days. MongoDB does both by itself from the first start of this release. (Data Schema D-4)
