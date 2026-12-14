'use strict';

// browser_test.py proporciona una misión descartable en un puerto efímero y dos
// contraseñas por entrada estándar. No se usa el perfil personal del navegador.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const checkIcons = require('./check_icons.cjs');

const port = Number(process.argv[2]);
assert.ok(Number.isInteger(port) && port > 0 && port <= 65535);
const base = 'http://127.0.0.1:' + port;
const accounts = JSON.parse(fs.readFileSync(0, 'utf8'));
const modular = process.argv[3] === 'modular';
const dir = path.resolve(__dirname, modular ? '../.local/capturas-modular' : '../.local/capturas');
assert.equal(
  require('node:path').parse(dir).root.toLowerCase(),
  require('node:path').parse(__dirname).root.toLowerCase()
);
fs.mkdirSync(dir, { recursive: true });
const desktop = { width: 1600, height: 1000 };
const mobile = { width: 390, height: 844 };
const details = ['salud', 'terreno', 'orbita', 'enlace', 'eventos', 'seguridad'];

async function run() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: desktop,
    deviceScaleFactor: 1,
    locale: 'es-AR',
    timezoneId: 'America/Argentina/Buenos_Aires',
    serviceWorkers: 'block',
  });
  const faults = [];
  const warnings = new Set();
  const fonts = new Set();
  context.on('page', (p) => {
    p.on('pageerror', (e) => faults.push(e.message));
    p.on('console', (m) => {
      const message = m.text().slice(0, 200);
      if (m.type() === 'warning') warnings.add(message);
      if (m.type() !== 'error') return;
      if (message.includes('401') && m.location().url === base + '/api/state') return;
      faults.push(message);
    });
  });
  context.on('response', (r) => {
    if (r.status() === 401 && r.url() === base + '/api/state') return;
    if (r.status() >= 400) faults.push(r.status() + ' ' + r.url());
    if (r.ok() && r.request().resourceType() === 'font') fonts.add(new URL(r.url()).pathname);
  });
  await context.route('**/*', (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== base) {
      faults.push('Destino inesperado ' + url.origin);
      return route.abort();
    }
    return route.continue();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(12000);
  const login = page.locator('#login');
  const dialog = page.locator('#confirm');

  async function state() {
    const response = await context.request.get(base + '/api/state');
    assert.equal(response.status(), 200);
    return response.json();
  }
  async function layout(name, size = desktop, p = page) {
    if (p.viewportSize().width !== size.width) await p.setViewportSize(size);
    const width = await p.evaluate(async () => {
      await document.fonts.ready;
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return document.documentElement.scrollWidth;
    });
    assert.ok(width <= size.width, name + ' excede la ventana de ' + size.width + ' px con ' + width);
  }
  async function widths(name) {
    for (const width of [1366, 1180, 1024, 820, 390, 360]) {
      await layout(name, { width, height: width <= 390 ? mobile.height : 768 });
    }
    await layout(name);
  }
  async function shot(name, p = page) {
    const size = name === 'movil' ? mobile : desktop;
    await p.locator('#notice').waitFor({ state: 'hidden' });
    await p.mouse.move(-10, -10);
    await p.evaluate(() => window.scrollTo(0, 0));
    await layout(name, size, p);
    if (p === page) {
      // El mapa local se carga por separado del estado de misión. Esperar a
      // que el lienzo visible tenga tinta, también tras cambiar el ancho.
      await p.waitForFunction(() =>
        [...document.querySelectorAll('#atlas-cover,#map,#chart')].every((c) => {
          if (!c.clientWidth || !c.clientHeight) return true;
          if (!c.width || !c.height) return false;
          const ctx = c.getContext('2d');
          const row = ctx.getImageData(0, Math.floor(c.height / 2), c.width, 1).data;
          return row.some((v, i) => i % 4 === 3 && v > 0);
        })
      );
    }
    const png = await p.screenshot({
      path: path.join(dir, name + '.png'),
      fullPage: true,
      animations: 'disabled',
      caret: 'hide',
      scale: 'css',
    });
    assert.equal(png.readUInt32BE(16), size.width, name);
    assert.ok(png.readUInt32BE(20) >= size.height, name);
  }
  async function checkLogin() {
    await page.waitForFunction(
      (name) => document.querySelector('#loginScenario').textContent === name,
      modular ? 'etapa2' : 'principal'
    );
    const sso = await page.locator('#keycloakLogin').isVisible();
    await checkIcons(page, base);
    assert.equal(await login.isVisible(), !sso);
    assert.equal(
      await page.evaluate(() => document.activeElement.id),
      sso ? 'keycloakLogin' : 'username'
    );
    assert.equal(await login.locator('input[name="name"]').inputValue(), '');
    assert.equal(await login.locator('input[name="password"]').inputValue(), '');
  }
  async function enter(role) {
    if (await page.locator('#keycloakLogin').isVisible())
      await page.locator('#emergency summary').click();
    await login.locator('input[name="name"]').fill(role);
    await login.locator('input[name="password"]').fill(accounts[role]);
    await login.locator('button[type=submit], button:not([type])').first().click();
    await page.locator('#map').waitFor();
    await page.waitForFunction((role) => S?.user.role === role && !loading, role);
    assert.equal(await page.locator('#nav .nav').count(), 8);
    return state();
  }
  async function logout() {
    await page.locator('#logout').click();
    await page.locator('#entry').waitFor();
    await checkLogin();
    assert.equal((await context.request.get(base + '/api/latest')).status(), 401);
  }
  async function act(code, confirms = false) {
    const button = page.locator('button[data-command="' + code + '"]:visible').first();
    if (confirms) {
      await button.click();
      await dialog.waitFor();
      assert.ok((await dialog.locator('#confirmTitle').innerText()).trim());
    }
    const change = page.waitForResponse((r) => r.url() === base + '/api/action');
    await (confirms ? dialog.locator('.primary') : button).click();
    const response = await change;
    assert.equal(response.status(), 200, code);
    const { rev } = await response.json();
    await page.waitForFunction((n) => S.rev === n && !loading, rev);
    const s = await state();
    assert.equal(s.rev, rev);
    assert.equal(s.fault, null);
    return s;
  }
  async function view(id, size = desktop) {
    const link = page.locator('#nav .nav[href="#' + id + '"]');
    await link.click();
    await page.waitForFunction((id) => page === id && !loading, id);
    assert.equal(await link.getAttribute('aria-current'), 'page', id);
    assert.equal(await page.locator('#nav .nav[aria-current="page"]').count(), 1);
    await layout(id, size);
  }
  async function keepFocus(selector) {
    await page.locator(selector).focus();
    await page.evaluate(() => refresh(true));
    await page.waitForFunction(() => !loading);
    assert.ok(await page.locator(selector).evaluate((el) => el === document.activeElement), selector);
  }
  async function periodFilter(value) {
    const query = page.waitForResponse((r) => r.url().startsWith(base + '/api/history'));
    await page.locator('#period').selectOption(value);
    const response = await query;
    await page.waitForFunction((v) => period === v && !loading, value);
    const start = new URL(response.url()).searchParams.get('start');
    assert.equal(start, value === 'all' ? null : String((await state()).now - Number(value) * 60000));
    return (await response.json()).rows;
  }

  async function engineering(recovered) {
    const popup = context.waitForEvent('page');
    const firstHistory = context.waitForEvent('response', {
      predicate: (r) => r.url().startsWith(base + '/api/history?'),
    });
    await page.locator('#clockbar .mct[href="/mct"]').click();
    const mct = await popup;
    assert.equal((await (await firstHistory).json()).rows.at(-1).seq, 94);
    await mct.waitForFunction(
      () => !!document.querySelector('canvas') && document.body.innerText.includes('Carga de batería'),
      null,
      { timeout: 15000 }
    );
    await checkIcons(mct, base);
    await shot('ingenieria', mct);
    const stream = mct.waitForResponse(
      (r) => r.url().includes('/api/history?start=' + recovered.tm.utc),
      { timeout: 12000 }
    );
    await act('STEP60');
    const added = (await (await stream).json()).rows.filter((x) => x.seq > 94);
    assert.deepEqual(
      added.map((x) => x.seq),
      Array.from({ length: 30 }, (_, i) => 95 + i)
    );
    await mct.close();
    console.log('Open MCT consultó el histórico y completó las 30 muestras siguientes.');
  }
  async function observer(previous) {
    // Nueva sesión después del recorrido del operador, sin modificar sus capturas.
    await page.goto(base);
    await checkLogin();
    const before = await enter('observador');
    assert.equal(before.rev, previous.rev);
    assert.equal(before.user.role, 'observador');
    assert.match(await page.locator('#who').innerText(), /observador/i);
    for (const id of ['salud', 'enlace', 'seguridad', 'historial']) {
      await view(id);
      assert.equal(await page.locator('[data-command]:enabled').count(), 0, id);
    }
    assert.ok((await page.locator('.archive tbody tr').count()) > 0);
    // La autorización del servidor también debe aplicarse con una sesión válida.
    const rejected = await context.request.post(base + '/api/action', {
      headers: { Origin: base, 'X-CSRF': before.user.csrf },
      data: { code: 'STEP60', rev: before.rev },
    });
    assert.equal(rejected.status(), 403);
    assert.match((await rejected.json()).error, /solo lectura/i);
    const after = await state();
    assert.equal(after.rev, before.rev);
    assert.equal(after.t, before.t);
    assert.deepEqual(after.tm, before.tm);
    assert.equal(after.events[0].kind, 'RECHAZO');
    assert.equal(after.events[0].actor, 'observador');
    await logout();
  }

  try {
    await page.goto(base);
    await checkLogin();
    await shot('acceso');
    await widths('acceso');
    const initial = await enter('operador');
    assert.equal(Boolean(initial.segment), modular);
    if (modular) {
      assert.equal(initial.scenario, 'etapa2');
      assert.deepEqual(initial.segment.alive, { enlace: true, nandu: true });
      assert.equal(initial.segment.run_id, initial.tm.trace.run_id);
      assert.equal(initial.segment.step, 31);
      assert.equal(
        initial.tm.trace.packet_sha256,
        '94623edb530fb9b52cec90488ed898d158053a17b54c2a83c169ffddf80315f3'
      );
    }
    assert.equal(initial.tm.seq, 31);
    assert.equal(initial.tm.station, 'COR');
    assert.equal(initial.rate, 0);
    assert.equal(initial.tm.utc, Date.UTC(2026, 11, 12, 15, 1));
    assert.ok(
      initial.health.clock_alive && initial.health.db_bytes > 0 && initial.health.free_bytes > 0
    );
    await shot('mision');
    await widths('mision');
    assert.ok(fonts.has('/asset/mono.woff2'));
    const families = await page.evaluate(() =>
      [...document.fonts].filter((font) => font.status === 'loaded').map((font) => font.family)
    );
    assert.ok(
      ['IBM Plex Sans', 'IBM Plex Mono'].every((name) => families.includes(name)),
      'No se cargaron ambas familias tipográficas.'
    );
    console.log('Acceso y misión en COR con 31 muestras. Fuentes y mapa cargados.');

    await shot('movil');
    for (const id of [...details, 'historial', 'mision']) await view(id, mobile);
    await layout('mision');
    await keepFocus('#controls [data-command="PAUSE"]');
    await page.locator('#exercise [data-command="HEATER_FAULT"]').click();
    const cancel = dialog.locator('[value=cancel]');
    await cancel.waitFor();
    assert.ok(await cancel.evaluate((el) => el === document.activeElement));
    await cancel.click();
    await dialog.waitFor({ state: 'hidden' });
    assert.equal((await state()).rev, initial.rev);

    for (const id of details) {
      await view(id);
      if (id === 'seguridad') {
        assert.equal(await page.locator('#segment').count(), modular ? 1 : 0);
        if (modular) {
          assert.match(await page.locator('#segment').innerText(), /ÑANDÚ-1/);
          assert.equal(await page.locator('#segment .value').filter({ hasText: 'Activo' }).count(), 3);
        }
        const verified = await act('VERIFY');
        assert.equal(verified.events[0].kind, 'INTEGRIDAD');
      }
      // Esperar al ejercicio para documentar los mandos y sus verificaciones.
      if (id !== 'enlace' && id !== 'eventos') await shot(id);
    }
    await view('historial');
    await page.selectOption('#parameter', 'temp');
    await page.waitForFunction(() => parameter === 'temp' && !loading);
    assert.equal(await page.locator('.archive tbody tr').count(), 31);
    await keepFocus('#period');
    await view('mision');
    const alarm = await act('HEATER_FAULT', true);
    assert.equal(alarm.tm.mode, 'SAFE');
    assert.equal(alarm.tm.heater, true);
    assert.match(await page.locator('#alarm').innerText(), /THM-01/);
    await layout('alarma', mobile);
    await layout('alarma');
    const hot = await act('STEP60');
    assert.equal(hot.tm.seq, 62);
    assert.equal(hot.tm.temp, 41.133);
    assert.equal(hot.tm.load, 54);
    await shot('alarma');
    await keepFocus('#alarm [data-command="ACK"]');
    assert.equal((await act('ACK')).alarm.ack, 'operador');
    const isolated = await act('ISOLATE', true);
    assert.equal(isolated.tm.load, 16);
    assert.equal(isolated.tm.mode, 'SAFE');
    assert.equal((await act('STEP60')).tm.temp, 35.525);
    const recovered = await act('NOMINAL', true);
    assert.equal(recovered.tm.seq, 94);
    assert.equal(recovered.alarm, null);
    assert.equal(recovered.tm.mode, 'NOMINAL');
    assert.equal(recovered.now, Date.UTC(2026, 11, 12, 15, 3));
    assert.equal(recovered.tm.utc, recovered.now);
    assert.equal(recovered.events.filter((e) => e.kind === 'TC VERIFICADO').length, 2);
    assert.match(await page.locator('#time').innerText(), /15:03:00 UTC/);
    assert.match(await page.locator('#fresh').innerText(), /(?:^|\D)0*94(?!\d)/);
    console.log('THM-01, ACK, aislamiento, enfriamiento y retorno a NOMINAL, TM 94.');

    for (const id of ['enlace', 'eventos']) {
      await view(id);
      assert.match(await page.locator('#content').innerText(), /TC VERIFICADO/);
      await shot(id);
    }
    await view('mision');
    await page.locator('a[href="#historial/temp"]:visible').first().click();
    await page.waitForFunction(() => page === 'historial' && parameter === 'temp' && !loading);
    assert.equal(new URL(page.url()).hash, '#historial/temp');
    await page.locator('#chart').waitFor();
    await shot('historial');
    await widths('historial');
    const rows = page.locator('.archive tbody tr');
    const first = rows.first().locator('td').first();
    assert.equal(await rows.count(), 50);
    assert.equal(await first.innerText(), '94');
    assert.ok(await page.locator('#prev').isDisabled());
    await page.locator('#next').click();
    assert.equal(await rows.count(), 44);
    assert.equal(await first.innerText(), '44');
    assert.ok(await page.locator('#next').isDisabled());
    await page.locator('#prev').click();
    assert.equal(await first.innerText(), '94');
    assert.equal((await periodFilter('5')).length, 94);
    await page.selectOption('#parameter', 'voltage');
    await page.waitForFunction(() => parameter === 'voltage' && !loading);
    assert.match(await page.locator('.limits').innerText(), /15,635/);
    assert.equal((await periodFilter('all')).length, 94);
    await engineering(recovered);

    await view('mision');
    await act('RUN');
    await page.waitForFunction(() => S.tm.seq > 124);
    await act('PAUSE');
    for (let i = 0; i < 2; i++) await act('STEP60');
    const los = await state();
    assert.equal(los.geo.link, null);
    assert.ok(los.tm.t < los.t);
    assert.match(await page.locator('#warning').innerText(), /Sin contacto/);
    assert.ok(await page.locator('#exercise button').isDisabled());
    await view('enlace');
    assert.equal(await page.locator('#content [data-command]:enabled').count(), 0);
    const back = await act('NEXT_PASS', true);
    assert.equal(back.tm.station, 'USH');
    assert.equal(back.geo.link, 'USH');
    assert.equal(back.now, Date.UTC(2026, 11, 12, 16, 27, 8));
    assert.equal(await page.locator('#warning').innerText(), '');
    await view('historial');
    const recent = await periodFilter('5');
    assert.equal(recent.length, 1);
    assert.equal(await rows.count(), recent.length);
    assert.equal(await first.innerText(), String(back.tm.seq));
    assert.equal((await periodFilter('all')).length, back.tm.seq);
    await logout();
    await observer(back);
    assert.deepEqual(faults, []);
    console.log(
      '8 vistas en escritorio y móvil, foco, filtros, LOS, USH, ambos roles y cierre verificados.'
    );
  } catch (error) {
    await page.screenshot({ path: path.join(dir, 'error.png'), fullPage: true }).catch(() => {});
    if (faults.length) console.error(faults);
    throw error;
  } finally {
    for (const warning of warnings) console.warn(warning);
    await browser.close();
  }
}

run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
