'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { login } = require('./sso.cjs');
const [user, dir, mode] = process.argv.slice(2);
const home = 'http://127.0.0.10:8766';
const state = async (h) => {
  const res = await h.context().request.get(home + '/api/state');
  assert.equal(res.status(), 200);
  return res.json();
};
async function run() {
  const entry = fs.readFileSync(0, 'utf8'),
    org = new URL(entry).origin;
  assert(/^http:\/\/127\.0\.0\.17:\d+$/.test(org));
  const b = await chromium.launch();
  const errors = [],
    report = [];
  try {
    const c = await b.newContext({
      viewport: { width: 1536, height: 960 },
      serviceWorkers: 'block',
      locale: 'es-AR',
    });
    c.on('page', (pg) => pg.on('pageerror', (e) => errors.push(e.name)));
    await c.route('**/*', (r) => {
      const u = new URL(r.request().url());
      if ([org, home, 'http://127.0.0.5:18082'].includes(u.origin)) return r.continue();
      errors.push(u.hostname);
      return r.abort();
    });
    const p = await c.newPage();
    p.setDefaultTimeout(16000);
    await p.goto(entry);
    const cyber = mode === 'cyber';
    await p.click(cyber ? '#menu [href="#cyber"]' : '#menu [href="#operaciones"]');
    const wait = async (selector) => {
      const hit = await p.waitForSelector(
        selector + ', #alert:visible, #phase:has-text("error"), #start:enabled',
        { timeout: 220000 }
      );
      if (!(await p.locator(selector).isVisible())) {
        console.log(
          'Interrupción',
          await p.locator('#phase').innerText(),
          await p.locator('#alert').textContent()
        );
        throw Error('Falta ' + selector + ' ' + (await hit.getAttribute('id')));
      }
    };
    let switching;
    for (const code of cyber ? ['CYB-01'] : ['GUARDIA', 'TERM']) {
      const prepared = code !== 'TERM';
      const metrics = { code, prepared };
      await p.selectOption('#code', code);
      const cold = Date.now();
      await p.click(prepared ? '#prepare' : '#start');
      await p.waitForSelector('#stop:visible');
      let start = cold;
      if (prepared) {
        await wait('#begin:visible');
        metrics.infrastructure = Date.now() - cold;
        console.log(code, 'servicios', metrics.infrastructure, 'ms');
        assert(await p.locator('#open').isHidden());
        await p.waitForTimeout(7200);
        assert(await p.locator('#begin').isEnabled());
        await p.screenshot({ path: path.join(dir, 'reserva.png'), fullPage: true });
        start = Date.now();
        await p.click('#begin');
      }
      await wait('#open:visible');
      metrics.launch = Date.now() - start;
      if (switching) metrics.change = Date.now() - switching;
      const enter = Date.now();
      const [h] = await Promise.all([c.waitForEvent('page'), p.click('#open')]);
      await h.waitForSelector('a[href="/auth/login"]');
      metrics.hub = Date.now() - enter;
      console.log('Inicio, cambio y Hub hasta acceso', metrics);
      await h.click('a[href="/auth/login"]');
      if (!switching) await login(h, user, true);
      else {
        await h.waitForSelector('#enter:visible, #username:visible, #otp:visible');
        assert(await h.locator('#enter').isVisible(), 'Keycloak volvió a pedir credenciales');
        metrics.sso = true;
      }
      await h.waitForSelector('#enter');
      metrics.authenticated = Date.now() - enter;
      const s = await state(h);
      assert.equal(s.course.profile, cyber ? 'Cyber Range' : 'Operations');
      assert((await h.locator('main').innerText()).includes(s.course.name));
      assert((await (await c.request.get(home + '/api/permisos')).json()).recent);
      if (cyber || switching) {
        await h.click('#leave');
        await h.waitForSelector('#leave[hidden]', { state: 'attached' });
      }
      await h.close();
      p.once('dialog', (d) => d.accept());
      switching = Date.now();
      await p.click('#stop');
      await p.waitForSelector('#start:enabled', { timeout: 82000 });
      metrics.teardown = Date.now() - switching;
      console.log('Ciclo', metrics);
      report.push(metrics);
    }
    if (!cyber) {
      for (const code of ['PLAN', 'NOM']) {
        await p.selectOption('#code', code);
        await p.click('#prepare');
        await p.waitForSelector('#stop:visible');
        await wait('#begin:visible');
        const at = Date.now();
        if (code === 'PLAN') {
          p.once('dialog', (d) => d.accept());
          await p.click('#stop');
        }
        await p.waitForSelector('#start:enabled', { timeout: 60000 });
        assert((await p.locator('#begin').isHidden()) && (await p.locator('#open').isHidden()));
        assert.equal(await p.locator('#phase').innerText(), 'Sin práctica activa');
        console.log(
          code,
          code === 'PLAN' ? 'cancelación' : 'vencimiento (plazo de ensayo 4 s)',
          Date.now() - at,
          'ms'
        );
      }
    }
    assert.deepEqual(errors, []);
    await p.click('#exit');
    await p.waitForSelector('h1:has-text("Inicio cerrado")');
    fs.writeFileSync(path.join(dir, 'tiempos.json'), JSON.stringify(report, null, 2));
  } finally {
    await b.close();
  }
}
run().catch((e) => {
  console.error(e.message.replace(/#entrada=\S+/g, '[omitido]').slice(-470));
  process.exitCode = 1;
});
