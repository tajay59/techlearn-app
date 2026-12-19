// 500 readers at once, each with an open live-data WebSocket, while a test broker
// publishes (TRD CAP-1, PERF-7; PERF-3 and PERF-6 must still hold).
//
// Two scenarios run together:
//   sockets  READERS sockets on /ws/mqtt, opened over RAMP seconds and held for HOLD;
//            each measures how long broker messages take to reach it.
//   pages    the same readers' page views: one view per reader per minute.
// load/mqtt_publisher.py must publish on load/test/0 .. TOPICS-1 meanwhile.
//
//   READERS default 500   TOPICS default 10   RAMP default 30   HOLD default 5m
import ws from 'k6/ws';
import { check, sleep } from 'k6';
import exec from 'k6/execution';
import { Rate, Trend, Counter } from 'k6/metrics';
import { BASE, ORIGIN, READ_THRESHOLDS, clientIp, pageView, seedInfo } from './lib/common.js';

const READERS = Number(__ENV.READERS || 500);
const TOPICS = Number(__ENV.TOPICS || 10);
const RAMP = Number(__ENV.RAMP || 30);
const HOLD = __ENV.HOLD || '5m';
const holdMs = (() => { const m = /^(\d+)(s|m)$/.exec(HOLD); return Number(m[1]) * (m[2] === 'm' ? 60000 : 1000); })();

const delivery = new Trend('mqtt_delivery_ms', true);
const opened = new Rate('ws_opened');
const received = new Counter('mqtt_messages');

export const options = {
  scenarios: {
    sockets: {
      executor: 'per-vu-iterations', exec: 'socket', vus: READERS, iterations: 1,
      maxDuration: `${Math.ceil(holdMs / 1000) + RAMP + 60}s`,
    },
    pages: {
      executor: 'constant-arrival-rate', exec: 'page', startTime: `${RAMP}s`,
      rate: READERS, timeUnit: '1m', duration: HOLD,
      preAllocatedVUs: 50, maxVUs: 400,
    },
  },
  thresholds: {
    ...READ_THRESHOLDS,
    mqtt_delivery_ms: ['p(95)<2000'],   // PERF-7
    ws_opened: ['rate>0.99'],
  },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

export function socket() {
  const n = exec.vu.idInTest - 1;
  const ip = clientIp(n);
  const topic = `load/test/${n % TOPICS}`;
  const url = `${BASE.replace(/^http/, 'ws')}/ws/mqtt?broker_id=${seedInfo.broker_id}&topic=${encodeURIComponent(topic)}`;
  // Spread the opens over RAMP seconds, as readers arrive.
  const wait = (n / READERS) * RAMP * 1000;
  sleep(wait / 1000);
  const res = ws.connect(url, { headers: { Origin: ORIGIN, 'X-Forwarded-For': ip }, tags: { name: '/ws/mqtt' } }, (s) => {
    let openedAt = 0;
    s.on('open', () => { openedAt = Date.now(); });
    s.on('message', (data) => {
      try {
        const env = JSON.parse(data);
        const v = JSON.parse(env.value);
        // The first message is the cached latest value, older than the socket: skip it.
        if (v && v.t && v.t >= openedAt) {
          delivery.add(Date.now() - v.t);
          received.add(1);
        }
      } catch (e) { /* not a test message */ }
    });
    s.setTimeout(() => s.close(), holdMs + (RAMP * 1000 - wait));
  });
  opened.add(res && res.status === 101);
  check(res, { 'socket opened (101)': (r) => r && r.status === 101 });
}

export function page() {
  pageView(clientIp(Math.floor(Math.random() * READERS)));
}
