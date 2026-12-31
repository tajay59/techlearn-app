# ADR-0031: A second factor for admins and editors

| | |
|---|---|
| **Status** | Accepted 2026-12-21 |
| **Implementation** | Built 2026-12-21 with roadmap P1-8 |
| **Date** | 2026-12-21 |
| **Deciders** | The product owner |
| **Requirements** | PRD ACC-10; TRD SEC-2, SEC-9 |
| **Related** | [ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md), [ADR-0029](0029-ed25519-token-signing.md), [ADR-0030](0030-session-records-and-short-access-tokens.md); auth-svc `utils/second_factor.py`, `utils/challenges.py`, `utils/sign_in.py`, `routers/second_factor.py` |

## Context

TRD SEC-9 asks that admins sign in with a password and a 6-digit code from an authenticator app, with 10 recovery codes, and that no admin token exists before the second step. Editors publish what learners read, so they are held to the same rule. Authors and learners may turn it on for themselves.

What has to be true:

- A right password alone gives no session, no cookie and no access token to someone who has a second factor, or whose role needs one.
- An admin or editor without one can't reach anything until it is set up. That includes the people who are admins today, and anyone promoted later.
- A code works once. Phones' clocks are a little off.
- Wrong codes are limited, without letting a stranger who knows only the e-mail address lock the owner out.
- A lost phone isn't the end: recovery codes, an admin's reset, and a way on the server for the last admin.
- Password reset doesn't get round the second factor.
- The secret can't be read from a database dump or a backup alone.

## Options considered

For the state between the two steps:

1. **A signed token** that says "password checked". Nothing to store, but it can't be used up: it could be sent with many codes until it expires.
2. **A challenge in Redis.** A random token, stored hashed, with a short lifetime and a count of tries. Deleting it is atomic, so it works once.
3. **A session marked "half signed in".** Needs every service to know about half sessions.

For someone whose role needs a second factor and who has none:

1. **A grace period** of some days with normal access. Simple, but the rule then isn't a rule for those days.
2. **Setup as the second step.** The password gives a setup challenge, and only finishing the setup gives a session.

For the secret: the existing `FERNET_KEY`, or a key of its own that only auth-svc has.

## Decision

- **Challenge in Redis** (option 2), in the durable Redis: `mfa_challenge:{sha256(token)}`, 5 minutes for a code, 15 for a setup; at most 5 tries for a code and 10 for a setup. It records the password hash it was made for: a changed password or a changed second factor ends it.
- **No grace period.** For an admin or editor without a second factor, the password gives only a setup challenge (`second_step: setup`, with the secret and its `otpauth://` URI). Until `POST /auth/login/setup` succeeds there is no cookie, no token and no session, so the server needs no list of what such a person may reach: nothing. Invited admins and editors set it up when they accept the invitation.
- **Old sessions.** A session records whether it began with a second step (`sessions.second_factor`). A refresh ends an admin's or editor's session that didn't: sessions from before this change, and a session of someone promoted (a role change already ends their sessions, ADR-0030). Every sign-in path goes through one function, which refuses to start a session that skipped a needed step.
- **Codes.** TOTP (RFC 6238): SHA-1, 6 digits, 30 seconds, from the `cryptography` package that auth-svc already used. The 30 seconds before and after are accepted too. `mfa.last_step` holds the step last used, and the update that accepts a code requires a smaller one, so a code (and any older one) works once, even when two requests arrive together.
- **Recovery codes.** 10 codes of 10 characters from an alphabet without look-alike characters, hashed with Argon2id (one salt for the set, so a check costs one hash). Used up by an atomic update. Shown once. New ones replace all old ones.
- **Lockout.** Wrong codes count in the existing SEC-2 counter per account and address (10 in 15 minutes), so guessing from one address stops there and the owner, from another address, isn't locked out. A right password doesn't clear that counter; a finished second step does. Account-wide, 20 wrong app codes in 4 hours refuse app codes for the rest of that time and e-mail the owner; recovery codes still work, so the owner can still get in. A password reset doesn't clear it.
- **The key.** `MFA_ENCRYPTION_KEY`, a Fernet key that only auth-svc gets, made by `scripts/ops/gen-mfa-key.sh`. Several keys separated by commas allow a key change (the first encrypts). auth-svc doesn't start without it.
- **Settings** for people who are signed in: turning it on, moving to another app, new recovery codes and turning it off need the password, and a code when one is set up. Admins and editors can't turn it off.
- **Other sessions.** Turning it on, or moving to another app, ends the person's other sessions and keeps the current one: those sessions began without this second factor. New recovery codes and turning it off keep them.
- **Lost phone.** An admin resets another person's second factor on the Users page (never their own). That ends all of that person's sessions; an admin or editor sets up a new one at the next sign-in. For the last admin, `reset_second_factor.py` runs inside the auth-svc container on the server.
- **Notices.** The owner gets an e-mail through `email.account_notice` when it is turned on or off, reset, a recovery code is used, new recovery codes are made, and when app codes are refused after many wrong ones. The event carries only the address and the kind.
- **Logs.** `second_step_asked`, `second_factor_enabled`, `second_factor_used`, `second_factor_failed`, `second_factor_disabled`, `second_factor_reset` (with who did it), `recovery_code_used`, `recovery_codes_replaced`. Never a code, a secret or a challenge.
- **Password reset** ends sessions and signs nobody in, as before; the next sign-in asks for the second step.
- **The QR code** is drawn in the browser by the npm package `qr` (no dependencies, maintained), so the secret goes to no other service.
- **Tests and seeds.** The smoke admin and editor have an app with a fixed test secret, and the checks work out the codes. Nothing turns the rule off.

## Consequences

- At the deploy, admins and editors are signed out at their next refresh and set up an app at their next sign-in. They should all sign in and do it straight after the deploy. An access token issued before the deploy works until it expires, at most 15 minutes (ADR-0030).
- Keep at least two admins: one can reset the other. For the last admin, the command on the server.
- `MFA_ENCRYPTION_KEY` must be kept with the other secrets. Without it, nobody with a second factor can sign in until an admin or the command removes it.
- A restored backup brings back the second factors and recovery codes of that moment, used codes included.
- The server's clock must be right: codes are accepted within 30 seconds either way.
- Rolling back to a version without this ignores `users.mfa`: password alone again, while it lasts. The data stays, and the next deploy uses it again.
- The audit log (Data Schema D-3) wasn't built yet when this was decided. Since it is (P2-10), resets are in it as `user.second_factor_reset`, and in the service log as before.
- Not built: remembering a device, WebAuthn or passkeys, a list of sessions per device.

### Decided by the product owner, 2026-12-21

1. This ADR is accepted, with editors held to the same rule as admins.
2. No grace period for admins and editors (setup at the next sign-in), rather than some days of normal access.
3. Ending the other sessions when the app is turned on or replaced, and keeping them when it is turned off or new recovery codes are made.
4. The limits: 5 tries per challenge, 10 failures per account and address in 15 minutes, 20 wrong app codes per account in 4 hours.
5. An admin's reset of someone else's second factor asks for a confirmation, not for the admin's password again.
6. Until the audit log exists, resets are recorded in the service log only.
