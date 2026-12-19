// Authors saving and students recording progress (TRD PERF-4).
//
// Authors: one per seeded draft; each takes the editing lock, then saves its page
// tree every SAVE_EVERY seconds (the builder's autosave) and sends the lock
// heartbeat. Students: each posts reading progress every 15 s, as the tutorial page
// does (pages/tutorial/[slug].vue).
//
//   DURATION    default 3m
//   SAVE_EVERY  seconds between an author's saves (default 5)
import { sleep } from 'k6';
import exec from 'k6/execution';
import { clientIp, drafts, pick, send, students, tutorialIds } from './lib/common.js';

const DURATION = __ENV.DURATION || '3m';
const SAVE_EVERY = Number(__ENV.SAVE_EVERY || 5);

export const options = {
  scenarios: {
    authors: {
      executor: 'constant-vus', exec: 'author', vus: drafts.length, duration: DURATION,
    },
    students: {
      executor: 'constant-vus', exec: 'student', vus: students.length, duration: DURATION,
    },
  },
  thresholds: {
    'http_req_duration{kind:write}': ['p(95)<1000'],   // PERF-4
    server_errors: ['rate<0.01'],
  },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

let mine = -1;   // this VU's draft: the first one whose lock it gets

export function author() {
  if (mine < 0) {
    // VU numbers are shared by all scenarios, so take the first free draft instead.
    for (let i = 0; i < drafts.length && mine < 0; i++) {
      const n = (exec.vu.idInTest + i) % drafts.length;
      const r = send('POST', `/api/v1/tutorials/${drafts[n].tutorial_id}/lock/acquire`, 'POST /tutorials/{id}/lock/acquire',
        'lock', clientIp(10000 + n), null, drafts[n].token);
      if (r.status === 200) mine = n;
    }
    if (mine < 0) { sleep(SAVE_EVERY); return; }   // more authors than drafts
    sleep(Math.random() * SAVE_EVERY);   // spread the authors out
  }
  const d = drafts[mine];
  const ip = clientIp(10000 + mine);
  const tree = JSON.parse(JSON.stringify(d.page_tree));
  tree.layout[1].props.text += ` Edit ${exec.vu.iterationInScenario}.`;
  send('PUT', `/api/v1/tutorials/${d.tutorial_id}/page-tree`, 'PUT /tutorials/{id}/page-tree', 'write', ip,
    JSON.stringify(tree), d.token);
  if (exec.vu.iterationInScenario % 12 === 11) {
    send('PUT', `/api/v1/tutorials/${d.tutorial_id}/lock/heartbeat`, 'PUT /tutorials/{id}/lock/heartbeat', 'lock', ip, null, d.token);
  }
  sleep(SAVE_EVERY);
}

export function student() {
  const n = exec.vu.idInTest % students.length;
  const ip = clientIp(20000 + n);
  if (exec.vu.iterationInScenario === 0) sleep(Math.random() * 15);
  const pct = Math.min(100, 5 * (exec.vu.iterationInScenario + 1));
  send('PUT', `/api/v1/progress/${pick(tutorialIds)}`, 'PUT /progress/{id}', 'write', ip,
    JSON.stringify({ read_percentage: pct, last_block_id: 'b3', time_spent_seconds: 15 * (exec.vu.iterationInScenario + 1) }),
    students[n]);
  sleep(15);
}
