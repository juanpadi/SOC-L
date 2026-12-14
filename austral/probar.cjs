'use strict';

// Invocado por austral.probar. La contraseña de un solo ensayo llega por la entrada estándar.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const checkIcons = require('../scripts/check_icons.cjs');

const [, , port, variant, stage] = process.argv;
assert.match(variant || '', /^[abc]$/);
assert.ok(Number.isInteger(+port) && +port > 0 && +port <= 65535);
const temp = path.resolve(__dirname, '../.local/tmp');
assert.equal(
  require('node:path').parse(temp).root.toLowerCase(),
  require('node:path').parse(__dirname).root.toLowerCase()
);
assert.equal(path.dirname(stage), temp);
assert.match(path.basename(stage), /^austral-png-/);
const base = 'http://127.0.0.1:' + port;
const password = fs.readFileSync(0, 'utf8');
const desktop = { width: 1600, height: 1000 };
const mobile = { width: 390, height: 844 };

async function run(browser) {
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
    p.on('pageerror', (err) => faults.push(err.message));
    p.on('console', (message) => {
      const msg = message.text().slice(0, 200);
      if (message.type() === 'warning') warnings.add(msg);
      if (message.type() !== 'error') return;
      if (msg.includes('401') && message.location().url === base + '/api/state') return;
      faults.push(msg);
    });
  });
  context.on('response', (response) => {
    const url = response.url();
    if (response.status() === 401 && url === base + '/api/state') return;
    if (response.status() >= 400) faults.push(response.status() + ' ' + url);
    if (response.ok() && response.request().resourceType() === 'font')
      fonts.add(new URL(url).pathname.split('/').at(-1));
  });
  await context.route('**/*', (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== base) {
      faults.push('Petición externa bloqueada ' + url.origin);
      return route.abort();
    }
    return route.continue();
  });

  const p = await context.newPage();
  p.setDefaultTimeout(10000);
  async function state() {
    const response = await context.request.get(base + '/api/state');
    assert.equal(response.status(), 200);
    return response.json();
  }
  async function settle() {
    await p.evaluate(async () => {
      await document.fonts.ready;
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    });
  }
  async function layout(name, size = desktop) {
    if (p.viewportSize().width !== size.width) await p.setViewportSize(size);
    await settle();
    const width = await p.evaluate(() => document.documentElement.scrollWidth);
    assert.ok(width <= size.width, name + ' excede la ventana de ' + size.width + ' px con ' + width);
  }
  async function widths(name) {
    for (const width of [1366, 1180, 1024, 820, 390, 360]) {
      await layout(name, { width, height: width <= 390 ? mobile.height : 768 });
    }
    await layout(name);
  }
  async function shot(name) {
    await p.locator('#notice').waitFor({ state: 'hidden' });
    await p.mouse.move(-10, -10);
    await p.evaluate(() => window.scrollTo(0, 0));
    await layout(name);
    const bytes = await p.screenshot({
      path: path.join(stage, variant + '-' + name + '.png'),
      fullPage: false,
      animations: 'disabled',
      caret: 'hide',
      scale: 'css',
    });
    assert.equal(bytes.readUInt32BE(16), desktop.width);
    assert.equal(bytes.readUInt32BE(20), desktop.height);
  }
  async function act(code, confirm = false) {
    const action = p.locator('[data-command="' + code + '"]:visible').first();
    const wait = p.waitForResponse((r) => r.url() === base + '/api/action');
    await action.click();
    if (confirm) await p.locator('#confirm .primary').click();
    const response = await wait;
    assert.equal(response.status(), 200, code);
    const { rev } = await response.json();
    await p.waitForFunction((rev) => S.rev === rev && !loading, rev);
    const s = await state();
    assert.equal(s.rev, rev);
    assert.equal(s.rate, 0);
    assert.equal(s.fault, null);
    return s;
  }
  async function view(id) {
    await p
      .locator('.nav[href="#' + id + '"]:visible')
      .first()
      .click();
    await p.waitForFunction((id) => page === id && !loading, id);
    await p.locator('#content').waitFor();
    await layout(id);
  }

  try {
    await p.goto(base);
    await checkIcons(p, base);
    await p.goto(base + '/' + variant);
    const login = p.locator('#login');
    await login.waitFor();
    await checkIcons(p, base);
    assert.equal(await login.locator('input[name="name"]').inputValue(), 'operador');
    assert.equal(await login.locator('input[name="password"]').inputValue(), '');
    await shot('acceso');
    await widths('acceso');
    await login.locator('input[name="password"]').fill(password);
    await login.locator('button[type="submit"], button:not([type])').first().click();
    await p.waitForFunction(() => S?.tm?.seq === 31 && !loading);
    const initial = await state();
    assert.equal(initial.scenario, 'austral');
    assert.equal(initial.tm.station, 'COR');
    assert.equal(initial.rate, 0);
    assert.equal(initial.tm.utc, Date.UTC(2026, 11, 12, 15, 1));
    await layout('mision');
    await p.locator('#controls [data-command="PAUSE"]').focus();
    await p.evaluate(() => refresh(true));
    assert.equal(await p.evaluate(() => document.activeElement.dataset.command), 'PAUSE');
    await p.locator('#exercise button').click();
    await p.locator('#confirm [value=cancel]').click();
    assert.equal((await state()).rev, initial.rev);

    const alarm = await act('HEATER_FAULT', true);
    assert.equal(alarm.tm.mode, 'SAFE');
    assert.equal(alarm.tm.heater, true);
    assert.match(alarm.alarm.cause, /THM-01/);
    assert.match(await p.locator('#alarm').innerText(), /THM-01/);
    await layout('alarma', mobile);
    await layout('alarma');
    const hot = await act('STEP60');
    assert.equal(hot.tm.seq, 62);
    assert.equal(hot.tm.temp, 41.133);
    assert.equal(hot.tm.load, 54);
    if (variant === 'c') {
      await view('salud');
      const craft = p.locator('.health .craft');
      assert.match(await craft.innerText(), /TM 62/);
      assert.equal(await p.locator('.health a.channel:visible').count(), 5);
      const limits = await p.locator('.safeguards').boundingBox();
      const nav = await p.locator('#nav').boundingBox();
      assert.ok(limits.y + limits.height <= nav.y);
      await layout('salud', mobile);
      assert.equal(await craft.isVisible(), false);
      assert.equal(await p.locator('.health a.channel:visible').count(), 5);
      await layout('salud');
      await craft.locator('.thermal').click();
      await p.waitForFunction(() => page === 'historial' && parameter === 'temp' && !loading);
      assert.equal(await p.evaluate(() => historyRows.at(-1).seq), 62);
      await view('salud');
      assert.equal((await state()).rev, hot.rev);
    }
    assert.equal((await act('ACK')).alarm.ack, 'operador');
    const isolated = await act('ISOLATE', true);
    assert.equal(isolated.tm.load, 16);
    assert.equal(isolated.tm.mode, 'SAFE');
    assert.equal((await act('STEP60')).tm.temp, 35.525);
    const recovered = await act('NOMINAL', true);
    assert.equal(recovered.tm.seq, 94);
    assert.equal(recovered.tm.mode, 'NOMINAL');
    assert.equal(recovered.alarm, null);
    assert.equal(recovered.now, Date.UTC(2026, 11, 12, 15, 3));
    assert.equal(recovered.tm.utc, recovered.now);
    assert.equal(recovered.events.filter((e) => e.kind === 'TC VERIFICADO').length, 2);
    if (variant === 'c') await view('mision');
    assert.match(await p.locator('body').innerText(), /15:03:00/);
    await shot('mision');
    await widths('mision');

    const link = p.locator('a[href="#historial/temp"]:visible').first();
    if (await link.count()) await link.click();
    else await p.evaluate(() => (location.hash = 'historial/temp'));
    await p.waitForFunction(() => page === 'historial' && parameter === 'temp' && !loading);
    assert.equal(new URL(p.url()).hash, '#historial/temp');
    assert.equal(await p.evaluate(() => historyRows.length), 94);
    await shot('historial');
    await widths('historial');
    await p.locator('#next').click();
    assert.equal(await p.locator('tbody tr:first-child td:first-child').textContent(), '44');
    await p.locator('#prev').click();
    assert.equal(await p.locator('tbody tr:first-child td:first-child').textContent(), '94');
    await p.locator('#period').selectOption('5');
    await p.waitForFunction(() => period === '5' && !loading);
    await p.locator('#parameter').selectOption('voltage');
    await p.waitForFunction(() => parameter === 'voltage' && !loading);
    assert.match(await p.locator('.limits').innerText(), /15,635/);
    assert.ok(fonts.has('mono.woff2'), [...fonts].join(', '));
    const loaded = await p.evaluate(() =>
      [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family)
    );
    assert.ok(
      ['IBM Plex Sans', 'IBM Plex Mono'].every((name) => loaded.includes(name)),
      'No se cargaron ambas familias tipográficas.'
    );

    for (const id of ['salud', 'terreno', 'orbita', 'enlace', 'eventos', 'seguridad', 'mision']) {
      await view(id);
      await layout(id, mobile);
      await layout(id);
    }
    const mct = await context.newPage();
    const history = mct.waitForResponse((r) => r.url().startsWith(base + '/api/history?'));
    await mct.goto(base + '/mct');
    assert.equal((await (await history).json()).rows.at(-1).seq, 94);
    await mct.waitForFunction(
      () => document.querySelector('canvas') && document.body.innerText.includes('Carga de batería'),
      null,
      { timeout: 15000 }
    );
    await mct.close();
    for (let i = 0; i < 3; i++) await act('STEP60');
    const lost = await state();
    assert.equal(lost.geo.link, null);
    assert.ok(lost.tm.t < lost.t);
    assert.match(await p.locator('#warning').innerText(), /Sin contacto/);
    assert.equal(await p.locator('#exercise button').isDisabled(), true);
    assert.match(await p.locator('.link-block').innerText(), /AOS/);
    if (variant === 'c') {
      await view('salud');
      assert.match(await p.locator('.health .antenna').innerText(), /Sin señal/i);
      assert.ok((await p.locator('.health .craft .band').innerText()).includes(`TM ${lost.tm.seq}`));
      assert.equal(await p.locator('.safeguards [data-command="SAFE"]').isDisabled(), true);
      await view('mision');
    }
    const back = await act('NEXT_PASS', true);
    assert.ok(back.geo.link);
    assert.equal(await p.locator('#warning').innerText(), '');
    await act('NEXT_PASS', true);
    const tomorrow = await act('NEXT_PASS', true);
    assert.equal(new Date(tomorrow.now).getUTCDate(), 13);
    await view('historial');
    await p.locator('#period').selectOption('all');
    await p.waitForFunction(() => period === 'all' && !loading);
    assert.match(await p.locator('.chartbox .band').innerText(), /12\/12\/2026.*13\/12\/2026/s);
    await p.locator('#logout').click();
    await login.waitFor();
    assert.equal((await context.request.get(base + '/api/latest')).status(), 401);
    assert.deepEqual(faults, []);
    console.log(
      variant.toUpperCase() +
        ' · TM 94 a las 15:03:00 UTC, 8 vistas, móvil, Plex, filtros, Open MCT, pérdida y recuperación de enlace y cierre correctos.'
    );
  } finally {
    if (faults.length) console.error('Errores de la interfaz', faults);
    for (const warning of warnings) console.warn('Aviso del navegador', warning);
    await context.close();
  }
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  try {
    await run(browser);
  } finally {
    await browser.close();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
