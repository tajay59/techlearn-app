// Shared by the k6 scenarios in load/ (see load/README.md).
import http from 'k6/http';
import { SharedArray } from 'k6/data';
import { Counter, Rate } from 'k6/metrics';

export const BASE = __ENV.BASE_URL || 'http://nginx';
export const ORIGIN = __ENV.ORIGIN || 'http://localhost';
export const MEDIA = __ENV.MEDIA || '';           // e.g. /media/<asset id>; skipped when empty
const SEED = __ENV.SEED || '/data/seed.json';

// SharedArray keeps one copy of the seed for all VUs instead of one each.
export const slugs = new SharedArray('slugs', () => JSON.parse(open(SEED)).slugs);
export const tutorialIds = new SharedArray('ids', () => JSON.parse(open(SEED)).tutorial_ids);
export const drafts = new SharedArray('drafts', () => JSON.parse(open(SEED)).drafts);
export const students = new SharedArray('students', () => JSON.parse(open(SEED)).students);
export const seedInfo = new SharedArray('info', () => {
  const s = JSON.parse(open(SEED));
  return [{ broker_id: s.broker_id, run: s.run }];
})[0];

// 401 from the silent refresh is what an anonymous reader gets; it is not a failure.
http.setResponseCallback(http.expectedStatuses({ min: 200, max: 399 }, 401));

export const serverErrors = new Rate('server_errors');      // 5xx share (TRD PERF-6)
export const rateLimited = new Counter('rate_limited');     // 429s, reported, not failures

// Each simulated reader gets its own public-looking address in 100.64.0.0/10.
// nginx trusts only private ranges, so it takes this one from X-Forwarded-For and
// Kong's per-client limits count each reader separately, as on the real site.
export function clientIp(n) {
  return `100.${64 + ((n >> 16) & 63)}.${(n >> 8) & 255}.${n & 255}`;
}

export function pick(list) {
  return list[Math.floor(Math.random() * list.length)];
}

function record(res) {
  for (const r of Array.isArray(res) ? res : [res]) {
    serverErrors.add(r.status >= 500);
    if (r.status === 429) rateLimited.add(1);
  }
  return res;
}

function req(method, path, name, kind, ip, body, token) {
  const headers = { 'X-Forwarded-For': ip };
  if (body !== null && body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  return [method, `${BASE}${path}`, body === undefined ? null : body, { headers, tags: { name, kind } }];
}

export function send(method, path, name, kind, ip, body, token) {
  const [m, url, b, params] = req(method, path, name, kind, ip, body, token);
  return record(http.request(m, url, b, params));
}

// What the SPA asks for when it starts: the page itself, a silent refresh, the theme.
function boot(ip, path) {
  record(http.get(`${BASE}${path}`, { headers: { 'X-Forwarded-For': ip }, tags: { name: 'SPA html', kind: 'static' } }));
  record(http.batch([
    req('POST', '/api/v1/auth/refresh', 'POST /auth/refresh', 'api', ip, null),
    req('GET', '/api/v1/settings/theme', 'GET /settings/theme', 'api', ip),
  ]));
}

export function pageHome(ip) {
  boot(ip, '/');
  record(http.batch([
    req('GET', '/api/v1/tracks', 'GET /tracks', 'api', ip),
    req('GET', '/api/v1/tutorials/public/stats', 'GET /tutorials/public/stats', 'api', ip),
    req('GET', '/api/v1/settings/banners', 'GET /settings/banners', 'api', ip),
  ]));
}

export function pageLearn(ip) {
  boot(ip, '/learn');
  const page = 1 + Math.floor(Math.random() * 5);
  send('GET', `/api/v1/tutorials/published?page=${page}&per_page=20`, 'GET /tutorials/published', 'api', ip);
}

export function pageTutorial(ip, slug) {
  boot(ip, `/tutorial/${slug}`);
  record(http.batch([
    req('GET', `/api/v1/tutorials/by-slug/${slug}`, 'GET /tutorials/by-slug/{slug}', 'api', ip),
    req('GET', `/api/v1/tutorials/by-slug/${slug}/page-tree`, 'GET /tutorials/by-slug/{slug}/page-tree', 'api', ip),
  ]));
  if (MEDIA) {
    record(http.get(`${BASE}${MEDIA}`, { headers: { 'X-Forwarded-For': ip }, tags: { name: 'GET /media/{id}', kind: 'media' } }));
  }
}

// Half the views are tutorials, as readers mostly arrive from search or a link.
export function pageView(ip) {
  const r = Math.random();
  if (r < 0.5) pageTutorial(ip, pick(slugs));
  else if (r < 0.8) pageHome(ip);
  else pageLearn(ip);
}

export const READ_THRESHOLDS = {
  'http_req_duration{kind:api}': ['p(95)<300', 'p(99)<500'],   // PERF-3
  server_errors: ['rate<0.01'],                                // PERF-6
};
