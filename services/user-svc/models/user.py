from pydantic import BaseModel, EmailStr
from typing import Any, Literal, Optional
from datetime import datetime

Role = Literal["admin", "author", "editor", "viewer", "student"]
InviteStatus = Literal["active", "pending", "disabled"]


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str
    role: Role = "student"


class UserInvite(BaseModel):
    email: EmailStr
    full_name: str
    role: Role = "student"


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[Role] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    role: Role
    is_active: bool
    invite_status: InviteStatus = "active"
    second_factor: bool = False   # has an authenticator app set up (ADR-0031)
    created_at: datetime
    last_login: Optional[datetime] = None


class EditorPrefs(BaseModel):
    """Persisted UI preferences for the tutorial builder editor."""
    # Keys are "<block_type>.<section>" e.g. "hero.typography". True = collapsed.
    collapsed_sections: dict[str, bool] = {}
    # Keys are block types; values are dot-paths to pinned fields e.g. ["typography.color"].
    pinned_fields: dict[str, list[str]] = {}
    # Catch-all for future prefs without a migration
    extra: dict[str, Any] = {}
