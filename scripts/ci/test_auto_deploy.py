"""Tests of scripts/deploy/auto-deploy.sh (ADR-0032): when it deploys, when it
leaves a release to a person, and how it goes back.

A throw-away "GitHub" repository with version tags and a server checkout are
real; deploy.sh and the site's checks are small stand-ins that record what they
were asked, and fail when the test says so.

    python3 -m unittest discover -s scripts/ci -p 'test_auto_deploy.py'
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/deploy/auto-deploy.sh"
RELEASE_VERSION = ROOT / "scripts/ci/release_version.sh"
WAIT = ROOT / "scripts/ci/wait_for_deploy.sh"
MARK = "- **Deploys by itself.** Nothing to do."

# Stands in for deploy.sh. FAIL_<version> (dots as _) is "before" (stops before
# changing anything), "after" (fails once the version changed) or "cut" (the
# whole run is killed after the version changed).
FAKE_DEPLOY = r"""#!/usr/bin/env bash
set -eu
v=$1; cur=$(sed -n 's/^TECHLEARN_TAG=//p' .env)
echo "deploy $*" >> "$CALLS"
how=FAIL_${v//./_}; how=${!how:-}
[ "$how" != before ] || exit 1
git checkout -q --detach "v$v"
sed -i "s/^TECHLEARN_TAG=.*/TECHLEARN_TAG=$v/" .env
[ "$how" != cut ] || { kill -9 "$PPID"; exit 1; }
result=ok; [ "$how" != after ] || result=failed
echo "2027-01-01T00:00:00Z ${DEPLOY_BY:-root} deploy $cur $v $result 1s" >> "$DEPLOY_LOG"
[ "$result" = ok ]
"""
# Stands in for verify_prod_readonly.sh: fails while the version in SITE_BAD runs.
FAKE_VERIFY = r"""#!/usr/bin/env bash
v=$(sed -n 's/^TECHLEARN_TAG=//p' .env)
echo "verify $1 $v" >> "$CALLS"
[ "$v" != "${SITE_BAD:-}" ] || { echo "FAIL  the home page"; exit 1; }
"""
# /version.json of the "site": the commit the checkout is on.
FAKE_CURL = r"""#!/usr/bin/env bash
[ -z "${SITE_OLD:-}" ] || { echo '{"commit":"0000000000000000000000000000000000000000"}'; exit 0; }
printf '{"commit":"%s"}\n' "$(git -C "$AUTO_ROOT" rev-parse HEAD)"
"""


def sh(*args: str, cwd: Path) -> str:
    return subprocess.run(
        args, cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


@unittest.skipUnless(
    sys.platform == "linux" and shutil.which("flock"), "needs Linux and flock"
)
class AutoDeployTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.github, self.server = self.tmp / "github", self.tmp / "server"
        self.github.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.org")
        for path, text in {
            "scripts/deploy/deploy.sh": FAKE_DEPLOY,
            "scripts/verify_prod_readonly.sh": FAKE_VERIFY,
        }.items():
            (self.github / path).parent.mkdir(parents=True, exist_ok=True)
            (self.github / path).write_text(text)
        self.entries: list[str] = []
        self.release("1.0.0", MARK)
        sh("git", "clone", "-q", str(self.github), str(self.server), cwd=self.tmp)
        sh("git", "checkout", "-q", "--detach", "v1.0.0", cwd=self.server)
        (self.server / ".env").write_text(
            "TECHLEARN_TAG=1.0.0\nPUBLIC_BASE_URL=https://site.test\n"
        )
        self.conf, self.state = self.tmp / "conf", self.tmp / "state"
        self.conf.mkdir()
        (self.conf / "auto.env").write_text("AUTO_DEPLOY=on\n")
        self.calls, self.log = self.tmp / "calls", self.tmp / "deploy.log"
        self.calls.touch()
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "curl").write_text(FAKE_CURL)
        (bin_dir / "curl").chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "CALLS": str(self.calls),
            "AUTO_ROOT": str(self.server),
            "AUTO_CONF_DIR": str(self.conf),
            "AUTO_STATE_DIR": str(self.state),
            "AUTO_CHECK_PAUSE": "0",
            "AUTO_TRIES": "3",
            "DEPLOY_LOG": str(self.log),
            "DEPLOY_LOCK": str(self.tmp / "deploy.lock"),
        }

    def git(self, *args: str) -> str:
        return sh("git", *args, cwd=self.github)

    def release(self, version: str, upgrade: str = "", *, tag: bool = True) -> None:
        section = f"### Upgrade\n\n{upgrade}\n\n" if upgrade else ""
        self.entries.insert(
            0, f"## [{version}] - 2027-01-01\n\n{section}### Added\n\n- A thing.\n"
        )
        (self.github / "CHANGELOG.md").write_text(
            "# Changelog\n\n## [Unreleased]\n\n" + "\n".join(self.entries)
        )
        self.git("add", "-A")
        self.git("commit", "-qm", f"chore(release): v{version}")
        if tag:
            self.git("tag", "-a", f"v{version}", "-m", version)

    def run_once(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            env={**self.env, **env},
            cwd=self.tmp,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def deploys(self) -> list[str]:
        return [
            line.removeprefix("deploy ")
            for line in self.calls.read_text().splitlines()
            if line.startswith("deploy ")
        ]

    def running(self) -> str:
        return (
            (self.server / ".env")
            .read_text()
            .splitlines()[0]
            .removeprefix("TECHLEARN_TAG=")
        )

    # --- it deploys -----------------------------------------------------------

    def test_a_marked_release_is_deployed_once_and_logged_as_auto(self):
        self.release("1.1.0", MARK)
        first = self.run_once()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("1.1.0 is live", first.stdout)
        self.run_once()
        self.assertEqual(self.deploys(), ["1.1.0 --yes"])
        self.assertIn(" auto deploy 1.0.0 1.1.0 ok", self.log.read_text())

    def test_the_newest_of_several_marked_releases_is_deployed(self):
        for version in ("1.9.0", "1.10.0"):
            self.release(version, MARK)
        self.run_once()
        self.assertEqual(self.deploys(), ["1.10.0 --yes"])

    # --- it leaves it to a person ---------------------------------------------

    def test_nothing_newer_does_nothing(self):
        self.assertEqual(self.run_once().returncode, 0)
        self.assertEqual(self.deploys(), [])

    def test_off_and_paused_do_nothing(self):
        self.release("1.1.0", MARK)
        for text in ("AUTO_DEPLOY=off\n", "", "#AUTO_DEPLOY=on\n"):
            (self.conf / "auto.env").write_text(text)
            self.assertEqual(self.run_once().returncode, 0)
        (self.conf / "auto.env").unlink()
        self.assertEqual(self.run_once().returncode, 0)
        (self.conf / "auto.env").write_text("AUTO_DEPLOY=on\n")
        (self.conf / "paused").touch()
        self.assertEqual(self.run_once().returncode, 0)
        self.assertEqual(self.deploys(), [])
        (self.conf / "paused").unlink()
        self.run_once()
        self.assertEqual(self.deploys(), ["1.1.0 --yes"])

    def test_a_release_without_the_mark_waits_and_says_so_once(self):
        self.release("1.1.0", "- Run the data script first.")
        first, second = self.run_once(), self.run_once()
        self.assertIn("waits for a person", first.stdout)
        self.assertEqual((second.returncode, second.stdout), (0, ""))
        self.assertEqual(self.deploys(), [])

    def test_a_skipped_release_without_the_mark_holds_the_newer_one(self):
        self.release("1.1.0", "- Run the data script first.")
        self.release("1.2.0", MARK)
        self.assertIn("for 1.1.0.", self.run_once().stdout)
        self.assertEqual(self.deploys(), [])

    def test_the_mark_counts_only_as_a_bullet_under_upgrade(self):
        self.release("1.1.0", "- Not this one: **Deploys by itself.** is missing.")
        self.entries[0] += f"\n### Changed\n\n{MARK}\n"
        self.release("1.2.0", MARK)
        self.assertIn("for 1.1.0.", self.run_once().stdout)

    def test_a_tag_that_is_not_on_main_is_ignored(self):
        self.git("checkout", "-qb", "side")
        self.release("9.0.0", MARK)
        self.git("checkout", "-q", "main")
        self.run_once()
        self.assertEqual(self.deploys(), [])

    def test_a_moved_tag_stops_everything(self):
        self.release("1.1.0", "- By hand.")
        self.run_once()
        self.release("1.2.0", MARK)
        self.git("tag", "-fa", "v1.1.0", "-m", "moved")
        result = self.run_once()
        self.assertEqual(result.returncode, 1)
        self.assertIn("tag was moved", result.stderr)
        self.assertEqual(self.deploys(), [])

    def test_a_version_someone_took_back_is_not_deployed_again(self):
        self.release("1.1.0", MARK)
        self.log.write_text(
            "2027-01-01T00:00:00Z root deploy 1.0.0 1.1.0 ok 1s\n"
            "2027-01-01T01:00:00Z root rollback 1.1.0 1.0.0 ok 1s\n"
        )
        self.run_once()
        self.assertEqual(self.deploys(), [])

    def test_it_stays_away_while_someone_deploys(self):
        self.release("1.1.0", MARK)
        lock = self.tmp / "deploy.lock"
        with subprocess.Popen(
            ["flock", str(lock), "sh", "-c", "echo held; read x"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as holder:
            assert holder.stdout is not None and holder.stdin is not None
            holder.stdout.readline()
            self.assertEqual(self.run_once().returncode, 0)
            holder.stdin.write("\n")
        self.assertEqual(self.deploys(), [])

    # --- it goes back ---------------------------------------------------------

    def test_a_deploy_that_fails_is_taken_back_and_not_tried_again(self):
        self.release("1.1.0", MARK)
        first = self.run_once(FAIL_1_1_0="after")
        self.assertEqual(first.returncode, 1)
        self.assertIn("1.0.0 runs again", first.stderr)
        self.assertEqual(self.run_once().returncode, 0)
        self.assertEqual(self.deploys(), ["1.1.0 --yes", "1.0.0 --no-backup --yes"])
        self.assertEqual(self.running(), "1.0.0")

    def test_a_site_that_fails_its_checks_is_taken_back(self):
        self.release("1.1.0", MARK)
        result = self.run_once(SITE_BAD="1.1.0")
        self.assertEqual((result.returncode, self.running()), (1, "1.0.0"))
        self.assertIn("FAIL  the home page", result.stdout)
        self.assertEqual(
            self.calls.read_text().count("verify https://site.test 1.1.0"), 3
        )

    def test_a_site_that_still_serves_another_commit_is_taken_back(self):
        self.release("1.1.0", MARK)
        self.assertEqual(self.run_once(SITE_OLD="1").returncode, 1)
        self.assertEqual(self.running(), "1.0.0")

    def test_the_release_after_a_failed_one_is_deployed(self):
        self.release("1.1.0", MARK)
        self.run_once(FAIL_1_1_0="after")
        self.release("1.1.1", MARK)
        self.assertEqual(self.run_once().returncode, 0)
        self.assertEqual(self.running(), "1.1.1")

    def test_when_going_back_fails_too_it_says_so_and_stops(self):
        self.release("1.1.0", MARK)
        result = self.run_once(FAIL_1_1_0="after", FAIL_1_0_0="after")
        self.assertIn("needs a person now", result.stderr)
        calls = len(self.deploys())
        self.run_once()
        self.assertEqual(len(self.deploys()), calls)

    def test_a_deploy_that_changed_nothing_is_tried_a_few_times(self):
        self.release("1.1.0", MARK)
        codes = [self.run_once(FAIL_1_1_0="before").returncode for _ in range(5)]
        self.assertEqual(codes, [1, 1, 1, 0, 0])
        self.assertEqual(self.deploys(), ["1.1.0 --yes"] * 3)
        self.assertEqual(self.running(), "1.0.0")

    def test_a_deploy_that_changed_nothing_succeeds_at_a_later_look(self):
        self.release("1.1.0", MARK)
        self.assertEqual(self.run_once(FAIL_1_1_0="before").returncode, 1)
        self.assertEqual(self.run_once().returncode, 0)
        self.assertEqual(self.running(), "1.1.0")

    def test_a_run_that_was_cut_off_is_finished(self):
        self.release("1.1.0", MARK)
        self.run_once(FAIL_1_1_0="cut")
        self.assertEqual(self.running(), "1.1.0")
        self.assertIn("was cut off", self.run_once("--status").stdout)
        result = self.run_once()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1.1.0 is live", result.stdout)

    def test_a_run_that_was_cut_off_and_is_broken_goes_back(self):
        self.release("1.1.0", MARK)
        self.run_once(FAIL_1_1_0="cut")
        self.assertEqual(self.run_once(FAIL_1_1_0="after").returncode, 1)
        self.assertEqual(self.running(), "1.0.0")

    # --- what it says ---------------------------------------------------------

    def test_status_changes_nothing(self):
        self.release("1.1.0", MARK)
        self.assertIn("1.1.0 would be deployed", self.run_once("--status").stdout)
        (self.conf / "auto.env").unlink()
        self.assertIn("switched off", self.run_once("--status").stdout)
        self.assertEqual(self.deploys(), [])

    def test_waits_names_an_entry_that_is_missing(self):
        changelog = str(self.github / "CHANGELOG.md")
        self.assertEqual(self.run_once("--waits", changelog, "", "1.0.0").stdout, "")
        self.assertEqual(
            self.run_once("--waits", changelog, "", "7.0.0").stdout, "7.0.0\n"
        )


@unittest.skipUnless(sys.platform == "linux", "needs Linux")
class ReleaseVersionTest(unittest.TestCase):
    def subject(self, text: str) -> str:
        return sh("bash", str(RELEASE_VERSION), "subject", text, cwd=ROOT)

    def test_only_a_release_commit_has_a_version(self):
        self.assertEqual(self.subject("chore(release): v0.16.0 (#140)"), "0.16.0")
        self.assertEqual(
            self.subject("chore(release): v0.16.0\n\n* chore: x"), "0.16.0"
        )
        for other in (
            "feat: chore(release): v0.16.0",
            "chore(release): v0.16",
            "chore(release): v0.16.0-rc.1 (#1)",
            "chore(release): v0.16.0; rm -rf / (#1)",
            "docs: explain releases\n\nchore(release): v0.16.0",
        ):
            self.assertEqual(self.subject(other), "", other)

    def test_the_tag_is_pushed_once_and_never_moved(self):
        with tempfile.TemporaryDirectory() as tmp:
            remote, work = Path(tmp) / "remote.git", Path(tmp) / "work"
            sh("git", "init", "-q", "--bare", str(remote), cwd=Path(tmp))
            sh("git", "init", "-q", "-b", "main", str(work), cwd=Path(tmp))
            commit = (
                "git",
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@example.org",
                "commit",
                "-q",
                "--allow-empty",
                "-m",
                "x",
            )
            sh(*commit, cwd=work)
            one = sh("git", "rev-parse", "HEAD", cwd=work)
            sh(*commit, cwd=work)
            two = sh("git", "rev-parse", "HEAD", cwd=work)
            sh("git", "remote", "add", "origin", str(remote), cwd=work)

            def tag(commit_id: str) -> int:
                return subprocess.run(
                    ["bash", str(RELEASE_VERSION), "tag", "1.0.0", commit_id],
                    cwd=work,
                    capture_output=True,
                    check=False,
                ).returncode

            self.assertEqual([tag(one), tag(one), tag(two)], [0, 0, 1])
            self.assertEqual(sh("git", "rev-parse", "v1.0.0^{commit}", cwd=remote), one)


@unittest.skipUnless(
    sys.platform == "linux" and shutil.which("curl"), "needs Linux and curl"
)
class WaitForDeployTest(unittest.TestCase):
    OLD, NEW = "a" * 40, "b" * 40

    def wait(
        self, *answers: str, minutes: str = "1"
    ) -> subprocess.CompletedProcess[str]:
        """Wait for NEW on a site that gives these answers in turn, then the last one."""
        left = list(answers)

        class Site(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                body = left.pop(0) if len(left) > 1 else left[0]
                self.send_response(200 if body else 502)
                self.end_headers()
                self.wfile.write(body.encode())

            def log_message(self, format: str, *args: object) -> None:
                pass

        server = HTTPServer(("127.0.0.1", 0), Site)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return subprocess.run(
            [
                "bash",
                str(WAIT),
                f"http://127.0.0.1:{server.server_port}",
                self.NEW,
                minutes,
            ],
            env={**os.environ, "WAIT_PAUSE": "0.1"},
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def test_it_waits_through_the_old_version_and_the_restart(self):
        old, new = (f'{{"commit":"{c}"}}\n' for c in (self.OLD, self.NEW))
        result = self.wait("<!doctype html>", old, old, "", new)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count(self.OLD), 1)

    def test_it_fails_when_the_release_does_not_arrive(self):
        result = self.wait(f'{{"commit":"{self.OLD}"}}', minutes="0")
        self.assertEqual(result.returncode, 1)
        self.assertIn("didn't reach the live site", result.stdout)

    def test_it_needs_an_address(self):
        result = subprocess.run(
            ["bash", str(WAIT), "", self.NEW, "0"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("PRODUCTION_URL", result.stdout)


if __name__ == "__main__":
    unittest.main()
