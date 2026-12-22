### Removed

- Sentry, the error reporting that was built in 0.5.0 and never switched on. Nothing was ever sent to it. `SENTRY_DSN`, `SENTRY_ENVIRONMENT` and the repository variable `SENTRY_DSN_BROWSER` no longer do anything, and the Privacy Policy no longer names it. Errors stay in the containers' logs. (TRD OPS-2 and TQ-1, dropped; P1-19)
