import http from 'k6/http';
import { check } from 'k6';

const base = __ENV.BASE_URL || 'http://localhost:8080';
const scenario = __ENV.SCENARIO || 'baseline';
if (!['baseline', 'degraded'].includes(scenario)) {
  throw new Error('SCENARIO must be baseline or degraded');
}
const degraded = scenario === 'degraded';

export const options = {
  vus: 5,
  duration: '30s',
  thresholds: {
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.99'],
    http_req_duration: degraded ? ['p(95)>2500', 'p(95)<6000'] : ['p(95)<500'],
  },
};

export default function () {
  const response = http.get(base + '/orders', { timeout: '10s', tags: { scenario } });
  check(response, {
    'status is 200': (r) => r.status === 200,
    'synthetic order returned': (r) => {
      try { return r.json('orders.0.id') === 'synthetic-001'; }
      catch (_) { return false; }
    },
  });
}
