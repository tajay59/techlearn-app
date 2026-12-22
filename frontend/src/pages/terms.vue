<script setup lang="ts">
// The Terms of Use (Security model SD-12; PRD PLT-1, PLT-6, PLT-7). The text is
// the product owner's: change UPDATED with it, in the same pull request.
import { onMounted } from 'vue'
import { setPageMeta } from '@/utils/pageMeta'
import SiteNav from '@/components/SiteNav.vue'
import SiteFooter from '@/components/SiteFooter.vue'

const UPDATED = '22 December 2026'
const OPERATOR = 'Yana Creations'
const CONTACT = 'TODO-CONTACT'
const LAW = 'TODO-LAW'

onMounted(() =>
  setPageMeta('Terms of Use · techlearn', 'The rules for using TechLearn and its tutorials.'),
)
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />

    <article class="terms max-w-content mx-auto px-4 sm:px-5 md:px-7 py-12">
      <h1 class="display text-[32px] font-semibold text-b-ink mb-2">Terms of Use</h1>
      <p class="text-[13px] text-b-muted">Last updated {{ UPDATED }}</p>

      <p>
        TechLearn is run by {{ OPERATOR }} (“we”). These terms apply when you use this site. By
        creating an account you agree to them. If you don’t agree, please don’t use the site.
      </p>

      <h2>1. Reading is free</h2>
      <p>
        You can read every published tutorial without paying and without an account. You need an
        account only to save your progress and quiz scores, and for features that say so.
      </p>

      <h2>2. Your account</h2>
      <ul>
        <li>You must be 16 or older to create an account.</li>
        <li>
          If you are younger, you can have an account only by invitation, through your school or
          course. The school or course is responsible for getting your parent’s or guardian’s
          consent first.
        </li>
        <li>Use an e-mail address that is yours, and keep your password to yourself.</li>
        <li>Tell us if you think someone else has used your account.</li>
        <li>You can ask us to delete your account at any time, at the address in section 11.</li>
      </ul>

      <h2>3. Using the site fairly</h2>
      <p>Please don’t:</p>
      <ul>
        <li>break the law, or harass or impersonate anyone;</li>
        <li>use someone else’s account, or try to get into parts of the site not meant for you;</li>
        <li>
          overload, disrupt or attack the site, or the devices and brokers that send its live data;
        </li>
        <li>upload malware, or anything you have no right to share.</li>
      </ul>
      <p>
        If you find a security problem, tell us privately before you tell anyone else, and don’t
        look at or change other people’s data.
      </p>

      <h2>4. Using what you learn from</h2>
      <p>Unless a tutorial says otherwise:</p>
      <ul>
        <li>
          its text and images are under the
          <a
            href="https://creativecommons.org/licenses/by-nc-sa/4.0/"
            target="_blank"
            rel="noopener noreferrer"
            >Creative Commons BY-NC-SA 4.0 licence</a
          >: you may share and adapt them if you credit the source, don’t use them commercially, and
          share your version under the same licence;
        </li>
        <li>
          its code is under the
          <a href="https://opensource.org/license/mit" target="_blank" rel="noopener noreferrer"
            >MIT licence</a
          >: you may use it in your own projects, commercial ones too, if you keep the licence
          notice.
        </li>
      </ul>
      <p>
        These licences don’t cover the TechLearn name and logo, the site itself, or material that
        belongs to someone else.
      </p>

      <h2>5. If you write tutorials</h2>
      <p>This section is for people we invite as authors.</p>
      <ul>
        <li>You keep the copyright in your tutorials.</li>
        <li>
          You give us permanent permission to publish them under the licences in section 4, to edit
          them, including after they are published, and to keep them published if you leave.
        </li>
        <li>
          You confirm that the work is yours, or that you have permission to use it and have
          credited its source.
        </li>
        <li>We review tutorials before publishing them, and may decline or unpublish one.</li>
      </ul>

      <h2>6. Building things safely</h2>
      <p>
        Tutorials can involve electricity, heat, batteries and tools. Check the ratings of your own
        parts, follow their makers’ instructions, and get help from someone experienced if you
        aren’t sure. Younger learners should work with an adult.
      </p>
      <p>
        Live readings and simulations are for learning. They can be late, wrong or missing, so don’t
        rely on them where a mistake could hurt someone or damage something.
      </p>

      <h2>7. The parts catalogue</h2>
      <p>
        The shop lists the parts our tutorials use. You can’t order or pay on this site today.
        Prices and stock are a guide and can change.
      </p>

      <h2>8. Other sites</h2>
      <p>
        Some tutorials link to, or show, videos, simulations and pages from other sites. Those sites
        have their own terms, and we don’t control them.
      </p>

      <h2>9. Changes, and closing accounts</h2>
      <ul>
        <li>We may change or stop parts of the site, and it may sometimes be unavailable.</li>
        <li>
          We may suspend or close an account that breaks these terms. Unless it is urgent or the law
          prevents it, we will tell you why, and you can ask us to look again.
        </li>
        <li>
          We may update these terms. The date at the top shows the latest version. If a change
          matters to people with accounts, we will tell them before it applies.
        </li>
      </ul>

      <h2>10. Our responsibility to you</h2>
      <p>
        We take care over the tutorials and the site, but we provide them free and as they are. We
        can’t promise that they are free of mistakes or suit your project. As far as the law allows,
        we aren’t responsible for losses that come from using them.
      </p>
      <p>
        Nothing in these terms limits responsibility that the law doesn’t let us limit, or takes
        away rights you have as a consumer.
      </p>

      <h2>11. Law and contact</h2>
      <p>
        The law of {{ LAW }} applies to these terms. If you live somewhere whose consumer law
        protects you more, you keep that protection.
      </p>
      <p>
        Questions, or something to report? Write to
        <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>.
      </p>
    </article>

    <SiteFooter />
  </div>
</template>

<style scoped>
.terms > p,
.terms > ul {
  max-width: 68ch;
  margin-top: 0.75rem;
  font-size: 15px;
  line-height: 1.65;
}
.terms > h1 + p {
  margin-top: 0;
  font-size: 13px;
}
.terms h2 {
  margin-top: 2.25rem;
  font-size: 19px;
  font-weight: 600;
}
.terms ul {
  padding-left: 1.25rem;
  list-style: disc;
}
.terms li + li {
  margin-top: 0.4rem;
}
.terms a {
  text-decoration: underline;
  text-underline-offset: 2px;
  overflow-wrap: anywhere;
}
</style>
