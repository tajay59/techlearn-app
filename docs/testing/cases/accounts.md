# Test cases: accounts and access

Cases for PRD section 6.3 (ACC-1 to ACC-6 and ACC-8). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

E-mails are read in Mailpit in the test stack (Test Strategy TC-4) and in a real inbox in the manual pass (TC-NTF-12).

## ACC-1 Sign up

### TC-ACC-01 Sign up with an e-mail code and become a learner

*Proves* ACC-1, NTF-7 · *Run* auto, J-2 · *As* anonymous · *Today* pass, with FLOW-19

1. Open `/register`. Enter a username, a new e-mail address and a password that meets the rules; confirm the password; tick "I am 16 or older".
2. Read the code in the e-mail "Verify your TechLearn email" and enter it.
3. Choose the button on the last step.

**Expected:** Step 1 moves to "Verify your email" with a countdown of 5 minutes. Step 2 shows "Account created!" and the person is signed in, with the role student. Step 3 leads to the home page (FLOW-19: the button says "Go to dashboard"). A welcome e-mail arrives. Without the tick, step 1 stays and says "You must be 16 or older to create an account", and nothing is sent (Security SD-12).

### TC-ACC-02 A wrong code is refused, and repeated wrong codes stop

*Proves* ACC-1, ACC-5 · *Run* auto, J-2 · *As* anonymous · *Today* pass

1. Start a sign-up and enter a wrong code.
2. Enter wrong codes until the tenth attempt; then enter the right code.

**Expected:** Each wrong code shows an error and no account is created. After 10 wrong attempts the right code is refused too, with "Too many attempts. Request a new code."

### TC-ACC-03 A code expires after 5 minutes

*Proves* ACC-1 · *Run* auto (API level; clock control) · *As* anonymous · *Today* pass

1. Start a sign-up, wait until the countdown ends (or expire the code in the test), then enter the code.

**Expected:** The code is refused; no account is created; Resend sends a new code that works.

### TC-ACC-04 Resend a code

*Proves* ACC-1 · *Run* auto, J-2 · *As* anonymous · *Today* pass

1. Start a sign-up and choose Resend.
2. Try to resend again at once.

**Expected:** Step 1 shows "Code resent" and a new e-mail arrives; the newest code works. Step 2 is held back by a cooldown shown on the button.

### TC-ACC-05 An address or username already in use

*Proves* ACC-1 · *Run* auto, J-2 · *As* anonymous · *Today* pass

1. Sign up with the seed student's e-mail address and a new username.
2. Sign up with a new address and the seed student's username.

**Expected:** Step 1 moves on to the code step exactly as for a new address; no code is sent, and the address's owner gets the e-mail "You already have a TechLearn account" with links to sign in and reset the password (at most one in 15 minutes). Step 2 shows "That username is taken. Choose another." and nothing is sent (Security SD-11).

### TC-ACC-06 Password and username rules

*Proves* ACC-1 · *Run* auto, J-2 · *As* anonymous · *Today* pass, with FLOW-13

1. On `/register`, try a 7-character password, one without an uppercase letter, one without a special character, and two passwords that don't match.
2. Try a username with a space, and one of 1 character.

**Expected:** Each shows its message under the field ("At least one uppercase letter", "At least one special character", "Passwords do not match", "Letters, numbers and underscores only", "At least 2 characters") and the form isn't sent. The rules differ between pages and the server (FLOW-13).

## ACC-2 Self sign-up on and off

### TC-ACC-07 An admin closes and reopens sign-up

*Proves* ACC-2 · *Run* auto, J-15 · *As* admin, anonymous · *Today* pass

1. As an admin, turn off open registration in Admin › Settings and save.
2. Signed out, try to sign up.
3. Turn it back on and sign up again.

**Expected:** Step 2 shows "Registration is currently closed." and no code is sent. Step 3 works as in TC-ACC-01. Invitations (TC-ACC-19) work while sign-up is closed.

## ACC-3 Log in, stay logged in, log out

### TC-ACC-08 Log in and return to the page asked for

*Proves* ACC-3 · *Run* auto, J-2 · *As* student · *Today* pass

1. Signed out, open `/profile`.
2. Sign in as the seed student.

**Expected:** Step 1 sends the reader to `/login?redirect=/profile`. Step 2 returns to `/profile`, signed in. Signing in from the Log in page with no `redirect` goes to the home page.

### TC-ACC-09 Stay signed in across visits

*Proves* ACC-3 · *Run* auto, J-2 · *As* student · *Today* pass

1. Sign in, then reload the page.
2. Close the browser context, keeping cookies, and open the site again.

**Expected:** Both times the person is still signed in without seeing the Log in page. The sign-in lasts up to 7 days without a visit.

### TC-ACC-10 Log out

*Proves* ACC-3 · *Run* auto, J-2 · *As* student · *Today* pass

1. Sign in, then choose Log out.
2. Press Back, then reload.

**Expected:** Step 1 opens `/login`. After step 2 the person is still signed out: guarded pages send them to Log in, and the old refresh cookie can't start a new session (the API refuses it).

### TC-ACC-11 Wrong password

*Proves* ACC-3 · *Run* auto, J-2 · *As* student · *Today* pass, with FLOW-12

1. Sign in with the seed student's address and a wrong password.
2. Sign in with an address that has no account.

**Expected:** Both show "Invalid email or password", the same for both, so the page doesn't reveal which addresses have accounts. Every other failure (lockout, rate limit, deactivated, offline) shows the same text today (FLOW-12).

### TC-ACC-12 A session that can't be renewed

