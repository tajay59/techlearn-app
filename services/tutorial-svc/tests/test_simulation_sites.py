"""Simulation blocks frame only sites on the admin's list (Security model SD-7)."""

import asyncio

import pytest
from fastapi import HTTPException

from routers import simulation_sites as routes
from utils import simulation_sites as sim
from utils.simulation_sites import (
    check_tree_sites,
    host_allowed,
    normalise_site,
    normalise_sites,
    tree_refusals,
)

SITES = ["falstad.com", "phet.colorado.edu"]


def sim_block(src: str, block_type: str = "sim_electronics", prop: str = "src") -> dict:
    return {"id": "s1", "type": block_type, "props": {prop: src}}


class FakeCollection:
    def __init__(self, doc=None):
        self.doc = doc
        self.updates = []

    async def find_one(self, query):
        assert query == {"_id": sim.DOC_ID}
        return self.doc

    async def update_one(self, query, update, upsert=False):
        assert query == {"_id": sim.DOC_ID} and upsert
        self.updates.append(update)
        self.doc = {"_id": sim.DOC_ID, **update["$set"]}


class FakeDb:
    def __init__(self, doc=None):
        self.coll = FakeCollection(doc)

    def __getitem__(self, name):
        assert name == sim.COLLECTION
        return self.coll


def run(coro):
    return asyncio.run(coro)


# --- matching ---------------------------------------------------------------


@pytest.mark.parametrize(
    "address",
    [
        "https://falstad.com/circuit/circuitjs.html",
        "https://www.falstad.com/circuit/",
        "https://FALSTAD.COM/circuit/",
        "https://falstad.com./circuit/",
        "https://phet.colorado.edu/sims/html/ohms-law/latest/ohms-law_en.html",
    ],
)
def test_listed_sites_and_their_subdomains_pass(address):
    assert tree_refusals([sim_block(address)], SITES) == []


@pytest.mark.parametrize(
    "address",
    [
        "https://evilfalstad.com/",
        "https://falstad.com.evil.example/",
        "https://falstad.com@evil.example/",
        "https://evil.example/?u=https://falstad.com/",
        "https://evil.example/falstad.com",
        "https://colorado.edu/",  # the parent of a listed site isn't listed
        "https://evil.example",
    ],
)
def test_other_sites_are_refused(address):
    refusals = tree_refusals([sim_block(address)], SITES)
    assert len(refusals) == 1 and "isn't on the list of simulation sites" in refusals[0]


def test_refusal_names_the_block_and_host():
    [message] = tree_refusals(
        [sim_block("https://evil.example/x", "sim_physics")], SITES
    )
    assert message.startswith("sim_physics.src: 'evil.example'")


def test_old_prop_name_and_nested_blocks_are_checked():
    nested = {
        "id": "tabs",
        "type": "tabs",
        "props": {},
        "children": [sim_block("https://evil.example/", "sim_control", "embed_src")],
    }
    assert len(tree_refusals([nested], SITES)) == 1


def test_empty_address_and_other_blocks_are_ignored():
    layout = [
        sim_block(""),
        sim_block("   "),
        {"type": "button", "props": {"url": "https://evil.example/"}},
    ]
    assert tree_refusals(layout, SITES) == []


def test_non_ascii_host_is_compared_as_punycode():
    # As the builder's URL() gives it, so the warning and the save check agree.
    assert sim.address_host("https://fälstad.com/") == "xn--flstad-bua.com"
    assert tree_refusals([sim_block("https://fälstad.com/")], SITES)
    assert not tree_refusals(
        [sim_block("https://fälstad.com/")], ["xn--flstad-bua.com"]
    )


def test_empty_host_never_matches():
    assert not host_allowed("", SITES)
    assert not host_allowed("", [""])


