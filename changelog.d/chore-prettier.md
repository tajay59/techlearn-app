### Changed

- The frontend is laid out by Prettier (no semicolons, single quotes, 100 columns): run `npm run format` before you push a frontend change; CI and pre-commit check it. ESLint gets `eslint-config-prettier`. Event handlers with more than one statement are arrow functions now, as Vue can't compile them once Prettier drops their semicolons. `.git-blame-ignore-revs` lists the reformatting commits, starting with the Python one. The built site is unchanged but for whitespace that isn't displayed. (CON-2 fixed; CONTRIBUTING CD-1, P1-24 steps 1 and 6)
