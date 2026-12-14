'use strict';

const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { login } = require('../../scripts/sso.cjs');

const sp = 'http://127.0.0.3:18081';
const idp = 'http://127.0.0.4:18082';
const sso = sp + '/index_sso.php';

async function test(page, mode) {
  assert.ok(['consulta', 'sin-grupo'].includes(mode));
  page.setDefaultTimeout(15000);
  await page.route('**/*', (r) =>
    [sp, idp].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort()
  );
  await page.goto(sso);
  const request = new URL(page.url());
  assert.equal(request.origin, idp);
  assert.ok(request.searchParams.has('Signature'));
  const response = page.waitForRequest((r) => r.method() === 'POST' && r.url() === sso + '?acs', {
    timeout: 60000,
  });
  await login(page, 'ensayo-zabbix');
  const body = new URLSearchParams((await response).postData());
  const xml = Buffer.from(body.get('SAMLResponse'), 'base64').toString('utf8');
  for (const marker of ['EncryptedAssertion', '#aes256-gcm', '#rsa-oaep-mgf1p', '#rsa-sha256']) {
    assert.ok(xml.includes(marker));
  }
  if (mode === 'sin-grupo') {
    await page.locator('.msg-bad').waitFor();
    assert.equal(new URL(page.url()).origin, sp);
    assert.equal(await page.locator('a[href="#signout"]').count(), 0);
    return { group_denied: true };
  }
  await page.waitForURL((u) => u.origin === sp && u.pathname === '/zabbix.php');
  await page.goto(sp + '/zabbix.php?action=latest.view');
  await page.locator('a[href*="action=latest.view"]').first().waitFor({ state: 'attached' });
  assert.equal(await page.locator('.msg-bad').count(), 0);
  await page.locator('a[href="#signout"]').click();
  await page.locator('#name').waitFor();
  await page.goto(sso);
  await page.locator('#username').waitFor();
  assert.equal(new URL(page.url()).origin, idp);
  return { mfa: true, signed_post: true, aes256_gcm: true, latest_data: true, single_logout: true };
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage();
    console.log(JSON.stringify(await test(page, process.argv[2])));
  } finally {
    await browser.close();
  }
})().catch(() => {
  // Los errores de Playwright pueden contener direcciones e identificadores privados.
  process.exitCode = 1;
});
