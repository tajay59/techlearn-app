"""
One handler per email.* topic. Each receives the parsed Kafka payload dict,
writes the e-mail and sends it in the site's look (template.py).
"""

from email_client import send_email
from template import NAME, SITE, Mail, as_html, as_text, brand_colour


def email_type(topic: str, payload: dict) -> str:
    """What kind of e-mail an event asks for, for its record in email_logs."""
    if topic == "email.otp":
        registration = payload.get("type") == "registration"
        return "otp_registration" if registration else "otp_password_reset"
    if topic == "email.account_notice":
        return str(payload.get("kind"))
    return topic.removeprefix("email.")


async def _send(to: str, mail: Mail) -> None:
    html = as_html(mail, await brand_colour())
    await send_email(mail.subject, to, html, as_text(mail))


async def handle_otp(payload: dict) -> None:
    if payload.get("type") == "registration":
        mail = Mail(
            subject=f"Your {NAME} sign-up code",
            lines=[
                "Enter this code to finish creating your account.",
                "It expires in 5 minutes.",
            ],
            code=payload["otp"],
            footer=f"You got this e-mail because someone signed up to {NAME} with this address. If it wasn't you, you can ignore it.",
        )
    else:
        mail = Mail(
            subject=f"Your {NAME} password-reset code",
            lines=[
                "Enter this code to choose a new password.",
                "It expires in 15 minutes.",
            ],
            code=payload["otp"],
            footer=f"You got this e-mail because someone asked for a new password for your {NAME} account. If it wasn't you, you can ignore it.",
        )
    await _send(payload["email"], mail)


# A role as an invitation says it.
_ROLES = {
    "admin": "an administrator",
    "editor": "an editor",
    "author": "an author",
    "student": "a learner",
    "viewer": "a learner",
}


async def handle_user_invited(payload: dict) -> None:
    role = _ROLES.get(payload.get("role", "viewer"), "a member")
    days = int(payload.get("valid_days") or 7)
    mail = Mail(
        subject=f"You're invited to {NAME}",
        lines=[
            f"An administrator has invited you to join {NAME} as {role}.",
        ],
        button=(
            f"{SITE}/accept-invite?token={payload['invite_token']}",
            "Set your password",
        ),
        closing=f"The link works once and expires in {days} days.",
        footer=f"You got this e-mail because an administrator of {NAME} entered this address. If you weren't expecting it, you can ignore it.",
    )
    await _send(payload["email"], mail)


# Notes about the second factor (ADR-0031): the subject, then the paragraphs.
_SECOND_FACTOR_NOTES = {
    "second_factor_on": (
        f"Two-step sign-in is set up on your {NAME} account",
        "An authenticator app was set up for your account. From now on, signing in needs your password and a code from that app.",
        "Any app or recovery codes you had before no longer work, and your other devices were signed out.",
    ),
    "second_factor_off": (
        f"Two-step sign-in is off on your {NAME} account",
        "Two-step sign-in was turned off for your account. Signing in now needs only your password.",
    ),
    "second_factor_reset": (
        f"Two-step sign-in was reset on your {NAME} account",
        "An administrator removed the authenticator app and recovery codes from your account, and signed it out on every device.",
        "Sign in with your password. If your account must have two-step sign-in, you'll be asked to set it up again.",
    ),
    "recovery_code_used": (
        f"A recovery code was used on your {NAME} account",
        "Someone entered your password and one of your recovery codes instead of a code from your app. That recovery code no longer works.",
        "If you no longer have your app, set up a new one on your profile page.",
    ),
    "recovery_codes_new": (
        f"New recovery codes for your {NAME} account",
        "New recovery codes were made for your account. The ones you had before no longer work.",
    ),
    "second_factor_guessing": (
        f"Wrong sign-in codes on your {NAME} account",
        "Someone who has your password has entered many wrong codes. They haven't got in.",
        "For the next few hours your app's codes are refused, but your recovery codes still work.",
    ),
}


async def handle_account_notice(payload: dict) -> None:
    """A note to an account's owner that they didn't ask for (topic
    email.account_notice; auth-svc utils/account_notices.py):

    - account_exists: someone signed up with this address, which already has an
      account. The sign-up page doesn't say so (Security model SD-11); this
      note tells the owner and gives them the way back in.
    - failed_sign_ins: many failed sign-ins in a day (SC-2). The account isn't
      locked for it; the owner is told and can change the password.
    - second_factor_* and recovery_code*: what happened to the account's second
      factor (ADR-0031). No code or secret is in the event or the e-mail.
    """
    kind = payload.get("kind")
    login = f"{SITE}/login"
    reset = f"{SITE}/forgot-password"
    if kind == "account_exists":
        subject = f"You already have a {NAME} account"
        lines = [
            f"Someone tried to create a {NAME} account with this e-mail address, which already has one.",
            "If it was you, sign in instead.",
        ]
        button = (login, "Sign in")
        after = (reset, "Forgotten your password? Reset it")
        closing = "If it wasn't you, you can ignore this e-mail: nothing has changed."
    elif kind == "failed_sign_ins":
        subject = f"Many failed sign-ins to your {NAME} account"
        lines = [
            f"Someone has tried to sign in to your {NAME} account with a wrong password many times today.",
            "Your account isn't locked, and your password hasn't been changed.",
            "If this wasn't you, change your password to one you don't use anywhere else.",
        ]
        button = (reset, "Change your password")
        after = (login, "Or sign in as usual")
        closing = "If it was you, you can ignore this e-mail."
    elif kind in _SECOND_FACTOR_NOTES:
        subject, *lines = _SECOND_FACTOR_NOTES[kind]
        button = (reset, "Change your password")
        after = (login, "Or sign in as usual")
        closing = (
            "If it was you, you can ignore this e-mail. If not, change your password now, "
            "choose Sign out everywhere on your profile page, and tell an administrator."
        )
    else:
        raise ValueError(f"unknown account notice kind {kind!r}")

    mail = Mail(
        subject=subject,
        lines=lines,
        button=button,
        link=after,
        closing=closing,
        footer=f"You got this e-mail because of something that happened with your {NAME} account.",
    )
    await _send(payload["email"], mail)
