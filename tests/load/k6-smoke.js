// k6 yük ve performans testi (Faz 10)
// Kullanım: k6 run -e BASE_URL=http://127.0.0.1:8000 tests/load/k6-smoke.js

import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "15s", target: 10 },
    { duration: "30s", target: 25 },
    { duration: "15s", target: 0 },
  ],
  thresholds: {
    http_req_duration: ["p(95)<500", "p(99)<1000"],
    http_req_failed: ["rate<0.01"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";

export default function () {
  const healthRes = http.get(`${BASE_URL}/health`);
  check(healthRes, {
    "health status 200": (r) => r.status === 200,
    "health has security headers": (r) =>
      r.headers["X-Content-Type-Options"] === "nosniff",
  });

  const integrationsRes = http.get(
    `${BASE_URL}/api/v1/integrations/nearby?lat=41.0082&lon=28.9784&radius_m=2000`,
  );
  check(integrationsRes, {
    "integrations status 200 or 429": (r) => r.status === 200 || r.status === 429,
  });

  sleep(0.5);
}
