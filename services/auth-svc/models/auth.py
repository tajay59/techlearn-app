from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - the OAuth token type, not a secret
    # Seconds until the access token expires, so a client can refresh in time.
    expires_in: int


class SecondStep(BaseModel):
    """The password was right, and nobody is signed in yet (ADR-0031)."""

    second_step: Literal["code", "setup"]
    challenge: str
    expires_in: int = Field(description="Seconds the challenge lasts")
    secret: str | None = Field(
        default=None, description="For a setup: the app's secret, as base32 text"
    )
    otpauth_uri: str | None = Field(
        default=None, description="For a setup: what the QR code holds"
    )


class SetupResponse(TokenResponse):
    """Signed in, after setting up the second factor."""

    recovery_codes: list[str] = Field(description="Ten codes, shown only this once")


class RecoveryCodes(BaseModel):
    recovery_codes: list[str] = Field(description="Ten codes, shown only this once")


class SecondFactorStatus(BaseModel):
    enabled: bool
    required: bool = Field(description="The account's role must have a second factor")
    enrolled_at: datetime | None = None
    recovery_codes_left: int


_CODE = (
    "A 6-digit code from the app, or a recovery code. Spaces and hyphens don't matter"
)


class CodeRequest(BaseModel):
    challenge: str = Field(min_length=20, max_length=100)
    code: str = Field(min_length=6, max_length=20, description=_CODE)


class PasswordAndCode(BaseModel):
    password: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=6, max_length=20, description=_CODE)


class SetupRequest(BaseModel):
    password: str = Field(min_length=1, max_length=200)
    code: str | None = Field(
        default=None,
        max_length=20,
        description=f"{_CODE}. Needed when the account already has a second factor",
    )


class ResetRequest(BaseModel):
    user_id: str = Field(pattern=r"^[0-9a-f]{24}$")
