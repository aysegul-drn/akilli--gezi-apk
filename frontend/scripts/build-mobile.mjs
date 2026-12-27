import { spawnSync } from 'node:child_process';

const apiUrl = process.env.MOBILE_API_URL ?? process.env.NEXT_PUBLIC_API_URL;
if (!apiUrl) {
  console.error(
    'MOBILE_API_URL gerekli. APK derlemeden önce HTTPS üzerinden erişilen FastAPI adresini ayarlayın.',
  );
  process.exit(1);
}

let parsedApiUrl;
try {
  parsedApiUrl = new URL(apiUrl);
} catch {
  console.error('MOBILE_API_URL geçerli bir HTTP(S) adresi olmalı.');
  process.exit(1);
}

if (!['http:', 'https:'].includes(parsedApiUrl.protocol)) {
  console.error('MOBILE_API_URL HTTP veya HTTPS kullanmalı.');
  process.exit(1);
}

if (
  parsedApiUrl.protocol !== 'https:' &&
  !['localhost', '127.0.0.1'].includes(parsedApiUrl.hostname)
) {
  console.error('Yayın APK’sı için MOBILE_API_URL HTTPS kullanmalı.');
  process.exit(1);
}

const command = process.platform === 'win32' ? 'next.cmd' : 'next';
const result = spawnSync(command, ['build'], {
  env: {
    ...process.env,
    CAPACITOR_BUILD: '1',
    NEXT_PUBLIC_API_URL: apiUrl,
  },
  stdio: 'inherit',
  shell: process.platform === 'win32',
});

if (result.error) {
  console.error(result.error.message);
  process.exit(1);
}
process.exit(result.status ?? 1);
