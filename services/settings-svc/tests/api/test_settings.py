"""The settings, theme, banner and font pairing routes: who may change what, and
that readers see a change at once although the theme and banners are cached."""

import json
from pathlib import Path

import pytest
from bson import ObjectId
from redis.exceptions import ConnectionError as RedisConnectionError

from db.redis import get_redis
from models.theme import (
    DEFAULT_THEME,
    FONTS,
    INK,
    RADII,
    SURFACE_LIGHT,
    SURFACES_DARK,
    WHITE,
)
from services.seeder import _default_banners, _default_settings

pytestmark = pytest.mark.asyncio

SETTINGS = "/api/v1/settings"
PAIRS = "/api/v1/font-pairings"
NOT_ADMINS = ("editor", "author", "viewer", "student")
# What the theme accepts, shared with the web app's own tests.
RULES = json.loads(
    (Path(__file__).parents[4] / "tests/contracts/theme.json").read_text("utf-8")
)
SLIDES = [{**b, "title": f"Slide {n}"} for n, b in enumerate(_default_banners())]


@pytest.fixture
def admin(tokens):
    return tokens.user("admin")


async def a_pair(api) -> dict:
    return (await api.get(PAIRS)).json()[0]


# ---------------------------------------------------------------- who may change what


async def test_only_an_admin_reads_all_settings_or_changes_anything(api, db, tokens):
    pair_url = f"{PAIRS}/{(await a_pair(api))['id']}"
    admin_only = [
        ("GET", SETTINGS, None),
        ("PUT", SETTINGS, {"site_name": "Taken over"}),
        ("PUT", f"{SETTINGS}/banners", SLIDES),
        ("POST", PAIRS, {"font_a": "A", "font_b": "B", "score": 1}),
        ("PATCH", pair_url, {"score": 1}),
        ("DELETE", pair_url, None),
    ]
    before = (
        await db.platform_settings.find().to_list(),
        await db.font_pairings.find().sort("_id").to_list(),
    )
    for method, url, body in admin_only:
        r = await api.request(method, url, json=body)
        assert r.status_code == 401, (method, url)
        for role in NOT_ADMINS:
            headers = tokens.user(role).headers
            r = await api.request(method, url, json=body, headers=headers)
            assert r.status_code == 403, (method, url, role)
    after = (
        await db.platform_settings.find().to_list(),
        await db.font_pairings.find().sort("_id").to_list(),
    )
    assert after == before


async def test_anyone_reads_the_theme_the_banners_and_the_pairs(api):
    for _ in range(2):  # from the database, then from the cache
        r = await api.get(f"{SETTINGS}/theme")
        assert (r.status_code, r.json()) == (200, _default_settings()["theme"])
        r = await api.get(f"{SETTINGS}/banners")
        assert (r.status_code, r.json()) == (200, _default_banners())
    r = await api.get(PAIRS)
    assert r.status_code == 200
    assert set(r.json()[0]) == {"id", "font_a", "font_b", "score"}


# ---------------------------------------------------------------- settings and theme


async def test_a_theme_change_keeps_the_other_colours_and_shows_at_once(
    api, admin, kafka_events
):
    before = (await api.get(f"{SETTINGS}/theme")).json()  # and now cached
    change = {"theme": {"brand_primary": "#0b5fff"}}
    r = await api.put(SETTINGS, json=change, headers=admin.headers)
    assert (r.status_code, r.json()) == (200, {"updated": True})

    after = (await api.get(f"{SETTINGS}/theme")).json()
    assert after == {**before, "brand_primary": "#0b5fff"}
    assert kafka_events.events == [("settings.theme_updated", change)]


async def test_a_settings_change_is_kept_with_who_made_it(api, admin, kafka_events):
    change = {
        "site_name": "Ohm",
        "site_description": "Circuits",
        "open_registration": False,  # false is a value, not a field left out
        "video_max_upload_mb": 20,
    }
    before = (await api.get(SETTINGS, headers=admin.headers)).json()
    r = await api.put(SETTINGS, json=change, headers=admin.headers)
    assert r.status_code == 200
    after = (await api.get(SETTINGS, headers=admin.headers)).json()
    assert after.pop("updated_at") > before.pop("updated_at")
    assert after == {**before, **change, "updated_by": admin.id}
    assert kafka_events.events == []  # the theme hasn't changed


