'use strict';
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const input = require('node:readline').createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const emit = (data) => console.log(JSON.stringify(data));

async function validate(browser) {
  const { url, kind, detail } = JSON.parse((await input.next()).value);
  const z = kind === 'zabbix';
  const origin = new URL(url).origin;
  assert(
    (z
      ? ['http://127.0.0.13:18083', 'http://127.0.0.33:18083']
      : ['http://127.0.0.14:18444', 'http://127.0.0.34:18444']
    ).includes(origin)
  );
  const path = z ? '/zabbix.php' : '/app/discover';
  assert.match(new URL(url).hash, /^#[a-f0-9]{64}$/);
  const page = await browser.newPage({
    viewport: { width: 1860, height: 1200 },
    locale: 'es-ES',
    serviceWorkers: 'block',
  });
  page.setDefaultTimeout(48000);
  let external = 0,
    errors = 0;
  const denied = new Set();
  page.on('pageerror', () => errors++);
  page.on('response', (r) => {
    if (r.status() < 400 || denied.size >= 18) return;
    const route = new URL(r.url()).pathname;
    if (/^\/[\w.@/-]{1,118}$/.test(route)) {
      const pattern = new URL(r.url()).searchParams.get('pattern');
      const category =
        /^wazuh-(?:states-(?:inventory-(?:system|hardware|interfaces|networks)|fim-files|vulnerabilities)|statistics|monitoring)-\*$/.test(
          pattern
        )
          ? pattern
          : '';
      denied.add((r.status() + ' ' + route.replace(/[\w-]{16,}/g, '*') + ' ' + category).trim());
    }
  });
  await page.route('**/*', (r) => {
    if (new URL(r.request().url()).origin === origin) return r.continue();
    external++;
    return r.abort();
  });
  await page.goto(url);
  await page
    .waitForURL((u) => u.origin === origin && u.pathname === path, { timeout: 18000 })
    .catch(() => {});
  const reached = await page
    .waitForFunction(
      (want) => {
        const text = document.body.innerText;
        return text.includes(want[0]) && text.includes(want[1]) && text.includes(want[2]);
      },
      z
        ? ['Ground Segment Operations', 'Disponibilidad', 'Paquetes transportados']
        : ['550', 'terminal-aula', 'presentacion.txt']
    )
    .then(
      () => true,
      () => false
    );
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(900);
  const text = await page.locator('body').innerText();
  const current = new URL(page.url());
  const loaded =
    current.origin === origin &&
    reached &&
    (z
      ? current.pathname === path
      : text.includes('Discover') && text.includes('Integrity checksum changed.'));
  const screen = /^\/app\/[a-z/-]+$/.test(current.pathname)
    ? current.pathname
    : z
      ? '/zabbix.php'
      : 'otra';
  const metrics = z
    ? /Paquetestransportados.{0,30}3[,.]00/.test(text.replace(/\s/g, '')) && text.includes('Tiempo TCP')
    : text.includes('550') && text.includes('presentacion.txt');
  const snapshot = await page.screenshot({ animations: 'disabled', timeout: 10000 });
  const journey = detail
    ? await require('./visor_rutas.cjs').visit(page, kind, detail, denied)
    : undefined;
  const extra = journey?.other_denials ?? Array.from(denied);
  const restricted = await page.evaluate(
    async (route) => (await fetch(route, { method: 'POST', body: '{}' })).status,
    z ? '/api_jsonrpc.php' : '/api/request'
  );
  emit({
    loaded,
    screen,
    metrics,
    external,
    errors,
    extra,
    restricted,
    journey,
    image: snapshot.toString('base64'),
  });
  assert.equal((await input.next()).value, 'revocar');
  const revoked = await page.evaluate(async (route) => (await fetch(route)).status, path);
  emit({ revoked });
}

async function main() {
  const browser = await chromium.launch({ headless: true, args: ['--disable-background-networking'] });
  try {
    await validate(browser);
  } finally {
    await browser.close();
    process.stdin.destroy();
  }
}
main().catch(() => {
  process.stdin.destroy();
  process.exitCode = 1;
});