*Proves* ACC-3 · *Run* auto, J-2 · *As* student, admin · *Today* fail (FLOW-14)

1. Sign in as the seed student and open `/profile`.
2. As an admin, deactivate the student. Wait for the student's access token to expire (or expire it in the test), then reload data on the student's page.

**Expected:** The student is told the session has ended and offered Log in, with a way back to the page. Today the app signs out silently and the waiting requests never finish (FLOW-14; APD default C-6).

## ACC-4 Reset a forgotten password

### TC-ACC-13 Reset a password with an e-mailed code

*Proves* ACC-4, NTF-7 · *Run* auto, J-3 · *As* student · *Today* pass

1. On `/login`, choose Forgot password and enter the seed student's address.
2. Enter the code from the e-mail "Your TechLearn password reset code".
3. Choose a new password that meets the rules.
4. Sign in with the old password, then with the new one.

**Expected:** Step 1 says "Check your email". Step 2 moves to "Set new password". Step 3 shows "Password updated!". In step 4 the old password fails and the new one works.

### TC-ACC-14 Reset for an address with no account

*Proves* ACC-4 · *Run* auto, J-3 · *As* anonymous · *Today* pass

1. Ask for a reset code for an address with no account.

**Expected:** The page behaves exactly as in TC-ACC-13 step 1 and moves on to the code step; no e-mail is sent.

### TC-ACC-15 Wrong and expired reset codes

*Proves* ACC-4, ACC-5 · *Run* auto, J-3 · *As* student · *Today* pass

1. Ask for a code and enter a wrong one.
2. Ask for a code and use it after 15 minutes (clock control in the test).
3. Ask for a code, enter wrong codes 10 times, then the right one.

**Expected:** Each shows "Invalid or expired code", and the password doesn't change.

### TC-ACC-16 The Reset page opened directly

*Proves* ACC-4 · *Run* auto, J-3 · *As* anonymous · *Today* pass

1. Open `/reset-password` without an e-mail address in the link.

**Expected:** The page goes back to Forgot password.

## ACC-5 Protection from password guessing

### TC-ACC-17 Repeated failures lock the account for 15 minutes, from that address only

*Proves* ACC-5 · *Run* auto, J-3 and API tests · *As* student · *Today* pass, with FLOW-12

1. Sign in with a wrong password 10 times within 15 minutes from one address (at API level, or slowly enough to stay under the per-address limit of 5 a minute).
2. Sign in with the right password from the same address.
3. Sign in with the right password from another address.
4. After 15 minutes (clock control), sign in with the right password from the first address.

**Expected:** Step 2 is refused: the API answers `429` with "Account locked due to too many failed attempts" and `Retry-After`; the page shows "Invalid email or password" (FLOW-12). Steps 3 and 4 succeed: the lockout counts failures per account and address, so someone else can't lock the owner out (Security SC-2).

### TC-ACC-23 Many failed sign-ins in a day e-mail the owner

*Proves* ACC-5 · *Run* API tests · *As* student · *Today* pass

1. At API level, fail to sign in 100 times in a day from many addresses, fewer than 10 from each.
2. Sign in with the right password.

**Expected:** At the 100th failure the owner gets one e-mail, "Many failed sign-ins to your TechLearn account", with a link to change the password; no second one that day. Step 2 succeeds: the account isn't locked for it (Security SC-2).

### TC-ACC-18 Too many attempts from one address

*Proves* ACC-5 · *Run* auto, API tests · *As* anonymous · *Today* pass

1. Send 6 sign-in attempts within a minute from one address.

**Expected:** The sixth is refused with `429` ("Too many login attempts") and `Retry-After`, before the password is checked. Kong's rate limit on the route also answers `429` when its own limit is reached.

## ACC-6 Edit my profile

### TC-ACC-19 Change my name, e-mail address and password

*Proves* ACC-6 · *Run* auto, J-17 · *As* student · *Today* fail (FLOW-17)

1. Signed in as the seed student, open `/profile` and change the display name.
2. Change the password, giving the current one.
3. Change the e-mail address, confirming the new one with a code.

**Expected:** Each change is saved and shown at once; the new password and address work at the next sign-in, and the old ones don't. Today Profile is read-only and none of this is possible (FLOW-17).

## ACC-8 Invitations

### TC-ACC-20 Invite an outside instructor as an author

*Proves* ACC-8, NTF-7 · *Run* auto, J-15 · *As* admin, invitee · *Today* pass

1. As an admin, in Admin › Users, choose Invite a user. Enter a full name, a new e-mail address and the role author; send.
2. Open the link in the invitation e-mail.
3. Enter a password twice and choose "Set password and sign in".

**Expected:** Step 1 confirms the invitation and lists the person in Users. The e-mail names the role and has a link to `/accept-invite?token=…`, valid for 7 days. Step 3 signs the person in as an author and opens `/dashboard`.

### TC-ACC-21 Invite a learner

*Proves* ACC-8 · *Run* auto, J-15 · *As* admin, invitee · *Today* pass

1. Invite a new address with the role student and accept the invitation.

**Expected:** The person is signed in as a student and lands on `/learn`.

### TC-ACC-22 A used, expired or damaged invitation link

*Proves* ACC-8 · *Run* auto, J-15 · *As* invitee · *Today* pass

1. Open the link from TC-ACC-20 again after accepting it.
2. Open an invitation link older than 7 days (clock control), and one with a changed token.

**Expected:** Each shows "This invitation link is invalid or has expired. Ask an administrator to send a new one." with a Log in link; no password can be set.
