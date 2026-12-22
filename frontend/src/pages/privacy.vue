<script setup lang="ts">
// The Privacy Policy (Security model SD-4; PRD PLT-4, PLT-5). It says what the
// site does today: a pull request that stores something new about people, keeps
// it for another time or sends it somewhere else changes this page and UPDATED.
import LegalPage from '@/components/LegalPage.vue'
import { CONTACT, HOST, HOST_COUNTRY, MAIL_PROVIDER, OPERATOR } from '@/utils/legal'

const UPDATED = '22 December 2026'
</script>

<template>
  <LegalPage
    title="Privacy Policy"
    description="What TechLearn stores about you, why, for how long, and how to have it deleted."
    :updated="UPDATED"
  >
    <p>
      TechLearn is run by {{ OPERATOR }} (“we”). We decide how your personal data is used here. This
      page says what we store, why, and what you can ask us to do. To ask anything, write to
      <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>.
    </p>

    <h2>1. In short</h2>
    <ul>
      <li>You can read every tutorial without an account.</li>
      <li>We don’t show adverts, use analytics or tracking services, or sell your data.</li>
      <li>With an account, we store what the account needs and your learning progress.</li>
      <li>You can ask for a copy of your data, or have it deleted.</li>
    </ul>

    <h2>2. If you read without an account</h2>
    <ul>
      <li>
        <strong>On your device:</strong> your browser remembers how far you have read in each
        tutorial and how long you spent on it. This stays on your device until you clear the site’s
        data.
      </li>
      <li>
        <strong>On our server:</strong> like most websites, ours writes a log line for each request:
        your IP address, your browser’s name and version, the page and the time. We use the logs to
        keep the site working and safe.
      </li>
    </ul>

    <h2>3. If you have an account</h2>
    <ul>
      <li>
        <strong>Your account:</strong> e-mail address, username, name, role, when you joined and
        last signed in, and when you confirmed that you are 16 or older. We don’t ask for your date
        of birth. Your password is stored only in a scrambled form (a hash) that we can’t read.
      </li>
      <li>
        <strong>Your learning:</strong> the tutorials you open, how far you get, the time you spend,
        and your quiz, flashcard and step-by-step results.
      </li>
      <li>
        <strong>Your sign-ins:</strong> when each one started and was last used, and the kind of
        browser and device, such as “Firefox on Windows”. Our security logs also record the IP
        address of sign-ins, failed attempts and changes to your sign-in settings.
      </li>
      <li>
        <strong>Two-step sign-in</strong>, if you use it: the encrypted key your authenticator app
        shares with us, and hashes of your recovery codes.
      </li>
      <li>
        <strong>E-mails we send you:</strong> the kind of e-mail, your address, when it was sent and
        whether that worked. We send only e-mails about your account, such as codes and invitations.
      </li>
      <li>
        <strong>If you write, review or manage tutorials:</strong> your work, the files you upload,
        your editor settings, your notifications, and a record of who wrote, reviewed and published
        what. Unsaved work is also kept in your browser.
      </li>
    </ul>

    <h2>4. Why we may use it</h2>
    <ul>
      <li>
        <strong>To give you what you asked for</strong> (our contract with you): your account,
        progress, sign-ins and account e-mails.
      </li>
      <li>
        <strong>To keep the site safe and working</strong> (our legitimate interest): logs, limits
        on failed sign-ins, the record of e-mails, and backups.
      </li>
    </ul>
    <p>
      If we ever want to use your data for something else, such as counting readers, we will change
      this page first, and ask you where the law says we must.
    </p>

    <h2>5. Cookies and browser storage</h2>
    <p>We set cookies only when you sign in, and they are needed to keep you signed in:</p>
    <ul>
      <li>
        <strong>refresh_token</strong> keeps you signed in. Scripts on the page can’t read it.
      </li>
      <li><strong>tl_signed_in</strong> only says that you are signed in.</li>
    </ul>
    <p>
      Both last up to 30 days, and signing out removes them. Your browser’s storage holds your
      reading progress, your place in the tutorial list, a note that we have checked whether you are
      signed in, and an author’s unsaved work. None of it is used to track you.
    </p>

    <h2>6. Who else receives data</h2>
    <ul>
      <li>
        <strong>Our hosting company</strong>, {{ HOST }}, runs the server your data is on. The
        server is in {{ HOST_COUNTRY }}.
      </li>
      <li>
        <strong>Our e-mail provider</strong>, {{ MAIL_PROVIDER }}, receives your address and the
        e-mails we send you.
      </li>
      <li>
        <strong>Sentry</strong> (Functional Software, Inc.), if we turn on error reports, receives
        technical details when something breaks, stored in the European Union. We remove names,
        e-mail addresses, cookies and what you typed before sending them, and tell Sentry not to
        store IP addresses.
      </li>
      <li>
        <strong>Other sites shown in a tutorial.</strong> Some tutorials include videos from YouTube
        or Vimeo, or pictures and simulations from other sites. When you open such a tutorial, your
        browser contacts that site, which sees your IP address and may set its own cookies. Its own
        privacy policy applies.
      </li>
      <li><strong>Authorities</strong>, only when the law requires it.</li>
    </ul>
    <p>
      If you live outside {{ HOST_COUNTRY }}, your data is stored outside your country. Where your
      law asks for it, we rely on agreements that protect it there.
    </p>
    <p>
      People on our team who manage accounts can see your account details. Your name may be shown
      beside tutorials you write.
    </p>

    <h2>7. How long we keep it</h2>
    <ul>
      <li>
        <strong>Your account and learning progress:</strong> until your account is deleted. Progress
        in a tutorial also goes if we delete that tutorial.
      </li>
      <li><strong>Sign-in records:</strong> 30 days after the sign-in.</li>
      <li>
        <strong>Sign-up and password-reset codes:</strong> minutes. An e-mail that couldn’t be sent
        can be kept for up to 30 days.
      </li>
      <li>
        <strong>Server and security logs:</strong> until newer entries replace them. The logs have a
        fixed size, not a fixed number of days.
      </li>
      <li>
        <strong>The record of e-mails, and notifications:</strong> until your account is deleted. We
        plan to delete them sooner automatically, and will update this page when we do.
      </li>
      <li>
        <strong>Backups:</strong> encrypted copies, usually replaced within about a week. Something
        you delete stays in them until then.
      </li>
    </ul>

    <h2>8. Deleting your account</h2>
    <p>
      Write to us from the e-mail address of your account. Within one month we delete your account
      and your progress, sign-in records, notifications and the record of e-mails sent to you.
      Tutorials you wrote for TechLearn can stay, as the
      <RouterLink to="/terms">Terms of Use</RouterLink> say.
    </p>

    <h2>9. Your rights</h2>
    <p>Wherever you live, you can ask us to:</p>
    <ul>
      <li>tell you what we store about you, and give you a copy in a common file format;</li>
      <li>correct something that is wrong;</li>
      <li>delete your data, or stop or limit how we use it.</li>
    </ul>
    <p>
      It is free, and we answer within one month. We may first check that it is really you. If you
      aren’t happy with our answer, you can complain to the data protection authority where you
      live, if there is one.
    </p>

    <h2>10. Younger learners</h2>
    <p>
      You must be 16 or older to create an account. Younger learners can join only by invitation
      through a school or course, which is responsible for a parent’s or guardian’s consent. If you
      think a child has an account without it, tell us and we will delete it.
    </p>

    <h2>11. Keeping it safe</h2>
    <p>
      The connection to the site and our backups are encrypted, and the people who manage TechLearn
      use two-step sign-in. No site can promise perfect safety. If a breach puts you at risk, we
      will tell you and the authorities as the law requires.
    </p>

    <h2>12. Changes to this page</h2>
    <p>
      The date at the top shows the latest version. If a change matters to people with accounts, we
      will tell them before it applies.
    </p>
  </LegalPage>
</template>