async def test_the_theme_rules_are_the_web_apps_own():
    assert RULES["fonts"] == {f.split(",")[0].strip('"'): f for f in FONTS}
    assert tuple(RULES["radii"]) == RADII
    assert (RULES["text_on_light"], RULES["surface_light"]) == (WHITE, SURFACE_LIGHT)
    assert (tuple(RULES["surfaces_dark"]), RULES["text_on_dark"]) == (
        SURFACES_DARK,
        INK,
    )


@pytest.mark.parametrize("preset", RULES["presets"], ids=lambda p: p["name"])
async def test_every_preset_is_accepted_with_its_dark_colour(api, db, admin, preset):
    theme = {"brand_primary": preset["light"], "brand_primary_dark": preset["dark"]}
    r = await api.put(SETTINGS, json={"theme": theme}, headers=admin.headers)
    assert r.status_code == 200
    saved = (await api.get(f"{SETTINGS}/theme")).json()
    assert saved == {**DEFAULT_THEME, **theme}


@pytest.mark.parametrize(
    "theme",
    [
        *({"brand_primary": c} for c in RULES["light_refused"]),
        *({"brand_primary_dark": c} for c in RULES["dark_refused"]),
        {"brand_primary": "#fff"},
        {"brand_primary": "navy"},
        {"brand_primary": "#133250\n"},
        {"brand_primary_dark": "4e93d5"},
        {"border_radius": "8px"},
        {"border_radius": "6"},
        {"font_family": "Inter"},
        {"font_family": '"Source Serif 4", Georgia, serif'},
        # One bad field, and the good one beside it isn't saved either.
        {"brand_primary": "#1b8254", "border_radius": "50%"},
    ],
    ids=str,
)
async def test_a_theme_that_breaks_a_rule_is_refused(
    api, db, admin, kafka_events, theme
):
    before = await db.platform_settings.find_one()
    r = await api.put(SETTINGS, json={"theme": theme}, headers=admin.headers)
    assert r.status_code == 422
    assert r.json()["detail"].endswith(".")
    assert await db.platform_settings.find_one() == before
    assert kafka_events.events == []


async def test_a_new_light_colour_drops_the_dark_one_chosen_for_the_old(api, db, admin):
    async def put(theme: dict) -> dict:
        r = await api.put(SETTINGS, json={"theme": theme}, headers=admin.headers)
        assert r.status_code == 200
        return (await api.get(f"{SETTINGS}/theme")).json()

    chosen = await put({"brand_primary": "#1b8254", "brand_primary_dark": "#9e77f7"})
    assert chosen["brand_primary_dark"] == "#9e77f7"
    # Another setting leaves it alone.
    assert (await put({"border_radius": "10px"}))["brand_primary_dark"] == "#9e77f7"
    assert "brand_primary_dark" not in await put({"brand_primary": "#1469f4"})


async def test_a_theme_saved_before_the_rules_is_served_and_can_be_changed(
    api, db, admin
):
    old = {
        **DEFAULT_THEME,
        "brand_primary": "#1f8a5b",
        "font_family": "Inter",
        "border_radius": "8px",
    }
    await db.platform_settings.update_one({}, {"$set": {"theme": old}})
    await get_redis().delete("cache:theme")
    assert (await api.get(f"{SETTINGS}/theme")).json() == old
    r = await api.put(
        SETTINGS, json={"theme": {"border_radius": "3px"}}, headers=admin.headers
    )
    assert r.status_code == 200
    assert (await api.get(f"{SETTINGS}/theme")).json() == {
        **old,
        "border_radius": "3px",
    }


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"site_name": None},
        {"site_name": ""},
        {"site_name": "x" * 201},
        {"site_description": "x" * 501},
        {"video_max_upload_mb": 0},
        {"video_max_upload_mb": 2001},
    ],
)
async def test_settings_out_of_range_are_refused(api, db, admin, body):
    before = await db.platform_settings.find_one()
    r = await api.put(SETTINGS, json=body, headers=admin.headers)
    assert r.status_code == 422
    assert await db.platform_settings.find_one() == before


