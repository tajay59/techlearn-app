### Changed

- Every Python file is laid out by `ruff format`, and ruff now also sorts imports (`I`) and asks for the current Python's syntax (`UP`, target Python 3.15); CI and pre-commit check both. The reformatting commit is listed in `.git-blame-ignore-revs`. Before you push a Python change, run `ruff format`. (CON-3 fixed; CONTRIBUTING CD-1, P1-24 steps 5 and 8)
