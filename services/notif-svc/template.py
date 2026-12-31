"""The one look of every e-mail (Design Brief 11.4): the site's light colours in
a 560 px card, laid out with tables, because e-mail clients agree on little else.
Nothing is loaded from the web, so opening an e-mail tells nobody anything.
"""

import re
from dataclasses import dataclass
from html import escape

from pymongo.errors import PyMongoError

from config import settings
from db.mongodb import get_db

NAME = settings.mail_from_name
SITE = settings.public_base_url.rstrip("/")

# The site's default brand colour (settings-svc models/theme.py).
DEFAULT_BRAND = "#133250"

# The light mode's tokens (frontend/src/assets/main.css).
GROUND = "#f8f9fb"
CARD = "#ffffff"
BORDER = "#e4e7ed"
INK = "#0e1116"
INK_2 = "#2b323d"
MUTED = "#5b6573"

# Web fonts are unreliable in e-mail clients.
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"


@dataclass(frozen=True)
class Mail:
    subject: str
    lines: list[str]
    # Why it was sent, and what to do if it was unexpected.
    footer: str
    code: str | None = None
    button: tuple[str, str] | None = None  # the address, then the words on it
    link: tuple[str, str] | None = None  # a second, quieter way on
    closing: str | None = None


async def brand_colour() -> str:
    """The colour that is set on the Theme page. White text on it is easy to
    read: settings-svc takes no other. Without it an e-mail still goes out."""
    try:
        doc = await get_db().platform_settings.find_one({}, {"theme.brand_primary": 1})
    except PyMongoError:
        return DEFAULT_BRAND
    colour = ((doc or {}).get("theme") or {}).get("brand_primary")
    if isinstance(colour, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        return colour
    return DEFAULT_BRAND


def as_text(mail: Mail) -> str:
    parts = [*mail.lines]
    if mail.code:
        parts.insert(1, f"  {mail.code}")
    parts += [
        f"{way[1]}:\n{way[0]}" for way in (mail.button, mail.link) if way is not None
    ]
    if mail.closing:
        parts.append(mail.closing)
    return "\n\n".join([*parts, "--", f"{mail.footer}\n{SITE}"])


def as_html(mail: Mail, brand: str) -> str:
    text = f"margin:0 0 16px;font-size:15px;line-height:24px;color:{INK_2}"
    first, *rest = [f'<p style="{text}">{escape(line)}</p>' for line in mail.lines]
    body = [first]
    if mail.code:
        body.append(
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:8px 0 24px">'
            f'<tr><td align="center" style="padding:20px 8px;background:{GROUND};border:1px solid {BORDER};'
            f"border-radius:6px;font-family:{MONO};font-size:32px;line-height:40px;font-weight:600;"
            f'letter-spacing:4px;color:{INK}">{escape(mail.code)}</td></tr></table>'
        )
    body += rest
    if mail.button:
        href, words = mail.button
        body.append(
            f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 24px">'
            f'<tr><td bgcolor="{brand}" style="background:{brand};border-radius:6px">'
            f'<a href="{escape(href)}" style="display:inline-block;padding:12px 20px;font-size:15px;'
            f'line-height:20px;font-weight:600;color:#ffffff;text-decoration:none">{escape(words)}</a>'
            f"</td></tr></table>"
        )
    if mail.link:
        href, words = mail.link
        body.append(
            f'<p style="{text}"><a href="{escape(href)}" style="color:{brand};text-decoration:underline">'
            f"{escape(words)}</a></p>"
        )
    if mail.closing:
        body.append(f'<p style="{text}">{escape(mail.closing)}</p>')

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>{escape(mail.subject)}</title>
<style>:root {{ color-scheme: light; }}</style>
</head>
<body style="margin:0;padding:0;background:{GROUND};font-family:{SANS}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{GROUND}">
<tr><td align="center" style="padding:32px 16px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;text-align:left;font-family:{SANS}">
<tr><td style="padding:0 0 16px">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td width="20" height="20" bgcolor="{brand}" style="background:{brand};border-radius:4px;font-size:0;line-height:0">&nbsp;</td>
<td style="padding-left:10px;font-family:{MONO};font-size:15px;line-height:20px;font-weight:600;color:{INK}">{escape(NAME.lower())}</td>
</tr></table>
</td></tr>
<tr><td style="padding:32px 32px 16px;background:{CARD};border:1px solid {BORDER};border-radius:6px">
<h1 style="margin:0 0 16px;font-size:22px;line-height:28px;font-weight:600;color:{INK}">{escape(mail.subject)}</h1>
{"".join(body)}
</td></tr>
<tr><td style="padding:16px 0 0;font-size:13px;line-height:20px;color:{MUTED}">
{escape(mail.footer)}<br>
<a href="{escape(SITE)}" style="color:{MUTED};text-decoration:underline">{escape(SITE.split("//")[-1])}</a>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""
