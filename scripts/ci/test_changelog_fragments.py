"""Tests for changelog_fragments.py: python3 -m unittest discover -s scripts/ci -p 'test_changelog_fragments.py'"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from changelog_fragments import collect, parse, render  # noqa: E402

CHANGELOG = """# Changelog

Intro.

## [Unreleased]

### Fixed

- An old fix, written by hand.

## [0.1.0] - 2026-01-01

### Added

- The first release.
"""


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


class ParseTest(unittest.TestCase):
    def test_good(self):
        s, bad = parse(
            "### Added\n\n- One.\n- Two,\n  over two lines.\n\n### Fixed\n\n- Three.\n"
        )
        self.assertEqual(bad, [])
        self.assertEqual(
            s, {"Added": ["- One.", "- Two,\n  over two lines."], "Fixed": ["- Three."]}
        )

    def test_upgrade_with_numbered_steps(self):
        s, bad = parse("### Upgrade\n\n- Do this:\n  1. First.\n  2. Then.\n")
        self.assertEqual(bad, [])
        self.assertEqual(s["Upgrade"], ["- Do this:\n  1. First.\n  2. Then."])

    def test_unknown_heading(self):
        self.assertIn("isn't a heading", parse("### Improved\n\n- X.\n")[1][0])

    def test_only_a_release_says_it_deploys_by_itself(self):
        _, problems = parse("### Upgrade\n\n- **Deploys by itself.** Nothing to do.\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("only the release pull request", problems[0])

    def test_text_before_heading(self):
        self.assertIn("before the first heading", parse("- X.\n")[1][0])

    def test_not_a_bullet(self):
        self.assertIn("bullet", parse("### Added\n\nJust a sentence.\n")[1][0])

    def test_empty_heading_and_file(self):
        self.assertIn("no bullet", parse("### Added\n")[1][0])
        self.assertIn("empty", parse("\n\n")[1][0])

    def test_heading_twice(self):
        self.assertIn("twice", parse("### Added\n\n- A.\n\n### Added\n\n- B.\n")[1][0])

    def test_render_orders_headings(self):
        self.assertEqual(
            render({"Fixed": ["- F."], "Upgrade": ["- U."]}),
            "### Upgrade\n\n- U.\n\n### Fixed\n\n- F.\n\n",
        )


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "changelog.d").mkdir()
        (self.root / "changelog.d" / "README.md").write_text(
            "How to write one.\n", encoding="utf-8"
        )
        (self.root / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name: str, text: str, when: int) -> None:
        (self.root / "changelog.d" / name).write_text(text, encoding="utf-8")
        git(self.root, "add", "-A")
        env = {
            **os.environ,
            "GIT_COMMITTER_DATE": f"{when} +0000",
            "GIT_AUTHOR_DATE": f"{when} +0000",
        }
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@example.invalid",
                "commit",
                "-qm",
                name,
            ],
            cwd=self.root,
            check=True,
            capture_output=True,
            env=env,
        )

    def test_collect_keeps_hand_entries_orders_by_age_and_deletes(self):
        self.add("zz-old.md", "### Added\n\n- Older.\n", 1_700_000_000)
        self.add(
            "aa-new.md",
            "### Added\n\n- Newer.\n\n### Fixed\n\n- A new fix.\n",
            1_700_000_100,
        )
        collect(self.root)
        text = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        unreleased = text.split("## [Unreleased]\n", 1)[1].split("## [0.1.0]", 1)[0]
        self.assertEqual(
            unreleased,
            "\n### Added\n\n- Older.\n- Newer.\n\n### Fixed\n\n- An old fix, written by hand.\n- A new fix.\n\n",
        )
        self.assertIn(
            "## [0.1.0] - 2026-01-01\n\n### Added\n\n- The first release.\n", text
        )
        self.assertEqual(
            sorted(p.name for p in (self.root / "changelog.d").iterdir()), ["README.md"]
        )

    def test_bad_fragment_changes_nothing(self):
        self.add("bad.md", "### Improved\n\n- X.\n", 1_700_000_000)
        with self.assertRaises(ValueError):
            collect(self.root)
        self.assertEqual(
            (self.root / "CHANGELOG.md").read_text(encoding="utf-8"), CHANGELOG
        )
        self.assertTrue((self.root / "changelog.d" / "bad.md").exists())

    def test_nothing_to_collect(self):
        collect(self.root)
        self.assertEqual(
            (self.root / "CHANGELOG.md").read_text(encoding="utf-8"), CHANGELOG
        )


if __name__ == "__main__":
    unittest.main()
