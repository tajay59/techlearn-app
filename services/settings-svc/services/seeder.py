# pyright: strict
from datetime import UTC, datetime

from pymongo.errors import BulkWriteError, DuplicateKeyError

from config import settings as cfg
from db.mongodb import get_db
from techlearn_common.mongo import Document

# (font_a, font_b, score) — canonical alphabetical order applied at insert time.
# Entries containing unavailable fonts (DejaVu Sans, Geist Pixel, Google Sans Flex,
# Zalando Sans) are excluded. "Source Sans Pro" → "Source Sans 3",
# "Source Serif Pro" → "Source Serif 4" per current Google Fonts naming.
_PAIRING_SEED: list[tuple[str, str, int]] = [
    ("Cabin", "Ubuntu Mono", 92),
    ("Lato", "Ubuntu Mono", 92),
    ("Nunito", "Ubuntu Mono", 92),
    ("Merriweather", "Roboto", 88),
    ("Lora", "Raleway", 88),
    ("Merriweather", "Source Sans 3", 88),
    ("Inter", "Roboto Slab", 88),
    ("Jost", "Playfair Display", 88),
    ("Libre Franklin", "Merriweather", 88),
    ("Source Code Pro", "Source Sans 3", 88),
    ("Caveat", "Rubik", 83),
    ("Dancing Script", "Rubik", 83),
    ("Fraunces", "Rubik", 83),
    ("Pacifico", "Rubik", 83),
    ("Patrick Hand", "Rubik", 83),
    ("Barlow", "Orbitron", 83),
    ("Exo", "Orbitron", 83),
    ("Libre Franklin", "Orbitron", 83),
    ("Montserrat", "Orbitron", 83),
    ("Merriweather", "Open Sans", 82),
    ("Merriweather", "Public Sans", 82),
    ("Open Sans", "Vollkorn", 82),
    ("Orbitron", "Zilla Slab", 80),
    ("Libre Caslon Text", "UnifrakturCook", 80),
    ("Merriweather", "UnifrakturCook", 80),
    ("UnifrakturCook", "Vollkorn", 80),
    ("MedievalSharp", "Vollkorn", 80),
    ("Orbitron", "Saira", 79),
    ("Arvo", "Rubik", 78),
    ("Libre Franklin", "Vollkorn", 78),
    ("Roboto", "Vollkorn", 78),
    ("Source Sans 3", "Vollkorn", 78),
    ("Calistoga", "Rubik", 77),
    ("Comfortaa", "Rubik", 77),
    ("Orbitron", "Rubik", 77),
    ("Cabin", "Orbitron", 77),
    ("DM Sans", "Orbitron", 77),
    ("Geist", "Orbitron", 77),
    ("Inter", "Orbitron", 77),
    ("Mulish", "Orbitron", 77),
    ("Nunito", "Orbitron", 77),
    ("Orbitron", "Questrial", 77),
    ("Orbitron", "Raleway", 77),
    ("Orbitron", "Space Grotesk", 77),
    ("Playfair Display", "Rubik", 76),
    ("Merriweather", "Rubik", 76),
    ("Playfair Display", "Source Sans 3", 76),
    ("Inter", "Lora", 76),
    ("Inter", "Source Serif 4", 76),
    ("Libre Baskerville", "Source Sans 3", 76),
    ("Inter", "Vollkorn", 76),
    ("Aleo", "Rubik", 74),
    ("Rokkitt", "Rubik", 74),
    ("Orbitron", "Roboto Slab", 74),
    ("Orbitron", "Rokkitt", 74),
    ("Baskervville", "UnifrakturCook", 74),
    ("Crimson Pro", "UnifrakturCook", 74),
    ("EB Garamond", "UnifrakturCook", 74),
    ("Libre Baskerville", "UnifrakturCook", 74),
    ("Libre Caslon Display", "UnifrakturCook", 74),
    ("Lora", "UnifrakturCook", 74),
    ("Playfair Display", "UnifrakturCook", 74),
    ("Roboto Slab", "Rubik", 72),
    ("Rubik", "Zilla Slab", 72),
    ("Hind", "Vollkorn", 72),
    ("Public Sans", "Vollkorn", 72),
    ("Exo", "Roboto Slab", 72),
    ("Geist", "Roboto Slab", 72),
    ("Nunito", "Roboto Slab", 72),
    ("Poppins", "Roboto Slab", 72),
    ("Plus Jakarta Sans", "Roboto Slab", 72),
    ("Raleway", "Roboto Slab", 72),
    ("Space Grotesk", "Roboto Slab", 72),
    ("Alex Brush", "Rubik", 71),
    ("Almendra", "Rubik", 71),
    ("Anton", "Rubik", 71),
    ("Bebas Neue", "Rubik", 71),
    ("Elsie", "Rubik", 71),
    ("Great Vibes", "Rubik", 71),
    ("Jim Nightshade", "Rubik", 71),
    ("Inter", "Pirata One", 71),
    ("Alex Brush", "Plus Jakarta Sans", 71),
    ("Almendra", "Plus Jakarta Sans", 71),
    ("Anton", "Plus Jakarta Sans", 71),
    ("Bebas Neue", "Plus Jakarta Sans", 71),
    ("Caveat", "Plus Jakarta Sans", 71),
    ("Comfortaa", "Plus Jakarta Sans", 71),
    ("Alex Brush", "Poppins", 71),
    ("Anton", "Poppins", 71),
    ("Bebas Neue", "Poppins", 71),
    ("Alex Brush", "Public Sans", 71),
    ("Anton", "Public Sans", 71),
    ("Alex Brush", "Questrial", 71),
    ("Anton", "Questrial", 71),
    ("Crimson Pro", "DM Sans", 66),
    ("Barlow", "Vollkorn", 66),
    ("Cabin", "Vollkorn", 66),
    ("DM Sans", "Vollkorn", 66),
    ("Exo", "Vollkorn", 66),
    ("Geist", "Vollkorn", 66),
    ("IBM Plex Sans", "Vollkorn", 66),
    ("Jost", "Vollkorn", 66),
    ("Lato", "Vollkorn", 66),
]


