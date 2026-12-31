"""What the audit log answers (Data Schema 5.18)."""

from datetime import datetime

from pydantic import BaseModel

from techlearn_common.audit import Action, TargetType


class AuditActor(BaseModel):
    """Who did it. `id` and `name` are null for the system's own work, such as
    the nightly purge, and `name` when nothing is left of the account."""

    id: str | None
    name: str | None
    role: str  # at the time


class AuditTarget(BaseModel):
    """What it was done to. `name` is what it was called at the time; for a
    person, what they are called now."""

    type: TargetType
    id: str
    name: str | None


class AuditDetails(BaseModel):
    """Only the fields that fit the action are there."""

    from_status: str | None = None
    to_status: str | None = None
    version_id: str | None = None
    version_number: int | None = None
    role: str | None = None
    role_from: str | None = None
    role_to: str | None = None
    changed_fields: list[str] | None = None


class AuditEntry(BaseModel):
    id: str
    at: datetime
    action: Action
    actor: AuditActor
    target: AuditTarget
    details: AuditDetails
