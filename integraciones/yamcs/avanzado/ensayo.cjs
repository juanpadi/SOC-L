'use strict';

// Sólo el origen descartable. Aprovecha la sesión SSO en el mismo BrowserContext.
const base = 'http://127.0.0.9:18090';
const prefix = '/api/processors/austral/realtime/';
const assert = require('node:assert/strict');

async function abrir(page) {
  await page.goto(base);
  await page.locator('a[href*="/instance"]').first().waitFor({ state: 'visible', timeout: 25000 });
  assert.equal(new URL(page.url()).origin, base);
  const result = await page.context().request.get(base + '/api/user', { maxRedirects: 0 });
  assert.equal(result.status(), 200);
  const profile = await result.json();
  assert.equal(profile.superuser, false);
  assert(profile.identities.some((item) => item.provider === 'Identidad'));
  return profile.roles.map((r) => r.name);
}

async function request(page, path, method, data) {
  assert.equal(new URL(page.url()).origin, base);
  const url = new URL(path, base);
  assert(url.origin === base && url.pathname.startsWith('/api/') && !url.username && !url.password);
  const client = page.context().request;
  const session = await client.get(base + '/api/user', { maxRedirects: 0 });
  if (session.status() === 401) await abrir(page);
  else assert.equal(session.status(), 200);
  // No reintentar una emisión con respuesta incierta.
  const response = await client.fetch(url.href, { method, data, maxRedirects: 0, timeout: 15000 });
  if (!response.ok()) throw Error('Yamcs ' + method + ' ' + url.pathname + ' HTTP ' + response.status());
  return response.json();
}

async function consultar(page, path) {
  return request(page, path, 'GET');
}

async function emitir(page, code, args = {}) {
  assert(/^[A-Z_]+$/.test(code));
  return request(page, prefix + 'commands/Austral6/' + code, 'POST', { args });
}

async function parametros(page, keys) {
  assert(keys.length && keys.every((k) => /^[a-zA-Z0-9_]+$/.test(k)));
  const response = await request(page, prefix + 'parameters:batchGet', 'POST', {
    id: keys.map((k) => ({ name: '/Austral6/' + k })),
    fromCache: true,
  });
  const result = {};
  for (const sample of response.value) {
    const name = sample.id.name.split('/').at(-1);
    const value = sample.engValue;
    const key = Object.keys(value).find((k) => k.endsWith('Value'));
    assert(key);
    result[name] = /int64Value/i.test(key) ? Number(value[key]) : value[key];
  }
  return result;
}
module.exports = { abrir, consultar, emitir, parametros };

async function piloto() {
  const { chromium } = require('playwright');
  const { login } = require('../../../scripts/sso.cjs');
  const browser = await chromium.launch({ headless: true });
  try {
    for (const [i, user] of process.argv.slice(2).entries()) {
      const context = await browser.newContext({ serviceWorkers: 'block' });
      await context.route('**/*', (r) =>
        [base, 'http://127.0.0.5:18082'].includes(new URL(r.request().url()).origin)
          ? r.continue()
          : r.abort()
      );
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      await page.goto(base);
      await login(page, user, true);
      await page.locator('a[href*="/instance"]').first().waitFor();
      const roles = await abrir(page);
      console.log('Roles Yamcs', roles.join(','));
      assert.equal(roles.includes('Emisor'), i === 0);
      const lists = (await consultar(page, '/api/parameter-lists/austral/lists')).lists;
      const commands = (await consultar(page, '/api/mdb/austral/commands')).commands;
      console.log('Listas y mandos', lists.length, commands.length);
      assert.equal(lists.length, 12);
      assert.equal(commands.length, 16);
      const reference = JSON.parse(
        require('node:fs').readFileSync(
          require('node:path').join(process.env.TEMP, 'referencia-yamcs.json'),
          'utf8'
        )
      );
      const values = await parametros(page, Object.keys(reference));
      assert.deepEqual(values, reference);
      console.log('Valores y códigos de calidad comparados', Object.keys(values).length);
      const params = await parametros(page, [
        'seq',
        'TCS_BAT_A',
        'TCS_BAT_B',
        'TCS_BAT_ON',
        'OBC_MODE',
        'GND_AGE_MS',
        'GND_DUPLICATES',
        'GND_LIVE',
      ]);
      console.log('Valores', JSON.stringify(params));
      assert.equal(params.seq, 20);
      assert.equal(params.GND_AGE_MS, 250);
      assert.equal(params.GND_DUPLICATES, 1);
      if (i === 0) {
        for (const [name, args] of [
          ['SYS_QUERY', {}],
          ['SYS_MODE', { mode: 'NOMINAL' }],
          ['EPS_CHANNEL', { channel: 'AUX', enabled: false }],
          ['PAY_ACQUIRE', { id: 'CASO7', priority: 1 }],
        ]) {
          const tc = await emitir(page, name, args);
          console.log('Solicitud', name, tc.commandName);
        }
        await assert.rejects(emitir(page, 'PAY_ACQUIRE', { id: 'CASO7', priority: 9 }), /HTTP 400/);
      } else await assert.rejects(emitir(page, 'SYS_QUERY'), /HTTP 403/);
      await context.close();
    }
  } finally {
    await browser.close();
  }
}
if (require.main === module)
  piloto().catch((error) => {
    console.error(
      error.name,
      error.message.includes('HTTP')
        ? error.message.split('\n')[0]
        : 'Fallo de verificación del navegador',
      error.stack
        .split('\n')
        .filter((l) => l.includes('ensayo.cjs'))
        .slice(-2)
    );
    process.exitCode = 1;
  });
