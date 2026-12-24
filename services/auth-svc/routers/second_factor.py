"""The second factor (TRD SEC-9, PRD ACC-10, ADR-0031).

Two routes finish a sign-in that `/auth/login` or `/auth/invite/accept` left
open: `/login/code` and `/login/setup`. Nobody is signed in before one of them
succeeds. The others, under `/second-factor`, are for people who are signed in.

A wrong password or code answers 400 there, not 401: the web app takes a 401 as
"the access token has expired" and repeats the request.
"""

import structlog
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from db.mongodb import get_db
from db.redis import get_redis
from models.auth import (
    CodeRequest,
    PasswordAndCode,
    RecoveryCodes,
    ResetRequest,
    SecondFactorStatus,
    SecondStep,
    SetupRequest,
    SetupResponse,
    TokenResponse,
)
from techlearn_common.audit import record
from techlearn_common.auth import require_admin
from techlearn_common.mongo import object_id
from techlearn_common.problems import Problem
from utils import challenges, second_factor
from utils.account_notices import notify
from utils.auth import get_current_claims
from utils.lockout import (
    check_lockout,
    clear_failures,
    count_failure,
    record_wrong_password,
)
from utils.passwords import verify_password
from utils.sessions import client_ip, end_all_sessions, end_other_sessions
from utils.sign_in import finish_sign_in, step_answer

router = APIRouter()
log = structlog.get_logger()

WRONG_CODE = (
    "That code isn't right, or it was used already. Try the next one your app shows."
)


async def _find_user(db, user_id: str) -> dict | None:
    return await db.users.find_one({"_id": ObjectId(user_id), "is_active": True})


# --- finishing a challenge -----------------------------------------------------------


def _over(kind: str) -> HTTPException:
    if kind == "change":
        return HTTPException(
            status.HTTP_409_CONFLICT, "This setup has ended. Start again."
        )
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "This sign-in has ended. Enter your password again.",
    )


async def _attempt(
    db, redis, request: Request, body: CodeRequest, kind: str
) -> tuple[dict, dict, int]:
    """(challenge, account, tries left after this one), or an error."""
    challenge = await challenges.find(redis, body.challenge, kind)
    if not challenge:
        raise _over(kind)
    user = await _find_user(db, challenge["user_id"])
    # The account must still be what it was when the password was checked.
    if (
        not user
        or challenges.password_mark(user) != challenge["password"]
        or (user.get("mfa") or {}).get("totp_secret_enc") != challenge["replaces"]
    ):
        await challenges.drop(redis, body.challenge)
        raise _over(kind)
    await check_lockout(challenge["user_id"], redis, client_ip(request))
    left = await challenges.count_try(redis, body.challenge, kind)
    if left < 0:
        raise _over(kind)
    return challenge, user, left


async def _wrong_code(
    redis, request: Request, body: CodeRequest, kind: str, user_id: str, left: int
) -> HTTPException:
    log.warning(
        "second_factor_failed", user_id=user_id, kind=kind, address=client_ip(request)
    )
    if left > 0:
        return HTTPException(status.HTTP_400_BAD_REQUEST, WRONG_CODE)
    await challenges.drop(redis, body.challenge)
    return _over(kind)


async def _confirm_setup(
    db,
    redis,
    request: Request,
    body: CodeRequest,
    kind: str,
    session_id: str | None = None,
    user_id: str | None = None,
) -> tuple[dict, list[str]]:
    """Check the new app's first code, and turn the second factor on."""
    challenge, user, left = await _attempt(db, redis, request, body, kind)
    if kind == "change" and (challenge["session_id"], challenge["user_id"]) != (
        session_id,
        user_id,
    ):
        raise _over(kind)  # started in another session, or by someone else
    step = second_factor.matching_step(
        second_factor.decrypt(challenge["secret_enc"]),
        second_factor.normalise(body.code),
    )
    if step is None:
        # Not counted towards the lockout: this code guards nothing yet.
        raise await _wrong_code(redis, request, body, kind, challenge["user_id"], left)
    if not await challenges.drop(redis, body.challenge):
        raise _over(kind)
    codes = await second_factor.enable(
        db, redis, user, challenge["secret_enc"], step, challenge["replaces"]
    )
    if codes is None:
        raise _over(kind)
    log.info(
        "second_factor_enabled",
        user_id=challenge["user_id"],
        replaced=bool(challenge["replaces"]),
        address=client_ip(request),
    )
    # The other sessions started without this second factor.
    await end_other_sessions(
        db, challenge["user_id"], session_id, "second_factor_on", request
    )
    await notify(user["email"], "second_factor_on")
    return user, codes


