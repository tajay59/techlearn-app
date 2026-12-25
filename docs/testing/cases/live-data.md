# Test cases: live data (MQTT)

Cases for PRD section 6.10 (LIVE-1 to LIVE-5). The test broker is a password-protected Mosquitto from the test Compose layer, with a test topic (Test Strategy TC-4); `mosquitto_pub` publishes to it. The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

The admin page calls an external broker a "bridge" (Admin › MQTT, External bridges).

## LIVE-1 Connect external brokers

### TC-LIVE-01 Add a broker and test the connection

*Proves* LIVE-1 · *Run* auto, J-14 · *As* admin · *Today* pass

1. As an admin, open Admin › MQTT and choose Add bridge.
2. Enter a name, the test broker's `mqtt://` address, its username and password, and a default QoS. Choose Add bridge.
3. Open the bridge again with Edit and choose Test connection.

**Expected:** "Bridge added"; the bridge is listed as active, and its connection state shows connected within a few seconds. Test connection reports success.

### TC-LIVE-02 A wrong password or address

*Proves* LIVE-1 · *Run* auto, J-14 · *As* admin · *Today* pass

1. Edit a bridge and test it with a wrong password, then with an address where no broker listens.

**Expected:** Each test reports a failure with a readable reason, within about 5 seconds. Nothing is changed until Save changes is chosen.

### TC-LIVE-03 Broker passwords are never shown again

*Proves* LIVE-1, TRD SEC-5 · *Run* auto, API tests and J-14 · *As* admin, author, student · *Today* pass, with API-7

1. After TC-LIVE-01, open the bridge for editing.
2. List brokers through the API as an admin, an author and a student.
3. Read the broker document in MongoDB.

**Expected:** Step 1 shows an empty password field labelled "New password (leave blank to keep)". No API response contains the password or its encrypted form. In MongoDB the password is stored only encrypted (a Fernet token), never in plain text. Today any signed-in user can list brokers with their addresses and usernames (API-7; closed by APD F-8).

### TC-LIVE-04 Change a broker's settings

*Proves* LIVE-1 · *Run* auto, J-14 · *As* admin · *Today* fail (API-18)

1. Edit the active bridge: change its password to a wrong one and save ("Bridge updated").
2. Publish a value to the test topic.

**Expected:** The change applies at once: the bridge shows as disconnected and the value doesn't arrive. Today the old connection carries on until the bridge is deactivated and reactivated, or mqtt-svc restarts (API-18).

## LIVE-2 Place live-data blocks

### TC-LIVE-05 Place a chart, value, gauge and sensor feed

*Proves* LIVE-2, BLK-1 · *Run* auto, J-14 · *As* author · *Today* fail (FLOW-6, TPF-18)

1. As the seed author, add an MQTT value block. In its settings, choose the test broker by name, enter the test topic and, for JSON messages, the key.
2. Repeat with a chart, a gauge and a sensor feed. Save and preview.
3. Publish a value to the test topic.

**Expected:** The broker is picked from a list of active brokers by name; nothing needs to be typed but the topic and key. In the preview each block shows the value as it arrives. Today the panel asks for the broker's ID, which no page shows (FLOW-6; decided by APD F-8), and only the reader's page shows values, not the preview (TPF-18).

### TC-LIVE-06 A block with a wrong topic

*Proves* LIVE-2 · *Run* auto, J-14 · *As* author, anonymous · *Today* fail (TPF-18)

1. Set a value block's topic to one that nothing publishes to; save and preview.

**Expected:** The block shows "Waiting for data…" and no error; the rest of the page works. Today that is so on the reader's page; the preview shows a dash (TPF-18).

## LIVE-3 Latest value, then live updates

### TC-LIVE-07 The latest value at once, then updates within 2 seconds

*Proves* LIVE-3, TRD PERF-7 · *Run* auto, J-14; load test for PERF-7 · *As* anonymous · *Today* pass

1. Publish `21.5` to the test topic. Wait 5 seconds.
2. As a signed-out reader, open the published tutorial with the value and chart blocks.
3. Publish `22.0`, then 10 more values one second apart.

**Expected:** Step 2 shows 21.5 as soon as the block appears, without waiting for a new message. Each later value appears within 2 seconds of being published, and the chart adds a point for each. With 500 readers connected at once, 95% of messages still arrive within 2 seconds (load test, TRD PERF-7).

### TC-LIVE-08 Live data after the connection drops

*Proves* LIVE-3 · *Run* auto, J-14 (network cut) · *As* anonymous · *Today* fail (TPF-16)

1. With the tutorial open, cut the network for 20 seconds; publish a value meanwhile; restore the network.

**Expected:** The status bar shows the connection lost, with Reconnect; it reconnects by itself (or with Reconnect) and shows the latest value. Today the values do come back, but the lost connection is shown only by the colour of a dot (TPF-16).

## LIVE-4 No account needed

### TC-LIVE-09 Signed-out readers see live data

*Proves* LIVE-4, PLT-1 · *Run* auto, J-14 · *As* anonymous · *Today* pass

1. Signed out, open the tutorial from TC-LIVE-07 in a fresh browser.

**Expected:** Values arrive as in TC-LIVE-07; nothing asks the reader to sign in.

### TC-LIVE-11 Signed-out readers get only the topics published tutorials use

*Proves* LIVE-4, PLT-2 · *Run* auto, API tests and J-14 · *As* anonymous, student, author · *Today* pass

1. Signed out, open `/ws/mqtt` for the broker and topic of a block in a published tutorial, and for a topic no published block uses.
2. Unpublish the tutorial and open the first socket again.
3. As an author, open the builder of a draft with a live-data block on an unpublished topic.

**Expected:** Step 1: the first socket stays open and sends values; the second closes with `4003`, and the block shows the retry state without retrying by itself. Step 2: it closes with `4003` too. Step 3: the block shows values: the builder asks for a ticket first. A student is treated as signed out. (Security SD-2.)

### TC-LIVE-12 mqtt-svc subscribes only to the topics in use

*Proves* LIVE-4, LIVE-5 · *Run* auto, API tests · *As* author, admin · *Today* pass

1. On a test broker, publish to a topic a published tutorial uses, one only a draft uses, and one no tutorial uses.
2. In the builder, type a new topic into a live block without saving, wait 10 seconds and publish to it.
3. Take the live blocks out of every tutorial that uses the broker, save and publish, and look at the MQTT admin page after the topics opened in the builder have expired (6 hours).

**Expected:** Step 1: the admin page lists the first two topics, never the third. Step 2: the block shows the value. Step 3: the broker shows "No topics in use". A block whose topic is `#` never makes the third topic appear (Security SD-2).

## LIVE-5 Check that data is arriving

### TC-LIVE-10 See active topics and the latest messages

*Proves* LIVE-5 · *Run* auto, J-14 · *As* admin · *Today* pass

1. Publish to two topics on the test broker that live blocks use.
2. As an admin, open Admin › MQTT and the bridge's topic browser.

**Expected:** Both topics are listed as active, each with its latest message and when it arrived; filtering by topic narrows the list. A bridge with nothing published says "No topics seen yet. Only topics that tutorials use are shown."
