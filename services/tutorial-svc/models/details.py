"""What authors may send for a tutorial's details: title, address, track,
difficulty, tags and description (PRD BLD-1, test finding TPF-1).

These rules are for requests only. Responses use the looser models in
models/tutorial.py, so a tutorial stored before the rules still loads.
"""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, StringConstraints

MAX_TAGS = 10
MAX_TAG_LENGTH = 30


def _clean_tags(tags: list[str]) -> list[str]:
    """Trim, drop a leading '#', empty tags and repeats (ignoring case)."""
    cleaned: dict[str, str] = {}
    for tag in tags:
        tag = " ".join(tag.split()).lstrip("#").strip()
        if not tag:
            continue
        if "," in tag:
            # Search and the published list take tags as a comma-separated list.
            raise ValueError("A tag can't contain a comma")
        if len(tag) > MAX_TAG_LENGTH:
            raise ValueError(f"A tag can have at most {MAX_TAG_LENGTH} characters")
        cleaned.setdefault(tag.lower(), tag)
    if len(cleaned) > MAX_TAGS:
        raise ValueError(f"A tutorial can have at most {MAX_TAGS} tags")
    return list(cleaned.values())


Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Subtitle = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
TrackName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]
Tags = Annotated[list[str], AfterValidator(_clean_tags)]
Difficulty = Literal["beginner", "intermediate", "advanced"]


class MetadataIn(BaseModel):
    difficulty: Difficulty | None = None
    read_time_minutes: int | None = None
    seo_title: Subtitle | None = None
    seo_description: Description | None = None


class TutorialCreate(BaseModel):
    title: Title
    subtitle: Subtitle = ""
    description: Description = ""
    category: TrackName = ""  # a track's name
    tags: Tags = []
    metadata: MetadataIn = MetadataIn()


class TutorialUpdate(BaseModel):
    """Only the fields sent are changed. null clears a field; the title and
    the address can't be cleared, so null is refused for them (422)."""

    title: Title = None
    # Checked in utils/details.py, only if it differs from the stored one: an
    # address made before the rules may be sent back unchanged.
    slug: str = None
    subtitle: Subtitle | None = None
    description: Description | None = None
    category: TrackName | None = None
    tags: Tags | None = None
    metadata: MetadataIn | None = None