@router.post("/login/code", response_model=TokenResponse)
async def login_with_code(
    body: CodeRequest,
    request: Request,
    response: Response,
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """The second step of a sign-in: a code from the app, or a recovery code."""
    challenge, user, left = await _attempt(db, redis, request, body, "code")
    user_id, ip = challenge["user_id"], client_ip(request)
    used = await second_factor.use_code(db, redis, user, body.code)
    if not used:
        await count_failure(user_id, redis, ip)
        raise await _wrong_code(redis, request, body, "code", user_id, left)
    if used == "recovery":
        log.warning("recovery_code_used", user_id=user_id, address=ip)
        await notify(user["email"], "recovery_code_used")
    # Of two requests that both had a good code, one gets the session.
    if not await challenges.drop(redis, body.challenge):
        raise _over("code")
    await clear_failures(user_id, redis, ip)
    log.info("second_factor_used", user_id=user_id, method=used, address=ip)
    return await finish_sign_in(db, user, request, response, with_code=True)


@router.post("/login/setup", response_model=SetupResponse)
async def login_with_setup(
    body: CodeRequest,
    request: Request,
    response: Response,
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """The second step of a sign-in for someone who must have a second factor
    and has none yet: the first code of the app they have just set up."""
    user, codes = await _confirm_setup(db, redis, request, body, "setup")
    await clear_failures(str(user["_id"]), redis, client_ip(request))
    answer = await finish_sign_in(db, user, request, response, with_code=True)
    return SetupResponse(**answer.model_dump(), recovery_codes=codes)


# --- for people who are signed in -------------------------------------------------------


async def _signed_in(claims: dict, db) -> dict:
    user = await _find_user(db, claims["sub"])
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return user


async def _prove(
    db, redis, request: Request, user: dict, password: str, code: str | None
) -> None:
    """The password again, and a code if there is a second factor: an open
    browser alone must not be enough to change how the account is protected."""
    user_id, ip = str(user["_id"]), client_ip(request)
    await check_lockout(user_id, redis, ip)
    ok, _ = await verify_password(password, user.get("hashed_password"))
    if not ok:
        await record_wrong_password(user_id, redis, ip, user["email"])
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That password isn't right.")
    if second_factor.is_enabled(user):
        if not code:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Enter a code from your app, or a recovery code.",
            )
        used = await second_factor.use_code(db, redis, user, code)
        if not used:
            await count_failure(user_id, redis, ip)
            log.warning(
                "second_factor_failed", user_id=user_id, kind="settings", address=ip
            )
            raise HTTPException(status.HTTP_400_BAD_REQUEST, WRONG_CODE)
        if used == "recovery":
            log.warning("recovery_code_used", user_id=user_id, address=ip)
            await notify(user["email"], "recovery_code_used")
    await clear_failures(user_id, redis, ip)


def _need_enabled(user: dict) -> None:
    if not second_factor.is_enabled(user):
        raise HTTPException(status.HTTP_409_CONFLICT, "Two-step sign-in isn't on.")


@router.get("/second-factor", response_model=SecondFactorStatus)
async def second_factor_status(
    claims: dict = Depends(get_current_claims), db=Depends(get_db)
):
    user = await _signed_in(claims, db)
    return SecondFactorStatus(
        enabled=second_factor.is_enabled(user),
        required=second_factor.is_required(user["role"]),
        enrolled_at=(user.get("mfa") or {}).get("enrolled_at"),
        recovery_codes_left=second_factor.recovery_codes_left(user),
    )


@router.post("/second-factor/setup", response_model=SecondStep)
async def start_setup(
    body: SetupRequest,
    request: Request,
    claims: dict = Depends(get_current_claims),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """Start setting up an app, or replacing it. Nothing changes until /confirm."""
    user = await _signed_in(claims, db)
    await _prove(db, redis, request, user, body.password, body.code)
    token, secret = await challenges.start(redis, user, "change", claims.get("sid"))
    return step_answer(user, "change", token, secret)


@router.post("/second-factor/confirm", response_model=RecoveryCodes)
async def confirm_setup(
    body: CodeRequest,
    request: Request,
    claims: dict = Depends(get_current_claims),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """The new app's first code turns it on. Ends the person's other sessions."""
    session_id = claims.get("sid")
    _, codes = await _confirm_setup(
        db, redis, request, body, "change", session_id, claims["sub"]
    )
    # This session has now shown a code too.
    await db.sessions.update_one(
        {"_id": session_id, "ended_at": None}, {"$set": {"second_factor": True}}
    )
    return RecoveryCodes(recovery_codes=codes)


@router.post("/second-factor/recovery-codes", response_model=RecoveryCodes)
async def new_recovery_codes(
    body: PasswordAndCode,
    request: Request,
    claims: dict = Depends(get_current_claims),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """Ten new recovery codes. The old ones stop working."""
    user = await _signed_in(claims, db)
    _need_enabled(user)
    await _prove(db, redis, request, user, body.password, body.code)
    codes = await second_factor.replace_recovery_codes(db, user)
    if codes is None:
        raise Problem(
            "edited-meanwhile",
            "Your two-step sign-in has changed meanwhile. Reload the page.",
        )
    log.info(
        "recovery_codes_replaced", user_id=claims["sub"], address=client_ip(request)
    )
    await notify(user["email"], "recovery_codes_new")
    return RecoveryCodes(recovery_codes=codes)


@router.post("/second-factor/disable", status_code=status.HTTP_204_NO_CONTENT)
async def disable(
    body: PasswordAndCode,
    request: Request,
    claims: dict = Depends(get_current_claims),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    user = await _signed_in(claims, db)
    _need_enabled(user)
    if second_factor.is_required(user["role"]):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Admins and editors can't turn two-step sign-in off.",
        )
    await _prove(db, redis, request, user, body.password, body.code)
    await second_factor.remove(db, redis, user["_id"])
    log.info(
        "second_factor_disabled", user_id=claims["sub"], address=client_ip(request)
    )
    await notify(user["email"], "second_factor_off")


@router.post("/second-factor/reset", status_code=status.HTTP_204_NO_CONTENT)
async def reset(
    body: ResetRequest,
    request: Request,
    claims: dict = Depends(get_current_claims),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """An admin removes another person's second factor: they have lost their
    phone and their recovery codes. Signs that person out everywhere. An admin
    or editor sets up a new one at the next sign-in."""
    require_admin(claims["role"])
    admin = await _signed_in(claims, db)
    require_admin(admin["role"])  # as it is now, not as the token says
    if body.user_id == claims["sub"]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "You can't reset your own. Ask another admin."
        )
    user = await db.users.find_one({"_id": object_id(body.user_id, "User not found")})
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if not await second_factor.remove(db, redis, user["_id"]):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This person has no second factor."
        )
    log.warning(
        "second_factor_reset",
        user_id=body.user_id,
        by=claims["sub"],
        address=client_ip(request),
    )
    await record(
        db, (claims["sub"], admin["role"]), "user.second_factor_reset", body.user_id
    )
    await end_all_sessions(db, body.user_id, "second_factor_reset", request)
    await notify(user["email"], "second_factor_reset")
