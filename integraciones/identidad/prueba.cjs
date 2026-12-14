'use strict';
// Ensayo real en la instalación local. Por stdout sólo viajan fases y resultados.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { chromium } = require('playwright');
const { once } = require('node:events');
const { login } = require('../../scripts/sso.cjs');
const checkIcons = require('../../scripts/check_icons.cjs');
const [mode, ...users] = process.argv.slice(2);
const base = 'http://127.0.0.1:8765';
const issuer = 'http://127.0.0.4:18082';
const yamcs = 'http://127.0.0.2:18090';
const zabbix = 'http://127.0.0.3:18081';
const wazuh = 'https://localhost:18443';
let stage = 'inicio';

async function step(message) {
  process.stdin.resume();
  console.log(message);
  assert.equal((await once(process.stdin, 'data'))[0].toString().trim(), 'ok');
  process.stdin.pause();
}

async function session(browser, user, role) {
  const ctx = await browser.newContext({ ignoreHTTPSErrors: true, serviceWorkers: 'block' });
  await ctx.route('**/*', (r) =>
    [base, issuer, yamcs, zabbix, wazuh].includes(new URL(r.request().url()).origin)
      ? r.continue()
      : r.abort()
  );
  ctx.setDefaultTimeout(15000);
  const page = await ctx.newPage();
  await page.goto(base);
  await page.click('#keycloakLogin');
  await page.waitForSelector('#kc-login');
  await checkIcons(page, issuer, true);
  await login(page, user);
  if (!role) {
    await page.locator('#ssoMessage').waitFor();
    assert.equal((await ctx.request.get(base + '/api/state')).status(), 401);
    return ctx;
  }
  await page.waitForSelector('#shell');
  const s = await (await ctx.request.get(base + '/api/state')).json();
  assert.equal(s.user.name, 'sso/' + user);
  assert.equal(s.user.role, role);
  assert.deepEqual(Object.keys(s.user).sort(), ['csrf', 'name', 'role']);
  if (role === 'observador') {
    const resp = await ctx.request.post(base + '/api/action', {
      headers: { Origin: base, 'X-CSRF': s.user.csrf },
      data: { code: 'VERIFY', rev: s.rev },
    });
    assert.equal(resp.status(), 403);
    assert.equal((await (await ctx.request.get(base + '/api/state')).json()).rev, s.rev);
  }
  await page.close();
  return ctx;
}

async function cross(ctx) {
  stage = 'openmct';
  const page = await ctx.newPage();
  await page.goto(base + '/mct');
  await page.waitForFunction(() => document.querySelector('.c-tree,.c-plot'));
  stage = 'yamcs';
  await page.goto(yamcs + '/');
  await page.locator('a[href*="/instance"]').waitFor();
  const info = await page.evaluate(async () => (await fetch('/api/user')).json());
  assert.equal(info.superuser, false);
  assert.deepEqual(
    info.roles.map((r) => r.name),
    ['Consulta']
  );
  stage = 'zabbix';
  await page.goto(zabbix + '/index_sso.php');
  await page.waitForURL((u) => u.origin === zabbix && u.pathname === '/zabbix.php');
  await page.goto(zabbix + '/zabbix.php?action=latest.view');
  await page.locator('a[href*="action=latest.view"]').first().waitFor({ state: 'attached' });
  stage = 'wazuh';
  await page.goto(wazuh + '/app/login');
  await page.getByText('Ingresar con Keycloak', { exact: true }).click();
  await page.waitForURL((u) => u.origin === wazuh && u.pathname === '/app/wz-home');
  const auth = await page.evaluate(async () => (await fetch('/api/v1/auth/authinfo')).json());
  assert.deepEqual(auth.roles, ['socl_lector']);
  assert.deepEqual(auth.backend_roles, ['wazuh-lectura']);
  await page.close();
}

async function emergency(ctx) {
  const file = path.resolve(__dirname, '../../.local/etapa4/acceso-ensayo.json');
  assert.equal(
    require('node:path').parse(file).root.toLowerCase(),
    require('node:path').parse(__dirname).root.toLowerCase()
  );
  assert.equal(fs.realpathSync.native(file), file);
  const password = JSON.parse(fs.readFileSync(file, 'utf8')).observador;
  const page = await ctx.newPage();
  await page.goto(base);
  await page.click('#keycloakLogin');
  await page.waitForSelector('#ssoMessage');
  await page.click('#emergency summary');
  await page.fill('#username', 'observador');
  await page.fill('#password', password);
  await page.click('#login button');
  await page.waitForSelector('#shell');
  assert.equal((await (await ctx.request.get(base + '/api/state')).json()).user.role, 'observador');
  await page.click('#logout');
  await page.waitForSelector('#entry');
}

async function run() {
  const browser = await chromium.launch({
    args: ['--no-proxy-server', '--disable-background-networking'],
  });
  try {
    stage = 'mfa';
    const ctx = await session(browser, users[0], 'operador');
    const status = async (c) => (await c.request.get(base + '/api/state')).status();
    if (mode === 'expiracion') {
      stage = 'expiracion';
      await new Promise((resolve) => setTimeout(resolve, 302000));
      assert.equal(await status(ctx), 401);
    } else if (mode === 'caida') {
      stage = 'caida';
      await step('parar');
      assert.equal(await status(ctx), 401);
      await emergency(ctx);
      await step('reanudar');
      assert.equal(await status(ctx), 401);
    } else {
      await cross(ctx);
      stage = 'revocacion';
      await step('revocar');
      assert.equal(await status(ctx), 401);
      stage = 'observador';
      const reader = await session(browser, users[1], 'observador');
      stage = 'baja';
      await step('baja');
      assert.equal(await status(reader), 401);
      stage = 'sin-rol';
      const denied = await session(browser, users[2], null);
      await denied.close();
    }
    console.log('ok');
  } finally {
    await browser.close();
  }
}
run().catch(() => {
  console.log('error-' + stage);
  process.exitCode = 1;
});
