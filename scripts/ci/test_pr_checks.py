"""Tests for pr_checks.py: python3 -m unittest discover -s scripts/ci -p 'test_pr_checks.py'"""

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pr_checks import (  # noqa: E402
    changelog_problems,
    needs_changelog,
    release_problems,
    title_problems,
)

HERE = os.path.dirname(os.path.abspath(__file__))


class TitleTest(unittest.TestCase):
    def test_good_titles(self):
        for t in (
            "fix(data): keep shared upload files",
            "feat(auth): store passwords with Argon2id, upgrading bcrypt at sign-in",
            "feat(ops): MongoDB 8.0, the first step to 9.0, with a step check in deploy.sh",
            "chore(release): v0.4.0",
            "fix: repair the unused AppHeader so newer vue-tsc accepts it",
            "feat(api)!: drop the old token route",
            "ci: check pull-request titles",
        ):
            self.assertEqual(title_problems(t), [], t)

    def test_no_type(self):
        self.assertTrue(title_problems("Hardening: API pages off in production"))
        self.assertTrue(title_problems("Error reports from every service"))

    def test_unknown_type(self):
        self.assertIn("isn't a type", title_problems("feature(auth): sign-in")[0])

    def test_missing_space_or_summary(self):
        self.assertTrue(title_problems("fix(data):keep files"))
        self.assertTrue(title_problems("fix(data): "))
        self.assertTrue(title_problems("fix(Data): keep files"))

    def test_full_stop(self):
        self.assertIn("full stop", title_problems("fix: keep files.")[0])

    def test_length(self):
        self.assertEqual(title_problems("fix: " + "a" * 72), [])
        self.assertIn("73 characters", title_problems("fix: " + "a" * 73)[0])


class ChangelogTest(unittest.TestCase):
    def test_docs_only_needs_none(self):
        self.assertFalse(
            needs_changelog(["docs/TRD.md", "README.md", "services/auth-svc/README.md"])
        )

    def test_code_needs_one(self):
        self.assertTrue(needs_changelog(["docs/TRD.md", "services/auth-svc/main.py"]))
        self.assertTrue(needs_changelog([".github/workflows/ci.yml"]))

    def test_code_with_changelog(self):
        self.assertEqual(
            changelog_problems(["CHANGELOG.md", "frontend/src/main.ts"], [], "tajay59"),
            [],
        )

    def test_code_without_changelog(self):
        self.assertTrue(changelog_problems(["frontend/src/main.ts"], [], "tajay59"))

    def test_label_skips(self):
        self.assertEqual(
            changelog_problems(["frontend/src/main.ts"], ["no-changelog"], "tajay59"),
            [],
        )

    def test_dependabot_skips(self):
        self.assertEqual(
            changelog_problems(["frontend/package.json"], [], "dependabot[bot]"), []
        )

    def test_code_with_fragment(self):
        self.assertEqual(
            changelog_problems(
                ["changelog.d/fix-x.md", "frontend/src/main.ts"], [], "tajay59"
            ),
            [],
        )

    def test_fragment_readme_or_other_file_is_no_entry(self):
        self.assertTrue(
            changelog_problems(
                ["changelog.d/README.md", "frontend/src/main.ts"], [], "tajay59"
            )
        )
        self.assertTrue(
            changelog_problems(
                ["changelog.d/notes.txt", "frontend/src/main.ts"], [], "tajay59"
            )
        )

    def test_api_changelog_is_not_the_changelog(self):
        self.assertTrue(
            changelog_problems(
                ["docs/api/CHANGELOG.md", "services/x/main.py"], [], "tajay59"
            )
        )


class ReleaseTest(unittest.TestCase):
    def test_release_with_leftovers_fails(self):
        self.assertIn(
            "fix-x.md", release_problems("chore(release): v0.11.0", ["fix-x.md"])[0]
        )

    def test_release_with_none_left_passes(self):
        self.assertEqual(release_problems("chore(release): v0.11.0", []), [])

    def test_other_pull_requests_may_leave_fragments(self):
        self.assertEqual(release_problems("feat(x): a thing", ["fix-x.md"]), [])


class CommandTest(unittest.TestCase):
    def run_check(self, which, **env):
        full = {**os.environ, **env}
        return subprocess.run(
            [sys.executable, os.path.join(HERE, "pr_checks.py"), which],
            env=full,
            capture_output=True,
            text=True,
        )

    def test_title_from_env_is_not_run(self):
        r = self.run_check(
            "title", PR_TITLE="fix: $(touch /tmp/x) `id`", PR_AUTHOR="someone"
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_title_fails_with_annotation(self):
        r = self.run_check("title", PR_TITLE="Bad title", PR_AUTHOR="someone")
        self.assertEqual(r.returncode, 1)
        self.assertIn("::error::", r.stdout)

    def test_dependabot_title_passes(self):
        r = self.run_check(
            "title",
            PR_TITLE="chore(deps): Bump the group with 8 updates.",
            PR_AUTHOR="dependabot[bot]",
        )
        self.assertEqual(r.returncode, 0)

    def test_changelog_env(self):
        r = self.run_check(
            "changelog",
            CHANGED_FILES="services/a/main.py\n",
            PR_LABELS='["bug"]',
            PR_AUTHOR="x",
        )
        self.assertEqual(r.returncode, 1)
        r = self.run_check(
            "changelog",
            CHANGED_FILES="services/a/main.py\n",
            PR_LABELS='["no-changelog"]',
            PR_AUTHOR="x",
        )
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
