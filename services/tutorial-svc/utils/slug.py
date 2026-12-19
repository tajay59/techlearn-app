from slugify import slugify

MAX_SLUG_LENGTH = 100


async def generate_slug(title: str, db) -> str:
    # Room for the "-1", "-2" added on a clash; a title of symbols only gives
    # no address of its own.
    base = slugify(title, max_length=MAX_SLUG_LENGTH - 6) or "tutorial"
    slug = base
    counter = 1
    while await db.tutorials.find_one({"slug": slug}):
        slug = f"{base}-{counter}"
        counter += 1
    return slug