async def test_without_a_settings_document_the_theme_is_the_default(api, db, admin):
    await db.platform_settings.delete_many({})
    r = await api.get(f"{SETTINGS}/theme")
    assert (r.status_code, r.json()) == (200, _default_settings()["theme"])
    assert (await api.get(f"{SETTINGS}/banners")).status_code == 404
    assert (await api.get(SETTINGS, headers=admin.headers)).status_code == 404


# ---------------------------------------------------------------- banners


async def test_saved_banners_show_at_once(api, admin, kafka_events):
    await api.get(f"{SETTINGS}/banners")  # cached from here
    r = await api.put(f"{SETTINGS}/banners", json=SLIDES, headers=admin.headers)
    assert (r.status_code, r.json()) == (200, {"updated": True})
    shown = (await api.get(f"{SETTINGS}/banners")).json()
    assert shown == [{**s, "media_position": None} for s in SLIDES]
    assert kafka_events.events == [("settings.banners_updated", {"count": 5})]


@pytest.mark.parametrize(
    "slides",
    [
        SLIDES[:4],
        [*SLIDES, SLIDES[0]],
        [*SLIDES[:4], {**SLIDES[4], "href": "javascript:alert(1)"}],
        [*SLIDES[:4], {**SLIDES[4], "media_url": "data:image/png;base64,AA"}],
        [*SLIDES[:4], {**SLIDES[4], "kind": "advert"}],
        [*SLIDES[:4], {**SLIDES[4], "media_position": "left"}],
    ],
)
async def test_anything_but_five_valid_slides_is_refused(api, db, admin, slides):
    r = await api.put(f"{SETTINGS}/banners", json=slides, headers=admin.headers)
    assert r.status_code == 422
    assert (await db.platform_settings.find_one())["banners"] == _default_banners()
    assert await get_redis().get("cache:banners") is None


# ---------------------------------------------------------------- font pairings


async def test_an_admin_adds_rescores_and_removes_a_pair(api, db, admin):
    body = {"font_a": " Zilla Slab ", "font_b": "Abel", "score": 100}
    r = await api.post(PAIRS, json=body, headers=admin.headers)
    assert r.status_code == 201
    pair = r.json()
    # Stored in alphabetical order, so one pair has one form.
    assert (pair["font_a"], pair["font_b"], pair["score"]) == (
        "Abel",
        "Zilla Slab",
        100,
    )

    url = f"{PAIRS}/{pair['id']}"
    r = await api.patch(url, json={"score": 0}, headers=admin.headers)
    assert (r.status_code, r.json()) == (200, {**pair, "score": 0})
    assert {**pair, "score": 0} in (await api.get(PAIRS)).json()

    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    assert await db.font_pairings.find_one({"_id": ObjectId(pair["id"])}) is None


async def test_a_pair_is_stored_once_in_either_order(api, admin):
    pair = await a_pair(api)
    body = {"font_a": pair["font_b"], "font_b": pair["font_a"], "score": 5}
    r = await api.post(PAIRS, json=body, headers=admin.headers)
    assert (r.status_code, r.json()["detail"]) == (409, "Pairing already exists")


async def test_the_same_pair_added_twice_at_once_is_refused_once(
    api, db, admin, overtake
):
    body = {"font_a": "Abel", "font_b": "Zilla Slab", "score": 50}
    answers = []

    async def add():
        r = await api.post(PAIRS, json=body, headers=admin.headers)
        answers.append(r.status_code)

    assert await overtake(add, add, 1)  # looked for the pair, then this
    assert answers == [201, 409]
    assert await db.font_pairings.count_documents({"font_a": "Abel"}) == 1


@pytest.mark.parametrize(
    "body",
    [
        {"font_a": "Abel", "font_b": " Abel", "score": 5},
        {"font_a": "Abel", "font_b": "Zilla Slab", "score": 101},
        {"font_a": "Abel", "font_b": "Zilla Slab", "score": -1},
    ],
)
async def test_a_pair_of_one_font_or_out_of_range_is_refused(api, db, admin, body):
    before = await db.font_pairings.count_documents({})
    r = await api.post(PAIRS, json=body, headers=admin.headers)
    assert r.status_code == 422
    assert await db.font_pairings.count_documents({}) == before


