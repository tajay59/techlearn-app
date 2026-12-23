### Changed

- Every service writes its log as one JSON object per line, where six wrote plain text: `timestamp`, `level`, `logger`, `event`, then the event's own fields, with a traceback in `exception`. The lines of uvicorn, the Celery worker and beat have the same format. `docker compose logs <service>` still shows them; to pick lines out, add `--no-log-prefix` and pipe them through `jq`, for example the warnings and errors of the last day (CON-4, P1-4):

  ```sh
  docker compose logs --no-log-prefix --since 24h tutorial-svc | jq -R 'fromjson? | select(.level != "info")'
  ```

  Without `jq`, `| grep -v '"level": "info"'` does the same, unformatted. Anything that searched the log for the old text needs the new event names, such as `email_sent` or `mqtt_connected`.
- Log lines leave out the query strings of requests, one-time codes, tokens, passwords and e-mail addresses.
- mqtt-svc connects to MongoDB with PyMongo's own async driver, as the other services do, instead of Motor, which MongoDB has deprecated (DEP-7).
