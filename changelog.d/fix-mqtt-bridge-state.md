### Fixed

- **A broker whose sensors are quiet no longer shows as disconnected** on the MQTT admin page. Its state stayed `connected` only while messages arrived,
  and lapsed two minutes after the last one; mqtt-svc now keeps it while the connection is open, and a lost connection still shows `reconnecting`, then `disconnected`. (#71)
