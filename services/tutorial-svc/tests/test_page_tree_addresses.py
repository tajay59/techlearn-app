"""Regression tests for Security model TH-61 (report PSR-5): addresses that
authors type into blocks must not run script in a reader's session."""

import pytest
from pydantic import ValidationError

from models.addresses import check_tree_addresses, is_https, is_safe_link, video_embed
from models.page_tree import PageTreeIn


def tree(block_type: str, props: dict, nested: bool = False) -> dict:
    block = {
        "id": "b1",
        "type": block_type,
        "grid": {"x": 0, "y": 0, "w": 12, "h": 2},
        "display_order": 0,
        "props": props,
    }
    if nested:
        block = {
            "id": "tabs",
            "type": "tabs",
            "grid": {"x": 0, "y": 0, "w": 12, "h": 4},
            "display_order": 0,
            "props": {},
            "children": [block],
        }
    return {"schema_version": "1.0", "layout": [block]}


SCRIPT_ADDRESSES = [
    "javascript:alert(document.domain)",
    "JaVaScRiPt:alert(1)",
    "java\tscript:alert(1)",
    "  javascript:alert(1)",
    "\x01javascript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "vbscript:msgbox(1)",
]


# --- the confirmed attack: refused on save --------------------------------


@pytest.mark.parametrize("address", SCRIPT_ADDRESSES)
def test_video_with_script_address_is_refused(address):
    with pytest.raises(ValidationError, match="only YouTube and Vimeo"):
        PageTreeIn.model_validate(
            tree("video", {"source_type": "external", "embed_url": address})
        )


@pytest.mark.parametrize("address", SCRIPT_ADDRESSES)
@pytest.mark.parametrize(
    "block_type,prop",
    [
        ("button", "url"),
        ("hero", "cta_url"),
        ("hero", "cta2_url"),
        ("image", "href"),
    ],
)
def test_link_with_script_address_is_refused(block_type, prop, address):
    with pytest.raises(ValidationError, match="links must start with https://"):
        PageTreeIn.model_validate(tree(block_type, {prop: address}))


@pytest.mark.parametrize(
    "address", SCRIPT_ADDRESSES + ["#intro", "//cdn.example/f.pdf"]
)
@pytest.mark.parametrize("block_type", ["download", "pdf_viewer"])
def test_file_with_script_or_anchor_address_is_refused(block_type, address):
    with pytest.raises(ValidationError, match="files must come from"):
        PageTreeIn.model_validate(tree(block_type, {"src": address}))


@pytest.mark.parametrize(
    "address", ["https://example.com/notes.pdf", "/media/abc123?variant=original"]
)
def test_file_addresses_are_kept(address):
    PageTreeIn.model_validate(tree("pdf_viewer", {"src": address}))


def test_nested_block_is_checked():
    with pytest.raises(ValidationError):
        PageTreeIn.model_validate(
            tree("button", {"url": "javascript:alert(1)"}, nested=True)
        )


@pytest.mark.parametrize("prop", ["src", "embed_src"])
@pytest.mark.parametrize(
    "address", ["javascript:alert(1)", "http://sim.example/", "//sim.example/"]
)
def test_simulation_needs_https(prop, address):
    with pytest.raises(ValidationError, match="https:// address"):
        PageTreeIn.model_validate(tree("sim_physics", {prop: address}))


def test_simulation_https_is_kept():
    PageTreeIn.model_validate(
        tree("sim_electronics", {"src": "https://falstad.com/circuit/circuitjs.html"})
    )


def test_non_text_address_is_refused():
    with pytest.raises(ValidationError, match="must be text"):
        PageTreeIn.model_validate(tree("button", {"url": ["javascript:alert(1)"]}))


# --- what stays allowed ----------------------------------------------------


@pytest.mark.parametrize(
    "address",
    [
        "https://example.com/page?x=1#top",
        "/tracks/electronics",
        "/media/abc123",
        "#step-3",
        "",
    ],
)
def test_safe_links_are_kept(address):
    page = PageTreeIn.model_validate(tree("button", {"url": address}))
    assert page.layout[0].props["url"] == address


def test_scroll_button_keeps_its_block_id():
    page = PageTreeIn.model_validate(
        tree("button", {"action_type": "scroll", "url": "intro"})
    )
    assert page.layout[0].props["url"] == "intro"