def _default_banners() -> list[Document]:
    return [
        {
            "id": "banner-1",
            "kind": "tutorial",
            "eyebrow": "Featured tutorial",
            "tag": "realtime-mqtt-vue3",
            "title": "Build a real-time MQTT dashboard with Vue 3 — start to finish.",
            "desc": "Stream live broker data into reactive gauges and time-series charts using a single composable. 22 min, intermediate.",
            "cta": "Start tutorial",
            "href": "/learn",
            "meta": "Priya Anand · Vue · IoT",
            "accentDot": "var(--brand-primary)",
            "media_url": None,
            "media_type": None,
        },
        {
            "id": "banner-2",
            "kind": "product",
            "eyebrow": "New in shop",
            "tag": "TL-PCB-202",
            "title": "Vue 3 IoT Starter Kit — everything for the MQTT tutorial in one box.",
            "desc": "ESP32-S3, BME280, INA219, the carrier PCB, a USB-C cable, and a jumper kit.",
            "cta": "See it in the shop",
            "href": "/shop?sku=TL-PCB-202",
            "meta": "",
            "accentDot": "var(--brand-primary)",
            "media_url": None,
            "media_type": None,
        },
        {
            "id": "banner-3",
            "kind": "tutorial",
            "eyebrow": "Just published",
            "tag": "progress-not-completion",
            "title": "Progress, not completion — why partial-read metrics matter.",
            "desc": "How we redesigned the reader-progress UI to reward partial completion and stop punishing skimmers.",
            "cta": "Read article",
            "href": "/learn",
            "meta": "Sara Ekberg · Pedagogy · 8 min",
            "accentDot": "var(--brand-primary)",
            "media_url": None,
            "media_type": None,
        },
        {
            "id": "banner-4",
            "kind": "product",
            "eyebrow": "Staff pick · best for IoT",
            "tag": "TL-MCU-001",
            "title": "ESP32-S3 DevKit — the board we reach for first.",
            "desc": "Dual-core Xtensa, Wi-Fi, BLE 5. The microcontroller behind every MQTT-over-Wi-Fi tutorial in our IoT track.",
            "cta": "See it in the shop",
            "href": "/shop?sku=TL-MCU-001",
            "meta": "",
            "accentDot": "var(--brand-primary)",
            "media_url": None,
            "media_type": None,
        },
        {
            "id": "banner-5",
            "kind": "tutorial",
            "eyebrow": "Track spotlight · Platform",
            "tag": "collab-locks",
            "title": "Collaborative locks without a backend queue.",
            "desc": "A small lease + heartbeat protocol that keeps one editor in a tutorial at a time. Advanced platform tutorial.",
            "cta": "Open tutorial",
            "href": "/learn",
            "meta": "Marcus Tan · Platform · 9 min",
            "accentDot": "var(--brand-primary)",
            "media_url": None,
            "media_type": None,
        },
    ]


