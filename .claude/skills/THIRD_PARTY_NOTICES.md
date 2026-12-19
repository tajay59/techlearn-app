# Third-party skills

These skills were copied from public repositories on 2026-12-15 after review. To update one, download the newer version, review what changed, and replace the folder.

| Skill folder(s) | Source | Commit | License |
|---|---|---|---|
| `design-taste-frontend` | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) `skills/taste-skill` | `952435f63acece7d2fcb4b4d3c1786c1c43603e0` | MIT |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) `.claude/skills/impeccable` | `9e3373e38ace4169a5c1f32fea6f0978a1dc2555` | Apache-2.0 (`impeccable/LICENSE`, `impeccable/NOTICE.md`) |
| `web-design-guidelines` | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) `skills/web-design-guidelines` | `18e8440f8e9eebe072fe1617bf19af957e942a97` | MIT (stated in the repo README) |
| `writing-guidelines` | SKILL.md from [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) `skills/writing-guidelines`, rules from [vercel-labs/writing-guidelines](https://github.com/vercel-labs/writing-guidelines) | `18e8440f8e9eebe072fe1617bf19af957e942a97` / `83e2316b034cf572400513538e4e4da01c4cc742` | MIT |
| `animate`, `animation-performance`, `animation-vocabulary`, `apple-design`, `ask-emil`, `break-ui`, `choreograph`, `emil-design-eng`, `find-animation-opportunities`, `fix-layout-shift`, `gestures`, `improve-animations`, `interrupt-ui`, `learn-taste`, `mobile-native`, `pick-ui-library`, `prototype`, `remove-animations`, `review-animations` | [emilkowalski/skills](https://github.com/emilkowalski/skills) `skills/*` | `8660acef2380863cd8a6f40febd208e4f396d0d2` | MIT |
| `design-md-library/designs` | [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md) `design-md/*/DESIGN.md` | `f263c872e7ca1d41581cfee762df0017ce9018cc` | MIT (`design-md-library/LICENSE`) |

## Installed per machine: `design-taste-frontend`

taste-skill is 39 MB, mostly images, so it's kept out of git (`.gitignore`) and installed on each machine that wants it. To install it, copy the reviewed commit into this folder:

```sh
git clone https://github.com/Leonxlnx/taste-skill.git /tmp/taste-skill
git -C /tmp/taste-skill checkout 952435f63acece7d2fcb4b4d3c1786c1c43603e0
cp -r /tmp/taste-skill/skills/taste-skill .claude/skills/design-taste-frontend
```

The folder must be named `design-taste-frontend`, because its hook looks for its script at that path.

## Local changes

- **`writing-guidelines`:** upstream fetches its rules from the `main` branch on every run. This copy bundles a snapshot pinned by commit and SHA-256, and lists the rules that only apply to Vercel's docs.
- **`design-md-library`:** `SKILL.md` was written for this project to make the DESIGN.md collection usable as a skill. Only the `DESIGN.md` files were copied, not the per-folder READMEs.
- **Left out of emilkowalski/skills:** `write-swift`, `animate-expo` and `ask-sonner`, which cover Swift, React Native and a React-only library.

## What runs code

- **`design-taste-frontend`:**
  - It registers a `Stop` hook (`scripts/gate.mjs`) that is active while the skill is in use.
  - The hook does nothing unless a taste-skill page build is open (`.taste-skill/build.json`). While one is open, it can block a turn from ending until the page passes its checks, for at most a few rounds.
  - Its scripts run headless Chrome or Edge on 127.0.0.1.
  - They download stand-in photographs from Wikimedia Commons and picsum.photos, and fonts or libraries from Google Fonts and jsDelivr.
  - It needs Node 22+.
- **`impeccable`:**
  - `scripts/impeccable` (`impeccable.cmd` on Windows) runs a compiled engine.
  - On first use it downloads `impeccable-<os>-<arch>` from the pbakaus/impeccable GitHub releases into `~/.impeccable/bin/`, and refuses any file whose SHA-256 doesn't match `scripts/engine-checksums.txt`.

## License texts

### Leonxlnx/taste-skill

```text
MIT License

Copyright (c) 2026 Leonxlnx

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### emilkowalski/skills

```text
MIT License

Copyright (c) 2026 Emil Kowalski

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### voltagent/awesome-design-md

```text
MIT License

Copyright (c) 2026 VoltAgent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### vercel-labs/writing-guidelines

```text
MIT License

Copyright (c) 2026 Vercel Labs

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### vercel-labs/agent-skills

The repository's README states the license as MIT; it ships no LICENSE file.
