"""
One handler per email.* topic. Each receives the parsed Kafka payload dict,
builds the email, sends it, and returns the log document to persist.
"""

from html import escape

from config import settings
from email_client import send_email

_BRAND = escape(settings.mail_from_name)
_SITE = settings.public_base_url.rstrip("/")


async def handle_otp(payload: dict) -> dict:
    to = payload["email"]
    otp = payload["otp"]
    is_registration = payload.get("type") == "registration"

    if is_registration:
        subject = f"Verify your {_BRAND} email"
        heading = "Verify your email"
        intro = f"Use the code below to verify your <strong>{_BRAND}</strong> account."
        expiry = "5 minutes"
        footer = (
            "If you did not sign up for TechLearn, you can safely ignore this email."
        )
        plain_intro = f"Your {_BRAND} email verification code is:"
    else:
        subject = f"Your {_BRAND} password reset code"
        heading = "Password reset code"
        intro = f"Use the code below to reset your <strong>{_BRAND}</strong> password."
        expiry = "15 minutes"
        footer = "If you did not request this, you can safely ignore this email."
        plain_intro = f"Your {_BRAND} password reset code is:"

    plain = f"{plain_intro}\n\n  {otp}\n\nThis code expires in {expiry}. {footer}"
    html = f"""
    <html><body style="font-family:sans-serif;max-width:560px;margin:0 auto;padding:24px">
      <h2 style="color:#111827">{heading}</h2>
      <p>{intro}</p>
      <p style="margin:32px 0;text-align:center">
        <span style="display:inline-block;background:#f3f4f6;border:1px solid #e5e7eb;border-radius:8px;
                     padding:16px 32px;font-size:2rem;font-weight:700;letter-spacing:0.25em;color:#111827">
          {otp}
        </span>
      </p>
      <p style="color:#6b7280;font-size:0.875rem">
        This code is valid for <strong>{expiry}</strong>.<br>
        {footer}
      </p>
    </body></html>
    """

    await send_email(subject, to, html, plain)
    return {
        "type": "otp_registration" if is_registration else "otp_password_reset",
        "to": to,
    }


async def handle_user_created(payload: dict) -> dict:
    to = payload["email"]
    username = escape(payload.get("username", ""))
    full_name = escape(payload.get("full_name") or payload.get("username", ""))

    plain = (
        f"Welcome to {_BRAND}, {full_name}!\n\n"
        f"Your account has been created. You can sign in at any time:\n{_SITE}/login\n\n"
        f"Username: {username}"
    )
    html = f"""
    <html><body style="font-family:sans-serif;max-width:560px;margin:0 auto;padding:24px">
      <h2 style="color:#111827">Welcome to {_BRAND}!</h2>
      <p>Hi {full_name}, your account is ready.</p>
      <p>Sign in to start learning:</p>
      <p style="margin:32px 0">
        <a href="{_SITE}/login"
           style="background:#111827;color:#fff;padding:12px 24px;border-radius:6px;text-decoration:none;font-weight:600">
          Sign in
        </a>
      </p>
      <p style="color:#6b7280;font-size:0.875rem">Username: <strong>{username}</strong></p>
    </body></html>
    """

    await send_email(f"Welcome to {_BRAND}", to, html, plain)
    return {"type": "user_created", "to": to}


async def handle_user_invited(payload: dict) -> dict:
    to = payload["email"]
    role = escape(payload.get("role", "student"))
    full_name = escape(payload.get("full_name") or to.split("@")[0])
    days = int(payload.get("valid_days") or 7)
    link = f"{_SITE}/accept-invite?token={payload['invite_token']}"
    plain = (
        f"Hi {full_name},\n\n"
        f"An administrator has invited you to join {_BRAND} as a {role}.\n\n"
        f"Set your password to activate your account:\n{link}\n\n"
        f"This link works once and expires in {days} days. "
        f"If you were not expecting this invitation, you can ignore this email."
    )
    html = f"""
    <html><body style="font-family:sans-serif;max-width:560px;margin:0 auto;padding:24px">
      <h2 style="color:#111827">You've been invited to {_BRAND}</h2>
      <p>Hi {full_name},</p>
      <p>An administrator has invited you to join <strong>{_BRAND}</strong> as a <strong>{role}</strong>.</p>
      <p style="margin:32px 0">
        <a href="{escape(link)}"
           style="background:#111827;color:#fff;padding:12px 24px;border-radius:6px;text-decoration:none;font-weight:600">
          Set your password
        </a>
      </p>
      <p style="color:#6b7280;font-size:0.875rem">
        This link works once and expires in {days} days.
        If you were not expecting this invitation, you can safely ignore this email.
      </p>
    </body></html>
    """
    await send_email(f"You've been invited to {_BRAND}", to, html, plain)
    return {"type": "user_invited", "to": to}


