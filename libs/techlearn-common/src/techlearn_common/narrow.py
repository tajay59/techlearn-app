"""isinstance() checks for data whose shape isn't known: parsed JSON, a stored
page tree, the fields of a log line.

After a plain `isinstance(value, dict)` pyright knows the container but not what
is in it, and strict mode (CONTRIBUTING CD-6) reports every use of an item.
These run the same check and say that the items can be anything, so the code
still has to look at each item before it relies on its type.
"""

from typing import Any, TypeIs


def is_dict(value: object) -> TypeIs[dict[Any, Any]]:
    return isinstance(value, dict)


def is_list(value: object) -> TypeIs[list[Any]]:
    return isinstance(value, list)
