### Changed

- Events between the services carry an ID, a time and a version, and a service drops an event it has already handled: a slow moment in Kafka no longer sends an e-mail or a notification twice. (P1-23)
