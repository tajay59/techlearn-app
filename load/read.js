// Readers without an account: home, the tutorial list, tutorials (TRD PERF-3, PERF-6).
// Runs page views at a fixed rate; run it at several rates to find where the targets
// stop holding. See load/README.md.
//
//   RATE      page views a second (default 10)
//   DURATION  how long to hold that rate (default 2m)
//   READERS   how many different readers (addresses) the views come from (default 500)
import { clientIp, pageView, READ_THRESHOLDS } from './lib/common.js';

const RATE = Number(__ENV.RATE || 10);
const READERS = Number(__ENV.READERS || 500);

export const options = {
  scenarios: {
    readers: {
      executor: 'constant-arrival-rate',
      rate: RATE,
      timeUnit: '1s',
      duration: __ENV.DURATION || '2m',
      preAllocatedVUs: Math.max(20, RATE * 4),
      maxVUs: Math.max(200, RATE * 40),
    },
  },
  thresholds: READ_THRESHOLDS,
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
  pageView(clientIp(Math.floor(Math.random() * READERS)));
}
