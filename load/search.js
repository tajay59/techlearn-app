// Search with the seeded library of 10,000 tutorials (TRD PERF-5, CAP-2).
//
//   RATE      searches a second (default 5)
//   DURATION  default 1m
import { clientIp, send } from './lib/common.js';

const RATE = Number(__ENV.RATE || 5);

// Words from load/seed.py: common ones match thousands of tutorials, rare ones about 1%.
const COMMON = ['sensor', 'voltage', 'circuit', 'firmware', 'temperature', 'motor', 'protocol',
  'wireless', 'telemetry', 'calibration', 'oscilloscope', 'controller', 'feedback', 'battery'];
const RARE = ['thermistor', 'optocoupler', 'mosfet', 'zigbee', 'modbus', 'kalman', 'nyquist',
  'watchdog', 'jtag', 'fpga'];

export const options = {
  scenarios: {
    searchers: {
      executor: 'constant-arrival-rate',
      rate: RATE,
      timeUnit: '1s',
      duration: __ENV.DURATION || '1m',
      preAllocatedVUs: Math.max(10, RATE * 4),
      maxVUs: Math.max(100, RATE * 40),
    },
  },
  thresholds: {
    'http_req_duration{kind:search}': ['p(95)<500'],   // PERF-5
    server_errors: ['rate<0.01'],
  },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

function query() {
  const r = Math.random();
  const one = (l) => l[Math.floor(Math.random() * l.length)];
  if (r < 0.5) return one(COMMON);
  if (r < 0.75) return one(RARE);
  return `${one(COMMON)} ${one(COMMON)}`;
}

export default function () {
  const ip = clientIp(Math.floor(Math.random() * 500));
  send('GET', `/api/v1/search?q=${encodeURIComponent(query())}&page=1&per_page=20`,
    'GET /search', 'search', ip);
}