def _default_settings() -> Document:
    return {
        "theme": {
            "brand_primary": "#133250",
            "brand_secondary": "#34a853",
            "brand_accent": "#fbbc04",
            "background": "#ffffff",
            "surface": "#f8f9fa",
            "text_primary": "#202124",
            "text_secondary": "#5f6368",
            "font_family": "Inter",
            "border_radius": "8px",
            "hero_bg": "#1a1a2e",
            "code_theme": "tomorrow",
        },
        "video_max_upload_mb": cfg.video_max_upload_mb,
        "open_registration": cfg.open_registration,
        "site_name": cfg.site_name,
        "site_description": cfg.site_description,
        "updated_at": datetime.now(UTC),
        "updated_by": None,
        "banners": _default_banners(),
    }


def _migrate_banner_url(url: str | None) -> str | None:
    """Rewrite legacy /assets/images/optimized/{id}.webp → /media/{id}."""
    if not url:
        return url
    if url.startswith("/assets/"):
        # Extract the UUID from the path (stem of the filename)
        from pathlib import PurePosixPath

        asset_id = PurePosixPath(url).stem
        return f"/media/{asset_id}"
    return url


async def seed_font_pairings() -> None:
    db = get_db()
    await db.font_pairings.create_index([("font_a", 1), ("font_b", 1)], unique=True)
    if await db.font_pairings.count_documents({}) > 0:
        return
    docs: list[Document] = []
    for font_a, font_b, score in _PAIRING_SEED:
        a, b = sorted([font_a, font_b])
        docs.append({"font_a": a, "font_b": b, "score": score})
    if not docs:
        return
    # Every uvicorn worker seeds at startup; on an empty database they race and
    # the unique (font_a, font_b) index rejects the loser's copies. Expected.
    try:
        await db.font_pairings.insert_many(docs, ordered=False)
    except BulkWriteError as exc:
        details = exc.details or {}
        only_duplicates = all(
            e.get("code") == 11000 for e in details.get("writeErrors", [])
        )
        if not only_duplicates or details.get("writeConcernErrors"):
            raise


async def seed_defaults() -> None:
    db = get_db()
    existing = await db.platform_settings.find_one()
    if not existing:
        # Fixed _id: when several workers start on an empty database, only one
        # insert can win, so there is never more than one settings document.
        # (All reads/writes use the empty filter {}, so the _id value is free.)
        try:
            await db.platform_settings.insert_one(
                {"_id": "platform", **_default_settings()}
            )
        except DuplicateKeyError:
            pass
    else:
        # Another worker may already serve requests, so an admin can save banners
        # between the read above and the write below. The filter names what was
        # read: if that has changed, their banners stay and nothing is written.
        if "banners" not in existing:
            await db.platform_settings.update_one(
                {"_id": existing["_id"], "banners": {"$exists": False}},
                {"$set": {"banners": _default_banners()}},
            )
        else:
            # Migrate any banner whose media_url uses the old /assets/ path
            migrated: list[Document] = []
            changed = False
            for b in existing["banners"]:
                new_url = _migrate_banner_url(b.get("media_url"))
                if new_url != b.get("media_url"):
                    b = {**b, "media_url": new_url}
                    changed = True
                migrated.append(b)
            if changed:
                await db.platform_settings.update_one(
                    {"_id": existing["_id"], "banners": existing["banners"]},
                    {"$set": {"banners": migrated}},
                )

    await seed_font_pairings()
