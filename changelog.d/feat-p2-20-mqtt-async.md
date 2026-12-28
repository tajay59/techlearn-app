### Fixed

- The video upload limit in Admin › Settings is applied. It was saved, but uploads were checked against the server's own setting. The largest value is 2000 MB, a little under what the site lets through. (MED-3)

### Upgrade

- Before the deploy, look at the video upload limit in Admin › Settings: it starts to count now.
