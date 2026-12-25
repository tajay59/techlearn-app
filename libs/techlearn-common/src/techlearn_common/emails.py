# pyright: strict
"""E-mail addresses, one way everywhere (Data Schema C-3).

Capitals make no difference to who gets the mail, so an address is stored in
small letters: `Ann@example.org` and `ann@example.org` are one account.

Addresses written before this rule keep their capitals until the owner has run
`scripts/migrations/0007-email-addresses.py`, and the previous release, after a
rollback, writes them as typed. So a lookup ignores case, whichever has run. It
uses the index `email_any_case` (user-svc `db/indexes.py`).
"""

from typing import Annotated, Any

from pydantic import AfterValidator, EmailStr
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.collation import Collation

from techlearn_common.mongo import Document

# Letters compare without case. MongoDB uses an index for this only when the
# index has the same collation.
ANY_CASE = Collation(locale="en", strength=2)


def normalise(address: str) -> str:
    return address.strip().lower()


# An address in a request that writes one.
EmailAddress = Annotated[EmailStr, AfterValidator(normalise)]


async def find_by_email(
    users: AsyncCollection[Document],
    address: str,
    query: Document | None = None,
    projection: Document | None = None,
) -> Document | None:
    """The account with this address, whatever its capitals, or None.

    Until the migration has run, two accounts can differ only in capitals. The
    one spelled as it was typed then comes first, as it always did."""
    typed, wanted = address.strip(), normalise(address)
    if projection is not None:
        projection = {**projection, "email": 1}
    found = await users.find(
        {**(query or {}), "email": typed}, projection, collation=ANY_CASE
    ).to_list(length=None)

    def rank(user: Document) -> tuple[bool, bool, Any]:
        return user["email"] != typed, user["email"] != wanted, user["_id"]

    # The collation also takes some letters for equal that str.lower() doesn't.
    same = [user for user in found if normalise(user["email"]) == wanted]
    return min(same, key=rank, default=None)