def _button(href: str, label: str) -> str:
    return (
        f'<a href="{escape(href)}" style="background:#111827;color:#fff;padding:12px 24px;'
        f'border-radius:6px;text-decoration:none;font-weight:600">{label}</a>'
    )


# Notes about the second factor (ADR-0031): the subject, then the paragraphs.
_SECOND_FACTOR_NOTES = {
    "second_factor_on": (
        f"Two-step sign-in is set up on your {_BRAND} account",
        "An authenticator app was set up for your account. From now on, signing in needs your password and a code from that app.",
        "Any app or recovery codes you had before no longer work, and your other devices were signed out.",
    ),
    "second_factor_off": (
        f"Two-step sign-in is off on your {_BRAND} account",
        "Two-step sign-in was turned off for your account. Signing in now needs only your password.",
    ),
    "second_factor_reset": (
        f"Two-step sign-in was reset on your {_BRAND} account",
        "An administrator removed the authenticator app and recovery codes from your account, and signed it out on every device.",
        "Sign in with your password. If your account must have two-step sign-in, you'll be asked to set it up again.",
    ),
    "recovery_code_used": (
        f"A recovery code was used on your {_BRAND} account",
        "Someone entered your password and one of your recovery codes instead of a code from your app. That recovery code no longer works.",
        "If you no longer have your app, set up a new one on your profile page.",
    ),
    "recovery_codes_new": (
        f"New recovery codes for your {_BRAND} account",
        "New recovery codes were made for your account. The ones you had before no longer work.",
    ),
    "second_factor_guessing": (
        f"Wrong sign-in codes on your {_BRAND} account",
        "Someone who has your password has entered many wrong codes. They haven't got in.",
        "For the next few hours your app's codes are refused, but your recovery codes still work.",
    ),
}


async def handle_account_notice(payload: dict) -> dict:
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
    to = payload["email"]
    kind = payload.get("kind")
    login = f"{_SITE}/login"
    reset = f"{_SITE}/forgot-password"
    if kind == "account_exists":
        subject = f"You already have a {_BRAND} account"
        lines = [
            f"Someone tried to create a {_BRAND} account with this e-mail address, which already has one.",
            "If it was you, sign in instead.",
        ]
        button = (login, "Sign in")
        after = ("Forgotten your password? Reset it", reset)
        closing = "If it wasn't you, you can ignore this e-mail: nothing has changed."
    elif kind == "failed_sign_ins":
        subject = f"Many failed sign-ins to your {_BRAND} account"
        lines = [
            f"Someone has tried to sign in to your {_BRAND} account with a wrong password many times today.",
            "Your account isn't locked, and your password hasn't been changed.",
            "If this wasn't you, change your password to one you don't use anywhere else.",
        ]
        button = (reset, "Change your password")
        after = ("Or sign in as usual", login)
        closing = "If it was you, you can ignore this e-mail."
    elif kind in _SECOND_FACTOR_NOTES:
        subject, *lines = _SECOND_FACTOR_NOTES[kind]
        button = (reset, "Change your password")
        after = ("Or sign in as usual", login)
        closing = (
            "If it was you, you can ignore this e-mail. If not, change your password now, "
            "choose Sign out everywhere on your profile page, and tell an administrator."
        )
    else:
        raise ValueError(f"unknown account notice kind {kind!r}")

    plain = "\n\n".join(
        [*lines, f"{button[1]}:\n{button[0]}", f"{after[0]}:\n{after[1]}", closing]
    )
    paragraphs = "".join(f"<p>{escape(line)}</p>" for line in lines)
    html = f"""
    <html><body style="font-family:sans-serif;max-width:560px;margin:0 auto;padding:24px">
      <h2 style="color:#111827">{escape(subject)}</h2>
      {paragraphs}
      <p style="margin:32px 0">{_button(*button)}</p>
      <p><a href="{escape(after[1])}">{escape(after[0])}</a>.</p>
      <p style="color:#6b7280;font-size:0.875rem">{escape(closing)}</p>
    </body></html>
    """
    await send_email(subject, to, html, plain)
    return {"type": kind, "to": to}
