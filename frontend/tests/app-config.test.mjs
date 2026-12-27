import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const FRONTEND_ROOT = path.resolve(import.meta.dirname, '..');

test('Tailwind yapılandırması marka renk tokenlarını içerir', () => {
  const tailwindConfig = fs.readFileSync(path.join(FRONTEND_ROOT, 'tailwind.config.ts'), 'utf8');
  const expectedTokens = ['#1b4332', '#8d5b4c', '#52b788', '#f8f9fa'];
  for (const hex of expectedTokens) {
    assert.ok(
      tailwindConfig.toLowerCase().includes(hex),
      `Beklenen marka rengi bulunamadı: ${hex}`,
    );
  }
});

test('TypeScript strict modu etkindir', () => {
  const tsconfig = JSON.parse(fs.readFileSync(path.join(FRONTEND_ROOT, 'tsconfig.json'), 'utf8'));
  assert.equal(tsconfig.compilerOptions.strict, true);
  assert.equal(tsconfig.compilerOptions.noUncheckedIndexedAccess, true);
});

test('Temel App Router sayfaları mevcuttur', () => {
  const requiredPages = [
    'src/app/page.tsx',
    'src/app/layout.tsx',
    'src/app/giris/page.tsx',
    'src/app/kayit/page.tsx',
    'src/app/rota/page.tsx',
  ];
  for (const relPath of requiredPages) {
    const fullPath = path.join(FRONTEND_ROOT, relPath);
    assert.ok(fs.existsSync(fullPath), `Eksik sayfa: ${relPath}`);
  }
});
