"""The look and the words of the e-mails (Design Brief 11.4)."""

import asyncio
import re

import pytest

import handlers
import template


@pytest.fixture
def send(monkeypatch):
    """Runs a handler and returns the subject, the HTML and the plain text."""

    def run(handler, payload, brand="#0b5cab"):
        out = []

        async def send_email(*args):
            out.append(args)

        async def brand_colour():
            return brand

        monkeypatch.setattr(handlers, "send_email", send_email)
        monkeypatch.setattr(handlers, "brand_colour", brand_colour)
        asyncio.run(handler({"email": "ann@example.com", **payload}))
        [(subject, to, html, plain)] = out
        assert to == "ann@example.com"
        return subject, html, plain

    return run


INVITED = (handlers.handle_user_invited, {"role": "author", "invite_token": "t0k"})
SIGN_UP = (handlers.handle_otp, {"otp": "12345678", "type": "registration"})
RESET = (handlers.handle_otp, {"otp": "12345678", "type": "password_reset"})
NOTICE = (handlers.handle_account_notice, {"kind": "account_exists"})
ALL = [SIGN_UP, RESET, INVITED, NOTICE]


@pytest.mark.parametrize("mail", ALL)
def test_nothing_is_loaded_from_the_web(send, mail):
    _, html, _ = send(*mail)
    assert not re.search(r"<(img|link|script|iframe)|url\(|@import|src=", html)


@pytest.mark.parametrize("mail", ALL)
def test_the_footer_says_why_and_whose(send, mail):
    _, html, plain = send(*mail)
    for body in (html, plain):
        assert "You got this e-mail because" in body.replace("&#x27;", "'")
        assert template.SITE in body


def test_the_code_stands_in_both_parts(send):
    subject, html, plain = send(*SIGN_UP)
    assert subject == "Your TechLearn sign-up code"
    assert ">12345678</td>" in html
    # On a line of its own, before its time, so that it can be copied.
    assert plain.index("\n  12345678\n") < plain.index("It expires in 5 minutes.")
    subject, _, plain = send(*RESET)
    assert subject == "Your TechLearn password-reset code"
    assert "It expires in 15 minutes." in plain


def test_the_button_has_the_site_s_colour(send):
    _, html, plain = send(*INVITED)
    assert 'bgcolor="#0b5cab"' in html
    link = f"{template.SITE}/accept-invite?token=t0k"
    assert f'href="{link}"' in html and link in plain


@pytest.mark.parametrize(
    ("role", "words"),
    [
        ("author", "as an author."),
        ("student", "as a learner."),
        ("viewer", "as a learner."),
        ("admin", "as an administrator."),
        ("something-new", "as a member."),
    ],
)
def test_the_invitation_says_the_role_in_words(send, role, words):
    _, html, plain = send(
        handlers.handle_user_invited, {"role": role, "invite_token": "t0k"}
    )
    assert words in html and words in plain


def test_what_comes_from_outside_is_escaped(send):
    _, html, _ = send(handlers.handle_otp, {"otp": "<b>1</b>"})
    assert "<b>1</b>" not in html and "&lt;b&gt;1&lt;/b&gt;" in html
