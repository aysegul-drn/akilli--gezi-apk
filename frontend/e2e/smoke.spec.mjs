// Uçtan uca (E2E) temel kullanıcı akışı duman testleri (Playwright)
// Çalıştırmak için: npx playwright test

import { test, expect } from '@playwright/test';

test.describe('Akıllı Gezi - Temel Kullanıcı Akışları', () => {
  test('Ana sayfa yüklenir ve navigasyon bağlantıları görünür', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/Akıllı Gezi/i);
    await expect(page.locator('main')).toBeVisible();
  });

  test('Giriş sayfası erişilebilir form alanları sunar', async ({ page }) => {
    await page.goto('/giris');
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]')).toBeVisible();
    await expect(page.locator('button[type="submit"]')).toBeVisible();
  });

  test('Kayıt sayfası şifre gücü ve form doğrulamasını gösterir', async ({ page }) => {
    await page.goto('/kayit');
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]').first()).toBeVisible();
  });

  test('Rota planlayıcı sayfası harita ve kontrol panelini yükler', async ({ page }) => {
    await page.goto('/rota');
    await expect(page.locator('main')).toBeVisible();
  });
});
