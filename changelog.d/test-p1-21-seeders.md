### Fixed

- Adding a font pairing twice at the same moment is refused the second time with "Pairing already exists" (`409`), where it could fail as a server error.
- `PUT /shop/products/{id}` refuses `null` for a detail every product has, such as its name (`422`). It used to be stored, and the shop's list then failed for everyone. The admin page never sends it.
- Home-page banners an admin saves in the moment settings-svc restarts are no longer overwritten when old picture addresses are updated.

### Changed

- The start-up seeding of settings-svc and shop-svc is tested with many workers racing, restarts and data already in place, and so are both services' routes. CI now holds their critical files at 90% coverage or more. (P1-21 step 3)
