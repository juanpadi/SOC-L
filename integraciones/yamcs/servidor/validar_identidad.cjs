'use strict';

// Las respuestas se reducen a verificaciones de permisos. Sin trazas de navegación ni tokens.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { once } = require('node:events');
const { chromium } = require('playwright');
const { login } = require('../../../scripts/sso.cjs');

const root = path.resolve(__dirname, '../../..');
const base = 'http://127.0.0.2:18090';
const issuer = 'http://127.0.0.4:18082';
const [local, reader, outsider] = process.argv.slice(2);
let stage = 'preparación';

async function open(browser) {
  const ctx = await browser.newContext({ serviceWorkers: 'block' });
  await ctx.route('**/*', (route) =>
    [base, issuer].includes(new URL(route.request().url()).origin) ? route.continue() : route.abort()
  );
  const page = await ctx.newPage();
  page.setDefaultTimeout(15000);
  return page;
}

async function check(page, provider) {
  await page.locator('a[href*="/instance"]').waitFor();
  assert.equal(new URL(page.url()).origin, base);
  const result = await page.evaluate(async () => {
    const info = await (await fetch('/api/user')).json();
    const cmd = await (await fetch('/api/mdb/socl/commands?limit=1')).json();
    const packets = await fetch('/api/archive/socl/packets?limit=1');
    return {
      elevated: info.superuser,
      roles: info.roles.map((r) => r.name),
      providers: info.identities.map((i) => i.provider),
      system: info.systemPrivileges.sort(),
      objects: info.objectPrivileges.map((p) => p.type).sort(),
      packets: packets.status,
      commands: cmd.totalSize,
    };
  });
  assert.deepEqual(result, {
    elevated: false,
    roles: ['Consulta'],
    providers: [provider],
    system: ['GetMissionDatabase', 'ReadAlarms', 'ReadEvents', 'ReadLinks'],
    objects: ['ReadPacket', 'ReadParameter'],
    packets: 200,
    commands: 0,
  });
}

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-proxy-server', '--disable-background-networking', '--disable-component-update'],
  });
  try {
    stage = 'emergencia';
    const emergency = await open(browser);
    assert.equal(new URL(local).origin, base);
    await emergency.goto(local);
    assert.equal(new URL(emergency.url()).origin, base);
    const file = path.join(root, '.local/etapa4/yamcs/acceso.json');
    assert.equal(
      require('node:path').parse(file).root.toLowerCase(),
      require('node:path').parse(__dirname).root.toLowerCase()
    );
    assert.equal(fs.realpathSync.native(file), file);
    await emergency.fill('input[name=username]', 'consulta');
    await emergency.fill('input[name=password]', JSON.parse(fs.readFileSync(file, 'utf8')).consulta);
    await emergency.click('input[type=submit]');
    await check(emergency, 'org.yamcs.security.YamlAuthModule');
    await emergency.context().close();

    stage = 'denegación sin grupo';
    const denied = await open(browser);
    await denied.goto(base);
    const refusal = denied.waitForResponse(base + '/auth/token');
    await login(denied, outsider);
    assert.equal((await refusal).status(), 401);
    await denied.waitForURL(base + '/login-failed');
    assert.equal((await denied.request.get(base + '/api/user')).status(), 401);
    await denied.context().close();

    stage = 'grupo de lectura y segundo factor';
    const allowed = await open(browser);
    await allowed.goto(base);
    await login(allowed, reader);
    await check(allowed, 'ConsultaOIDC');
    assert.equal((await allowed.request.get(base + '/api/user')).status(), 200);
    stage = 'revocación';
    const ack = once(process.stdin, 'data');
    process.stdout.write('revocar\n');
    await ack;
    process.stdin.pause();
    assert.equal((await allowed.request.get(base + '/api/user')).status(), 401);
    process.stdout.write('correcto\n');
  } finally {
    await browser.close();
  }
}

setTimeout(() => process.exit(1), 95000).unref();
run().catch(() => {
  process.stdout.write('fallo en ' + stage + '\n');
  process.exitCode = 1;
});
