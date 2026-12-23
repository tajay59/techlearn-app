# ADR-0017: Send account e-mail through Kafka and notif-svc, over SMTP

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built. Since 2026-12-16: invitation links, and `email_logs` without content (TAD RISK-11, RISK-24) |
| **Date** | SMTP through `notif-svc`: before 2026-12-15. "Account e-mail only; workflow stays in-app": 2026-12-15 (PRD). Recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD ACC-1, ACC-4, ACC-8, NTF-7 |
| **Related** | Replaces EngSpec §5 ("in-app only, no SMTP"). [ADR-0002](0002-services-by-domain-with-kafka-events.md). `services/notif-svc/`. TAD section 10.7 |

## Context

The EngSpec ruled out e-mail. Sign-up with a one-time code (PRD ACC-1), password reset (ACC-4) and invitations (ACC-8) can't work without it. Sending mail inside the request makes the request as slow and as fragile as the SMTP server.

## Options considered

1. **Send from the service that needs it**, during the request. Simple; a slow or failing SMTP server fails sign-up.
2. **Publish an event; one service sends all e-mail.** The request returns at once; e-mail waits in Kafka if the sender is down; one place holds templates and logs.
3. **A hosted e-mail API.** Good delivery and statistics; an outside dependency holding users' addresses (PRD PLT-4).

## Decision

Option 2, as built:

- `auth-svc` publishes `email.otp` (sign-up and password-reset codes) and `email.account_notice` (notes to an account's owner: a sign-up with their address, many failed sign-ins; added 2026-12-21); `user-svc` publishes `email.user_invited` (and, until contract 1.0.0, `email.user_created`, a welcome e-mail to accounts an admin made with a password).
- `notif-svc` consumes those topics (consumer group `notif-svc`), builds an HTML and a plain-text message, and sends it with fastapi-mail over SMTP using the `MAIL_*` settings. It records every attempt in `email_logs` as pending, then sent or error.
- Decision of 2026-12-15: e-mail is only for account events. Workflow notifications stay in the app (PRD NTF-1 to NTF-6).

## Consequences

- A slow or failing SMTP server never blocks a request. While `notif-svc` is down, messages wait in Kafka until it returns (within the topic's retention).
- **A failed send is not retried.** It is logged as an error, and the user has to ask for a new code.
- **One-time codes are kept in clear text**: `email_logs` stores the whole event, code included, and the `email.otp` topic keeps it for its retention period (TAD RISK-11). Fix: log only the type and the recipient, and shorten the topic's retention.
- `auth-svc/utils/email.py` is an older direct-SMTP sender that nothing calls, and its library isn't installed. Delete it.
- **Invitations have no acceptance flow.** The invited account is created inactive with no password, and the e-mail tells the person to contact an administrator (TAD RISK-24).
