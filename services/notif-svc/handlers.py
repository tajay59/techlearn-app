"""
One handler per email.* topic. Each receives the parsed Kafka payload dict,
builds the email, sends it, and returns the log document to persist.
"""
from html import escape

from email_client import send_email
from config import settings

_BRAND = escape(settings.mail_from_name)
_SITE = settings.public_base_url.rstrip("/")


async def handle_otp(payload: dict) -> dict:
    to  = payload["email"]
    otp = payload["otp"]
    is_registration = payload.get("type") == "registration"

    if is_registration:
        subject = f"Verify your {_BRAND} email"
        heading = "Verify your email"
        intro   = f"Use the code below to verify your <strong>{_BRAND}</strong> account."
        expiry  = "5 minutes"
        footer  = "If you did not sign up for TechLearn, you can safely ignore this email."
        plain_intro = f"Your {_BRAND} email verification code is:"
    else:
        subject = f"Your {_BRAND} password reset code"
        heading = "Password reset code"
        intro   = f"Use the code below to reset your <strong>{_BRAND}</strong> password."
        expiry  = "15 minutes"
        footer  = "If you did not request this, you can safely ignore this email."
        plain_intro = f"Your {_BRAND} password reset code is:"

    plain = (
        f"{plain_intro}\n\n"
        f"  {otp}\n\n"
        f"This code expires in {expiry}. {footer}"
    )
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
    return {"type": "otp_registration" if is_registration else "otp_password_reset", "to": to}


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
