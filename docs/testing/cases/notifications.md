# Test cases: notifications

Cases for PRD section 6.9 (NTF-1 to NTF-7). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

**How to see a notification.** The requirement is met when the person sees it in the app: the bell in the signed-in header (APD F-1). No screen shows notifications today (FLOW-1), so until the bell ships each in-app case is checked through the API as the recipient: `GET /api/v1/notifications` lists them, and `/ws/notifications` (after `POST /api/v1/notifications/ws-ticket`) delivers new ones live. A case run that way is recorded as "pass (API only)" and stays linked to FLOW-1.

## NTF-1 Submitted for review

### TC-NTF-01 Editors and admins hear of a submission

*Proves* NTF-1 · *Run* auto, J-5 · *As* author, editor, admin, student · *Today* fail in the app (FLOW-1); pass through the API

1. Sign in as the seed editor and an admin, each with the bell (or the notification socket) open.
2. As the seed author, submit a draft.

**Expected:** Within a few seconds, without reloading, the editor and the admin each get '"*title*" has been submitted for review.', linking to the review page. The author and the student get nothing.

## NTF-2 Approved

### TC-NTF-02 Admins hear of an approval

*Proves* NTF-2 · *Run* auto, J-5 · *As* editor, admin · *Today* fail in the app (FLOW-1); pass through the API

1. As the seed editor, approve the tutorial from TC-NTF-01.

**Expected:** Every admin gets '"*title*" has been approved and is ready to publish.', linking to the review page. Editors get nothing.

## NTF-3 Published or unpublished

### TC-NTF-03 The author hears that their tutorial is published

*Proves* NTF-3 · *Run* auto, J-5 · *As* admin, author · *Today* fail in the app (FLOW-1); pass through the API

1. As an admin, publish the tutorial from TC-NTF-02.

**Expected:** Its author gets '"*title*" has been published!', linking to the tutorial.

### TC-NTF-04 The author hears that their tutorial is unpublished

*Proves* NTF-3 · *Run* auto, J-5 · *As* admin, author · *Today* fail in the app (FLOW-1); pass through the API

1. As an admin, unpublish it.

**Expected:** Its author gets '"*title*" has been unpublished.'

## NTF-4 Changes requested

### TC-NTF-05 The author hears that changes are requested

*Proves* NTF-4 · *Run* auto, J-5 · *As* editor, author · *Today* fail (NTF-4 partial, FLOW-7)

1. As the seed editor, request changes on a tutorial in review, giving a reason.

**Expected:** The author gets a notification naming the tutorial and the editor's reason, linking to the builder. Today nothing is sent and no reason can be given (decided by APD F-5).

## NTF-5 Lock force-released

### TC-NTF-06 The author hears that an admin released their lock

*Proves* NTF-5, ADM-5 · *Run* auto, J-7 · *As* author, admin · *Today* fail (NTF-5 partial, FLOW-20)

1. As the seed author, open a tutorial in the builder.
2. As an admin, force-release the lock in Admin › Overview.

**Expected:** The author gets a notification that an admin released the lock, and the builder says it is no longer editing; it doesn't take the lock back. Today nothing is sent, and the author's builder silently takes the lock back at its next renewal (FLOW-20).

## NTF-6 Video ready or failed

### TC-NTF-07 The uploader hears that a video is ready

*Proves* NTF-6, MED-2 · *Run* auto, J-11 · *As* author · *Today* fail in the app (FLOW-1); pass through the API

1. As the seed author, upload the seed MP4 and wait for it to be processed.

**Expected:** The author gets "Your video has finished processing and is ready to use." Nobody else does.

### TC-NTF-08 The uploader hears that a video failed

*Proves* NTF-6, MED-2 · *Run* auto, J-11 · *As* author · *Today* fail in the app (FLOW-1); pass through the API

1. As the seed author, upload a damaged video (TC-MED-04).

**Expected:** The author gets "Video processing failed. Please try uploading again."

## Reading and keeping notifications

### TC-NTF-09 Mark notifications as read

*Proves* NTF-1 to NTF-6 · *Run* auto, J-5 · *As* editor · *Today* fail in the app (FLOW-1); through the API, pass for stored notifications and fail for ones pushed live (API-25)

1. As the seed editor, with two unread notifications, open the bell and open one.
2. Choose Mark all as read.
3. Reload; sign in on another device.

**Expected:** The unread count drops by one, then to zero, and stays at zero after the reload and on the other device. Each notification opens the page it links to.

### TC-NTF-10 Notifications arrive after the connection drops

*Proves* NTF-1 to NTF-6 · *Run* auto, J-5 (network cut in the test) · *As* editor · *Today* fail (API-25)

1. As the seed editor, with the bell open, cut the network for 30 seconds, then restore it.
2. While the network was cut, the author submitted a tutorial.

**Expected:** The connection comes back by itself, and the missed notification appears without a reload. Today the socket doesn't reconnect after a drop (API README API-25); a reload shows it.

## NTF-7 Account e-mails

### TC-NTF-11 Each account e-mail arrives with what it needs

*Proves* NTF-7, ACC-1, ACC-4, ACC-8 · *Run* auto, J-2, J-3, J-15 (Mailpit) · *As* anonymous, admin · *Today* pass

1. Sign up (TC-ACC-01), ask for a password reset (TC-ACC-13), and invite someone (TC-ACC-20).

**Expected:** Three e-mails arrive at the right addresses: "Your TechLearn sign-up code" with an 8-digit code; "Your TechLearn password-reset code" with an 8-digit code; and "You're invited to TechLearn", which names the role in words, with the `/accept-invite` link. Each has a plain-text part as well as HTML. No e-mail contains a password, and none loads anything from the web. They look as Design Brief 11.4 says, with the button in the site's brand colour.

### TC-NTF-12 E-mails reach a real inbox

*Proves* NTF-7 · *Run* manual · *As* anonymous · *Today* pass

1. Before a release that changes e-mail, on a stack sending through the production SMTP settings, sign up with a Gmail address and an Outlook address, and ask for a reset code.

**Expected:** Each e-mail arrives within a minute, in the inbox (not spam), shows the sender name, and reads well on a computer and a phone, with the code easy to copy.