async def test_a_pair_that_isnt_there_cant_be_changed(api, admin):
    for pair_id in (ObjectId(), "nonsense"):
        url = f"{PAIRS}/{pair_id}"
        r = await api.patch(url, json={"score": 5}, headers=admin.headers)
        assert r.status_code == 404
        r = await api.delete(url, headers=admin.headers)
        assert r.status_code == 404
    url = f"{PAIRS}/{(await a_pair(api))['id']}"
    r = await api.patch(url, json={"score": 101}, headers=admin.headers)
    assert r.status_code == 422


# ---------------------------------------------------------------- the audit log


async def recorded(db, admin) -> list[tuple]:
    """The entries (Data Schema 5.18), oldest first, all of them the admin's."""
    entries = await db.audit_log.find().sort("_id").to_list()
    assert {(e["actor_id"], e["actor_role"]) for e in entries} <= {
        (ObjectId(admin.id), "admin")
    }
    return [(e["action"], e["target_id"], e.get("details")) for e in entries]


async def test_a_change_is_recorded_by_the_names_of_what_changed(api, db, admin):
    theme = (await api.get(f"{SETTINGS}/theme")).json()
    change = {
        "site_name": "Ohm",
        "theme": {**theme, "brand_primary": "#0b5fff"},  # the page sends every colour
    }
    for _ in range(2):  # the second time nothing changes
        r = await api.put(SETTINGS, json=change, headers=admin.headers)
        assert r.status_code == 200
        r = await api.put(f"{SETTINGS}/banners", json=SLIDES, headers=admin.headers)
        assert r.status_code == 200
    assert await recorded(db, admin) == [
        ("theme.update", "platform", {"changed_fields": ["brand_primary"]}),
        ("settings.update", "platform", {"changed_fields": ["site_name"]}),
        ("banners.update", "platform", None),
    ]


async def test_changes_to_font_pairs_are_recorded(api, db, admin):
    body = {"font_a": "Zilla Slab", "font_b": "Abel", "score": 100}
    pair = (await api.post(PAIRS, json=body, headers=admin.headers)).json()
    url = f"{PAIRS}/{pair['id']}"
    for score in (100, 40):  # the first changes nothing
        r = await api.patch(url, json={"score": score}, headers=admin.headers)
        assert r.json()["score"] == score
    await api.delete(url, headers=admin.headers)
    name = {"name": "Abel + Zilla Slab"}
    assert await recorded(db, admin) == [
        ("font_pairing.create", pair["id"], name),
        ("font_pairing.update", pair["id"], {**name, "changed_fields": ["score"]}),
        ("font_pairing.delete", pair["id"], name),
    ]


async def test_what_was_refused_isnt_recorded(api, db, admin, tokens):
    editor = tokens.user("editor").headers
    await api.put(SETTINGS, json={"site_name": "x"}, headers=editor)
    await api.put(SETTINGS, json={"site_name": ""}, headers=admin.headers)
    await api.delete(f"{PAIRS}/{ObjectId()}", headers=admin.headers)
    await db.platform_settings.delete_many({})
    await api.put(SETTINGS, json={"site_name": "x"}, headers=admin.headers)
    assert await db.audit_log.count_documents({}) == 0


async def test_the_theme_and_banners_are_read_without_the_cache(api, db):
    class Down:
        async def get(self, *_):
            raise RedisConnectionError

        setex = get

    await db.platform_settings.update_one({}, {"$set": {"theme.brand_primary": INK}})
    api._transport.app.dependency_overrides[get_redis] = Down
    try:
        theme = await api.get(f"{SETTINGS}/theme")
        banners = await api.get(f"{SETTINGS}/banners")
    finally:
        del api._transport.app.dependency_overrides[get_redis]
    assert (theme.status_code, theme.json()["brand_primary"]) == (200, INK)
    assert (banners.status_code, len(banners.json())) == (200, 5)