# --- the list as an admin saves it ---------------------------------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        ("falstad.com", "falstad.com"),
        ("  Falstad.COM. ", "falstad.com"),
        ("sub-domain.example.org", "sub-domain.example.org"),
    ],
)
def test_site_names_are_normalised(value, expected):
    assert normalise_site(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "https://falstad.com",
        "falstad.com/circuit",
        "falstad.com:443",
        "localhost",
        "127.0.0.1",
        "10.0.0.1",
        "[::1]",
        "*.falstad.com",
        "falstad..com",
        "-falstad.com",
        "",
        "a" * 300 + ".com",
        "fälstad.com",
    ],
)
def test_anything_but_a_host_name_is_refused(value):
    with pytest.raises(ValueError):
        normalise_site(value)


def test_list_is_deduplicated_sorted_and_capped():
    assert normalise_sites(["wokwi.com", "Falstad.com", "falstad.com."]) == [
        "falstad.com",
        "wokwi.com",
    ]
    with pytest.raises(ValueError, match="At most"):
        normalise_sites([f"s{i}.example.com" for i in range(sim.MAX_SITES + 1)])


def test_default_list_is_valid_and_covers_the_builder_names():
    assert normalise_sites(list(sim.DEFAULT_SITES)) == list(sim.DEFAULT_SITES)
    for site in ("falstad.com", "phet.colorado.edu", "wokwi.com"):
        assert site in sim.DEFAULT_SITES


# --- on save and restore --------------------------------------------------------


def test_default_list_applies_until_an_admin_saves_one():
    run(check_tree_sites(FakeDb(), [sim_block("https://wokwi.com/projects/1")]))
    with pytest.raises(ValueError, match="An admin can add a site"):
        run(check_tree_sites(FakeDb(), [sim_block("https://evil.example/")]))


def test_saved_list_replaces_the_default():
    db = FakeDb({"_id": sim.DOC_ID, "sites": ["evil.example"]})
    run(check_tree_sites(db, [sim_block("https://evil.example/")]))
    with pytest.raises(ValueError):
        run(check_tree_sites(db, [sim_block("https://wokwi.com/projects/1")]))


def test_empty_saved_list_refuses_every_simulation():
    with pytest.raises(ValueError):
        run(
            check_tree_sites(
                FakeDb({"_id": sim.DOC_ID, "sites": []}),
                [sim_block("https://falstad.com/")],
            )
        )


def test_tree_without_simulations_skips_the_database():
    class NoDb:
        def __getitem__(self, name):
            raise AssertionError("read the list for a tree without simulations")

    run(check_tree_sites(NoDb(), [{"type": "text", "props": {}}]))


def test_many_refusals_are_summarised():
    layout = [sim_block(f"https://s{i}.evil.example/") for i in range(7)]
    with pytest.raises(ValueError, match=r"\(and 2 more\)"):
        run(check_tree_sites(FakeDb(), layout))


# --- the routes -------------------------------------------------------------------


def test_anyone_signed_in_reads_the_list():
    assert run(routes.get_simulation_sites(("u1", "author"), FakeDb())) == {
        "sites": list(sim.DEFAULT_SITES),
        "is_default": True,
    }


@pytest.mark.parametrize("role", ["student", "author", "editor"])
def test_only_admins_change_it(role):
    db = FakeDb()
    with pytest.raises(HTTPException) as e:
        run(
            routes.put_simulation_sites(
                routes.SimulationSitesIn(sites=["evil.example"]), (("u1", role)), db
            )
        )
    assert e.value.status_code == 403 and db.coll.updates == []


def test_admin_saves_a_normalised_list():
    db = FakeDb()
    out = run(
        routes.put_simulation_sites(
            routes.SimulationSitesIn(sites=["Wokwi.com", "falstad.com."]),
            ("a1", "admin"),
            db,
        )
    )
    assert out == {"sites": ["falstad.com", "wokwi.com"], "is_default": False}
    assert (
        db.coll.doc["sites"] == ["falstad.com", "wokwi.com"]
        and db.coll.doc["updated_by"] == "a1"
    )
    assert run(routes.get_simulation_sites(("u1", "author"), db))["is_default"] is False


def test_admin_gets_422_for_a_bad_site():
    with pytest.raises(HTTPException) as e:
        run(
            routes.put_simulation_sites(
                routes.SimulationSitesIn(sites=["https://x.example/"]),
                ("a1", "admin"),
                FakeDb(),
            )
        )
    assert e.value.status_code == 422
