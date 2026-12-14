'use strict';
// Prueba local del escenario creado exclusivamente por scripts/ensayo_centro.py.
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '../.local/etapa4');
const base = 'http://127.0.0.1:8765';
assert.equal(
  require('node:path').parse(root).root.toLowerCase(),
  require('node:path').parse(__dirname).root.toLowerCase()
);
const user = 'observador';
const password = JSON.parse(fs.readFileSync(path.join(root, 'acceso-ensayo.json'), 'utf8'))[user];

async function verify(browser) {
  const context = await browser.newContext({
    viewport: { width: 1536, height: 1000 },
    locale: 'es-AR',
    serviceWorkers: 'block',
    timezoneId: 'America/Argentina/Buenos_Aires',
  });
  await context.route('**/*', (route) =>
    new URL(route.request().url()).origin === base ? route.continue() : route.abort()
  );
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  await page.goto(base + '/#seguridad');
  await page.waitForFunction(() => document.querySelector('#loginScenario').textContent === 'etapa4');
  if (await page.isVisible('#keycloakLogin')) await page.click('#emergency summary');
  await page.fill('#username', user);
  await page.fill('#password', password);
  await page.click('#login button');
  await page.waitForSelector('#shell');
  await page.click('a[href="#seguridad"]');
  const state = async () => (await context.request.get(base + '/api/state')).json();
  const before = await state();
  assert.equal(before.scenario, 'etapa4');
  assert.equal(before.user.role, 'observador');
  if (process.argv[2] === 'rechazos') {
    for (let i = 0; i < 3; i++) {
      const response = await context.request.post(base + '/api/action', {
        headers: { Origin: base, 'X-CSRF': before.user.csrf },
        data: { code: 'VERIFY', rev: before.rev },
      });
      assert.equal(response.status(), 403);
    }
    const after = await state();
    assert.equal(before.rev, after.rev);
    assert.deepEqual(before.tm, after.tm);
    console.log('Tres verificaciones denegadas por rol. Revisión y TM intactas.');
  }
  const mct = await context.newPage();
  await mct.goto(base + '/mct');
  await mct.waitForFunction(
    () => document.querySelector('.c-tree') || document.querySelector('.c-plot')
  );
  await page.waitForFunction(() => document.querySelector('#integraciones .it-state.linked'));
  await page.reload();
  await page.waitForSelector('#integraciones');
  const report = await (await context.request.get(base + '/api/integrations')).json();
  assert.equal(report.mct.last_seq, before.counts.tm);
  const links = await page
    .locator('#integraciones a')
    .evaluateAll((items) => items.map((item) => item.href));
  assert.deepEqual(links, [
    base + '/mct',
    'http://127.0.0.2:18090/',
    'https://localhost:18443/',
    'http://127.0.0.3:18081/',
  ]);
  for (const url of links.slice(1)) assert.equal((await context.cookies(url)).length, 0);
  console.log(JSON.stringify(report));
  await page.screenshot({ path: path.join(root, 'meridiano.png') });
  await mct.screenshot({ path: path.join(root, 'mct.png') });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('#integraciones').scrollIntoViewIfNeeded();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  await page.locator('#integraciones').screenshot({ path: path.join(root, 'integraciones-movil.png') });
  await context.close();
}
(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    await verify(browser);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
