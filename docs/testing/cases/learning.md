# Test cases: learning and progress

Cases for PRD section 6.2 (LRN-1 to LRN-7). The format, the seed and the meaning of *Run* and *Today* are in the [test plan](../README.md#4-the-case-catalogue). Checked against `main` at `c6ca915`.

## LRN-1 Place remembered on this device

### TC-LRN-01 An anonymous reader resumes where they stopped

*Proves* LRN-1 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. Signed out, open the seed's published tutorial and scroll about halfway. Wait 15 seconds.
2. Go to `/learn`, then open the same tutorial again.

**Expected:** The page scrolls back to the last block read and says "Resuming at n%", where n is about where the reader stopped. The progress bar shows the same figure.

### TC-LRN-02 Home offers to resume the last tutorial

*Proves* LRN-1 · *Run* auto, J-1 · *As* anonymous · *Today* fail (TPF-6)

1. After TC-LRN-01, open `/` and choose Continue where you left off.

**Expected:** The tutorial read most recently opens at the last block read.

### TC-LRN-03 Clearing the browser's data forgets the place

*Proves* LRN-1 · *Run* auto, J-1 · *As* anonymous · *Today* pass

1. After TC-LRN-01, clear the site's data in the browser (a new browser context in the test).
2. Open the tutorial again.

**Expected:** The tutorial opens at the top with no "Resuming" message. Nothing about the earlier reading reached the server.

## LRN-2 Progress saved to the account

### TC-LRN-04 Progress follows a learner to another device

*Proves* LRN-2 · *Run* auto, J-12 · *As* student · *Today* pass

1. Signed in as the seed student in one browser, read the seed's published tutorial to about 60%. Wait 15 seconds, then leave the page.
2. In a second browser (another context, nothing shared), sign in as the same student and open the tutorial.

**Expected:** The second browser resumes at the last block read, about 60%, with "Resuming at n%".

### TC-LRN-05 Reading done before signing in

*Proves* LRN-1, LRN-2 · *Run* auto, J-12 · *As* anonymous → student · *Today* fail (TPF-17) (today's rule)

1. Signed out, read a tutorial the student has never opened to about 40%.
2. Sign in as the seed student and open the same tutorial.

**Expected:** Today the tutorial's device progress is merged into the account when the tutorial is opened while signed in, so it resumes at about 40%, and Profile lists it afterwards. *Changes with* Data Schema D-12: at sign-in the app asks "Add the reading progress on this device to your account?", and the device copy is cleared either way.

### TC-LRN-06 Finishing a tutorial marks it complete

*Proves* LRN-2, LRN-3 · *Run* auto, J-12 · *As* student · *Today* fail (TPF-17)

1. Signed in as the seed student, read a tutorial to the end.

**Expected:** The progress bar reaches 100% and the tutorial is marked complete. Profile counts it under Completed.

## LRN-3 My learning

### TC-LRN-07 Profile lists started and finished tutorials

*Proves* LRN-3 · *Run* auto, J-12 · *As* student · *Today* fail (TPF-17), with FLOW-4

1. After TC-LRN-04 and TC-LRN-06, open `/profile` (nothing links to it yet: FLOW-4).
2. Sort by Last accessed, then Progress, then Started.
3. Choose a tutorial in the list.

**Expected:** "My Learning" shows the totals Started, Completed and Time spent, and one card per tutorial with its progress and difficulty. Each sort reorders the cards accordingly. Step 3 opens the tutorial at the last block read. *Changes with* APD F-2: the header links to "My learning".

### TC-LRN-08 A learner who hasn't started anything

*Proves* LRN-3 · *Run* auto, J-12 · *As* a new student · *Today* pass

1. Sign up a new student (or use one with no progress) and open `/profile`.

**Expected:** "No tutorials started yet", and totals of zero. No error.

### TC-LRN-09 A started tutorial that is no longer published

*Proves* LRN-3 · *Run* auto, J-12 · *As* student, admin · *Today* fail (TPF-17)

1. As the student, start a tutorial. As an admin, unpublish it.
2. As the student, open `/profile`.

**Expected:** The page still loads. The tutorial is either left out or shown as "Tutorial unavailable", without a link that leads nowhere.

## LRN-4 Quizzes

### TC-LRN-10 Answer a quiz and see the result

*Proves* LRN-4 · *Run* auto, J-12 · *As* student · *Today* fail (TPF-17)

1. Signed in as the seed student, open the every-block tutorial and answer its quiz, with some answers wrong.
2. Choose "Check answers".

**Expected:** The score is shown as a percentage, with whether it passes the quiz's pass mark (70% unless the author set another). Right and wrong answers are marked, unless the author turned that off. The result is saved to the account: Profile's card for the tutorial says "*n*/*m* quizzes passed".

### TC-LRN-11 Try a quiz again

*Proves* LRN-4 · *Run* auto, J-12 · *As* student · *Today* fail (TPF-17)

1. After TC-LRN-10, choose "Try again", answer every question correctly and submit.
2. In the builder, as the author, turn off retries for the quiz, save and push it live (or republish). As the student, reload and open the quiz.

**Expected:** Step 1 clears the answers and shows the new score. Step 2 offers no "Try again" after a submission.

## LRN-5 Signed-out readers on quizzes and polls

### TC-LRN-12 A signed-out reader answers a quiz

*Proves* LRN-4, LRN-5, PLT-1 · *Run* auto, J-12 · *As* anonymous · *Today* pass, with FLOW-18

1. Signed out, open the every-block tutorial, answer its quiz and choose "Check answers".
2. Reload, go to the quiz, choose "Sign in" under it and sign in as the seed student.

**Expected:** Step 1 shows the score, the right and wrong answers and the explanations; no error, and nothing is sent to the server. Before checking, the quiz says "Sign in to save your score". Step 2 returns to the tutorial signed in, and the next result is saved to the account. Answers picked before signing in are lost (FLOW-18).

### TC-LRN-13 A signed-out reader sees "Log in to participate" on a poll

*Proves* LRN-5 · *Run* auto, J-12 · *As* anonymous · *Today* fail (TPF-3)

1. Signed out, open the every-block tutorial and go to the poll.

**Expected:** The poll shows "Log in to participate" and its options can't be submitted. Today a signed-out reader can vote, and the vote is kept only in the open page (TPF-3).

## LRN-6 Polls

### TC-LRN-14 Vote in a poll and see how everyone voted

*Proves* LRN-6 · *Run* auto, J-12 · *As* student, a second student · *Today* fail (LRN-6 partial, TPF-3)

1. The poll's settings show results to everyone. As the seed student, vote for option A.
2. As a second student, in another browser, vote for option B.
3. Reload both pages.

**Expected:** Each voter sees the totals of both votes (A 1, B 1, or 50% each), and the totals survive a reload. A second vote by the same student is refused (Data Schema: the first vote is final). With results set to "voters only", a signed-out reader sees no totals; with "nobody", no one does. Today each page shows only its own vote, nothing is saved, and "Vote again" lets the reader vote repeatedly.

## LRN-7 Flashcards and procedures

### TC-LRN-15 Procedure steps stay ticked

*Proves* LRN-7 · *Run* auto, J-12 · *As* student · *Today* pass

1. Signed in as the seed student, tick the first two steps of the every-block tutorial's procedure.
2. Reload; then open the tutorial in a second browser signed in as the same student.

**Expected:** Both times the first two steps are still ticked and the rest are not.

### TC-LRN-16 Flashcard progress is kept

*Proves* LRN-7, BLK-1 · *Run* auto, J-12 · *As* author, student · *Today* pass since PR #60

1. As the seed author, add a flashcard deck to a tutorial and save.
2. Publish it through the workflow. As the seed student, mark one card "known" and one "learning", then reload.

**Expected:** Step 1 saves. Step 2 keeps both cards' state after the reload and on another device.
