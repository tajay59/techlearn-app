from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator

from techlearn_common.auth import account_role
from techlearn_common.emails import EmailAddress

# `student`, the readers' role before `viewer`, is taken for `viewer`: older
# accounts hold it, and a page opened before the update still sends it.
Role = Annotated[
    Literal["admin", "author", "editor", "viewer"], BeforeValidator(account_role)
]
InviteStatus = Literal["active", "pending", "disabled"]


class UserInvite(BaseModel):
    email: EmailAddress
    full_name: str
    role: Role = "viewer"


class UserUpdate(BaseModel):
    full_name: str | None = None
    role: Role | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    role: Role
    is_active: bool
    invite_status: InviteStatus = "active"
    second_factor: bool = False  # has an authenticator app set up (ADR-0031)
    created_at: datetime
    last_login: datetime | None = None


class EditorPrefs(BaseModel):
    """Persisted UI preferences for the tutorial builder editor."""

    # Keys are "<block_type>.<section>" e.g. "hero.typography". True = collapsed.
    collapsed_sections: dict[str, bool] = {}
    # Keys are block types; values are dot-paths to pinned fields e.g. ["typography.color"].
    pinned_fields: dict[str, list[str]] = {}
    # Catch-all for future prefs without a migration
    extra: dict[str, Any] = {}
