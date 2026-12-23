"""The name kept for an upload, from the one the browser sent."""

import pytest

from utils.sanitise import sanitise_filename


@pytest.mark.parametrize(
    ("sent", "kept"),
    [
        ("Bench photo.png", "Bench photo.png"),
        ("../../etc/passwd", "passwd"),
        ("/var/log/a.pdf", "a.pdf"),
        (" ..hidden.png", "hidden.png"),
        ("a\x00b\x07\n.png", "ab.png"),
        ("x" * 300, "x" * 255),
        (None, "upload"),
        ("", "upload"),
        ("...", "upload"),
    ],
)
def test_only_a_plain_name_is_kept(sent, kept):
    assert sanitise_filename(sent) == kept
