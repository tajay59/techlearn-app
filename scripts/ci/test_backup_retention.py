"""Tests of what scripts/backup/techlearn-backup.sh keeps and removes:
python3 -m unittest discover -s scripts/ci -p 'test_backup_retention.py'

They run the script itself on a folder of made-up runs. docker, age and date
are stand-ins, so nothing is backed up and the time is the test's.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "backup" / "techlearn-backup.sh"

STAND_INS = {
    "docker": '#!/bin/sh\ncase "$*" in *mongodump*) exit "$DUMP_EXIT" ;; *"du -sb"*) echo "1 x" ;; esac\n',
    "age": '#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\ncat > "$2"\n',
    "date": '#!/bin/sh\ncase "$*" in *%Y%m%dT*) echo "$NOW" ;; *) echo now ;; esac\n',
}


class RetentionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.runs = self.root / "runs"
        for folder in ("bin", "app", "runs"):
            (self.root / folder).mkdir()
        for name, text in STAND_INS.items():
            (self.root / "bin" / name).write_text(text)
            (self.root / "bin" / name).chmod(0o755)
        (self.root / "app" / ".env").write_text("A=1\n")
        (self.root / "recipients").write_text("age1example\n")

    def backup(self, now, existing, *, dump_exit=0, **settings):
        """Make these runs, back up at this time; the exit code and what is there after."""
        for name in existing:
            (self.runs / name).mkdir()
        done = subprocess.run(
            ["bash", str(SCRIPT)],
            capture_output=True,
            text=True,
            env={
                "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}",
                "TECHLEARN_DIR": str(self.root / "app"),
                "BACKUP_DIR": str(self.runs),
                "AGE_RECIPIENTS": str(self.root / "recipients"),
                "PULL_GROUP": "no-such-group",
                "MIN_FREE_GB": "0",
                "NOW": now,
                "DUMP_EXIT": str(dump_exit),
                **settings,
            },
        )
        return done.returncode, sorted(p.name for p in self.runs.iterdir())

    def test_a_day_of_deploys_keeps_the_nights_before_it(self):
        nights = [f"202612{day}T021500Z" for day in range(14, 22)]
        deploys = [
            f"20261222T{time}Z" for time in ("015957", "021029", "023030", "030520")
        ]
        code, left = self.backup("20261222T132219Z", nights + deploys)
        self.assertEqual(code, 0)
        # The 2 newest are both of the 22nd; then the six nights before it.
        self.assertEqual(left, [*nights[2:], "20261222T030520Z", "20261222T132219Z"])

    def test_a_day_without_a_backup_does_not_count(self):
        days = ("01", "03", "04", "10", "11", "12", "20", "21")
        existing = [f"202612{day}T021500Z" for day in days]
        code, left = self.backup("20261222T021500Z", existing)
        self.assertEqual(code, 0)
        self.assertEqual(left, [*existing[2:], "20261222T021500Z"])

    def test_the_settings_change_it(self):
        existing = [
            "20261220T021500Z",
            "20261221T021500Z",
            "20261222T021500Z",
            "20261222T030000Z",
        ]
        code, left = self.backup(
            "20261222T040000Z", existing, KEEP_DAYS="2", KEEP_NEWEST="3"
        )
        self.assertEqual(code, 0)
        self.assertEqual(left, [*existing[1:], "20261222T040000Z"])

    def test_a_folder_that_is_not_a_run_stays(self):
        others = ["20250101-before-the-move", "notes"]
        nights = [f"202612{day}T021500Z" for day in range(10, 22)]
        code, left = self.backup("20261222T021500Z", others + nights)
        self.assertEqual(code, 0)
        self.assertEqual(left, [others[0], *nights[-6:], "20261222T021500Z", others[1]])

    def test_settings_that_keep_nothing_are_refused(self):
        existing = ["20261221T021500Z"]
        for bad in ({"KEEP_DAYS": "0"}, {"KEEP_DAYS": "seven"}, {"KEEP_NEWEST": "-1"}):
            with self.subTest(bad):
                code, left = self.backup("20261222T021500Z", existing, **bad)
                self.assertEqual(code, 1)
                self.assertEqual(left, ["20261221T021500Z"])
                existing = []

    def test_a_failed_backup_removes_nothing(self):
        nights = [f"202612{day}T021500Z" for day in range(10, 22)]
        code, left = self.backup("20261222T021500Z", nights, dump_exit=3)
        self.assertNotEqual(code, 0)
        self.assertEqual(left, nights)


if __name__ == "__main__":
    unittest.main()