def test_surrounding_spaces_are_trimmed():
    page = PageTreeIn.model_validate(
        tree("hero", {"cta_url": "  https://example.com/  "})
    )
    assert page.layout[0].props["cta_url"] == "https://example.com/"


def test_uploaded_video_ignores_a_leftover_embed_address():
    # The panel hides embed_url once the author picks an upload; the viewer ignores it.
    PageTreeIn.model_validate(
        tree(
            "video",
            {
                "source_type": "asset",
                "asset_id": "a1",
                "embed_url": "https://cdn.example/clip.mp4",
            },
        )
    )


def test_missing_and_null_addresses_are_fine():
    PageTreeIn.model_validate(tree("button", {}))
    PageTreeIn.model_validate(
        tree("video", {"source_type": "asset", "asset_id": "a1", "embed_url": None})
    )


@pytest.mark.parametrize(
    "address",
    [
        "http://example.com/",
        "//evil.example/",
        "/\\evil.example/",
        "mailto:a@example.com",
        "https:example.com",
        "https://",
        "ftp://example.com/",
        "https://example.com:99999/",
        "https://example.com:port/",
    ],
)
def test_other_schemes_and_other_sites_are_refused(address):
    assert not is_safe_link(address)


# --- video addresses: framed only from the two players ---------------------


@pytest.mark.parametrize(
    "address,framed",
    [
        (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ),
        (
            "https://youtu.be/dQw4w9WgXcQ?t=42",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?start=42",
        ),
        (
            "https://www.youtube.com/embed/dQw4w9WgXcQ?start=10",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?start=10",
        ),
        (
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ),
        (
            "https://youtube.com/shorts/dQw4w9WgXcQ",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ),
        ("https://vimeo.com/76979871", "https://player.vimeo.com/video/76979871"),
        (
            "https://vimeo.com/76979871/8272103f6e",
            "https://player.vimeo.com/video/76979871?h=8272103f6e",
        ),
        (
            "https://player.vimeo.com/video/76979871?h=8272103f6e&badge=0",
            "https://player.vimeo.com/video/76979871?h=8272103f6e",
        ),
    ],
)
def test_youtube_and_vimeo_are_framed_from_their_players(address, framed):
    assert video_embed(address) == framed
    PageTreeIn.model_validate(
        tree("video", {"source_type": "external", "embed_url": address})
    )


@pytest.mark.parametrize(
    "address",
    [
        "https://evil.example/embed/dQw4w9WgXcQ",
        "https://www.youtube.com.evil.example/embed/dQw4w9WgXcQ",
        "https://www.youtube.com/embed/short",
        'https://www.youtube.com/embed/dQw4w9WgXcQ"onload="x',
        "https://vimeo.com/not-a-number",
        "https://vimeo.com/\u0661\u0662\u0663",
        "https://youtu.be/dQw4w9WgXcQ?t=\u0664\u0662",
        "https://player.vimeo.com/video/76979871?h=zz<script>",
    ],
)
def test_other_video_addresses_are_refused(address):
    assert video_embed(address) in (
        None,
        "https://player.vimeo.com/video/76979871",
        "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
    )
    if video_embed(address) is None:
        with pytest.raises(ValidationError):
            PageTreeIn.model_validate(
                tree("video", {"source_type": "external", "embed_url": address})
            )


def test_non_ascii_start_time_is_dropped():
    assert (
        video_embed("https://youtu.be/dQw4w9WgXcQ?t=\u0664\u0662")
        == "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"
    )


def test_out_of_range_port_is_not_https():
    assert not is_https("https://example.com:99999/")


# --- stored trees (a version being restored) --------------------------------


def test_stored_tree_with_script_address_is_refused():
    layout = [
        {
            "id": "c",
            "type": "tabs",
            "props": {},
            "children": [
                {
                    "id": "b",
                    "type": "button",
                    "props": {"action_type": "url", "url": "javascript:alert(1)"},
                    "children": [],
                },
            ],
        }
    ]
    with pytest.raises(ValueError, match="button.url"):
        check_tree_addresses(layout)


def test_stored_tree_with_safe_addresses_passes():
    check_tree_addresses(
        [
            {
                "id": "a",
                "type": "video",
                "props": {
                    "source_type": "external",
                    "embed_url": "https://vimeo.com/76979871",
                },
            },
            {"id": "b", "type": "paragraph", "props": None},
            "not a block",
        ]
    )
