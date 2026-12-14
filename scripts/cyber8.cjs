'use strict';
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { login } = require('./sso.cjs');
const base = 'http://127.0.0.10:8766';
const origins = [base, 'http://127.0.0.5:18082', 'http://127.0.0.13:18083'];
const get = async (ctx, path = '/api/state', expected = 200) => {
  const r = await ctx.request.get(base + path, { timeout: 65000 });
  assert.equal(r.status(), expected, path);
  return expected === 200 ? r.json() : null;
};
async function act(ctx, action, data = {}, expected = 200, path = '/api/action') {
  const s = await get(ctx);
  const response = await ctx.request.post(base + path, {
    headers: { Origin: base, 'X-CSRF': s.csrf },
    data: { action, revision: s.revision, ...data },
    timeout: 65000,
  });
  const body = await response.json().catch(()=>({}));
  assert.equal(response.status(), expected, action + ' ' + (body.error || ''));
  return path === '/api/action' ? get(ctx) : body;
}
async function run() {
  const browser = await chromium.launch({ headless: true });
  try {
    const users = [];
    for (const name of process.argv.slice(2)) {
      const ctx = await browser.newContext();
      await ctx.route('**/*', (r) =>
        origins.includes(new URL(r.request().url()).origin) ? r.continue() : r.abort()
      );
      const page = await ctx.newPage();
      await page.goto(base);
      await page.click('a[href="/auth/login"]');
      await login(page, name, true);
      await page.waitForSelector('#enter', { timeout: 35000 });
      users.push(ctx);
    }
    const [op, teacher, soc] = users;
    await get(op, '/api/docente', 403);
    await get(op, '/api/manual/instructor', 404);
    const permissions = await get(op, '/api/permisos');
    assert.equal(permissions.admin, false);
    assert.equal(permissions.access.Zabbix, 'Consulta del ejercicio');
    assert(['Consulta del ejercicio', 'Panel sin confirmar'].includes(permissions.access.Wazuh));
    await act(op, 'read', { run: permissions.run, operation: 'suspender' }, 403, '/api/permisos/aula');
    const inspect = () => act(soc, 'range', { operation: 'inspect' });
    const step = (seconds) => act(op, 'step', { seconds });
    const hot = await step(100);
    assert(!hot.tasks && !hot.course.code && hot.alarms.TCS_HOT.active);
    const ref = await get(teacher, '/api/docente');
    const history = await get(op, '/api/history?keys=TCS_BAT_A');
    const shown = hot.last.values.TCS_BAT_A,
      recorded = history.rows.at(-1).values.TCS_BAT_A;
    assert.equal(ref.last.values.TCS_BAT_A, recorded);
    assert(shown < recorded && recorded > 42);
    const first = (await inspect()).course.range.status;
    assert.equal(first['Wazuh FIM'], '550');
    await act(op, 'range', { operation: 'repair' }, 403);
    await act(soc, 'record', {
      field: 'Evidencia',
      owner: 'analyst',
      text: 'La sonda visible discrepa del archivo. FIM y huella de la presentación difieren de la referencia.',
    });
    const request = await act(op, 'order', {
      items: [{ code: 'TCS_ISOLATE', args: { heater: 'BAT' } }],
    });
    await act(op, 'release', { id: request.commands.at(-1).id });
    const confirmed = await step(5);
    assert.equal(confirmed.commands.at(-1).status, 'VERIFICADO');
    const repair = (await act(soc, 'range', { operation: 'repair' })).course.range.status;
    assert.equal(repair['Wazuh FIM'], '550');
    assert.notEqual(repair.Evento, first.Evento);
    const stable = await step(100);
    assert.equal(
      stable.last.values.TCS_BAT_A,
      (await get(op, '/api/history?keys=TCS_BAT_A')).rows.at(-1).values.TCS_BAT_A
    );
    let delivered = false;
    for (let tries = 0; tries < 100; tries++) {
      const state = await get(soc);
      if (state.centro.services.yamcs.connected) {
        delivered = true;
        break;
      }
      await new Promise((r) => setTimeout(r, 350));
    }
    assert(delivered);
    await act(soc, 'range', { operation: 'verify' });
    console.log(
      JSON.stringify({
        presentado: shown,
        recibido: recorded,
        posterior: stable.last.values.TCS_BAT_A,
        aislamiento: stable.last.values.TCS_BAT_ISO,
        fim: [first.Evento, repair.Evento],
        tc: confirmed.commands.at(-1).status,
      })
    );
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(
    e.name,
    String(e.message).split('\n')[0].slice(0, 95),
    e.stack
      .split('\n')
      .filter((x) => x.includes('cyber8.cjs'))
      .slice(0, 2)
  );
  process.exitCode = 1;
});
