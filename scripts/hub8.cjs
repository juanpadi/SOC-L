'use strict';
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const nominal = require('./nominal9.cjs');
const assert = require('node:assert/strict');
async function run() {
  const target = fs.readFileSync(0, 'utf8').trim(),
    origin = 'http://127.0.0.11:8768';
  const id = process.argv[2];
  if (!target.startsWith(origin + '/#inicio=') || !/^[a-f0-9]{16}$/.test(id))
    throw Error('Entrada de ensayo inválida');
  const dest = path.resolve('.local/etapa8/ensayos', id);
  assert.equal(fs.realpathSync.native(dest), dest);
  const browser = await chromium.launch({ headless: true });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 970 }, locale: 'es-AR' });
    await ctx.route('**/*', (r) =>
      new URL(r.request().url()).origin === origin ? r.continue() : r.abort()
    );
    const p = await ctx.newPage();
    p.setDefaultTimeout(13000);
    const errors = [];
    p.on('pageerror', (e) => errors.push(e.name + ' ' + e.message.slice(0, 65)));
    const shot = (name) => p.screenshot({ path: path.join(dest, name + '.png'), fullPage: true });
    const fit = async () =>
      assert(await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 2));
    await p.goto(target);
    await p.waitForSelector('#enter');
    assert(!p.url().includes('inicio='));
    assert.equal((await ctx.request.get(origin + '/api/docente')).status(), 403);
    await p.evaluate(() => document.fonts.ready);
    await shot('hub');
    await fit();
    await p.setViewportSize({ width: 390, height: 840 });
    await shot('movil');
    await fit();
    await p.click('nav a[href="#academia"]');
    await p.waitForSelector('#exam');
    await p.selectOption('#exam select', '0');
    await p.click('#exam button');
    await p.waitForSelector('#answer:not(:empty)');
    await fit();
    await p.setViewportSize({ width: 1440, height: 970 });
    await p.click('nav a[href="#inicio"]');
    await nominal(p, shot);
    await p.click('#leave');
    await p.waitForSelector('#leave[hidden]', { state: 'attached' });
    assert.equal((await ctx.request.get(origin + '/api/state')).status(), 401);
    assert.equal(
      (
        await ctx.request.post(origin + '/ingresar', {
          headers: { Origin: origin },
          data: { ticket: target.split('=')[1] },
        })
      ).status(),
      403
    );
    assert.deepEqual(errors, []);
    console.log('Móvil, Academia, Open MCT, expediente, entrega y rechazo de reuso verificados.');
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(
    String(e.message)
      .replace(/inicio=[^\\s]*/g, '[omitido]')
      .slice(0, 220),
    e.stack
      .split('\n')
      .filter((x) => x.includes('hub8.cjs'))
      .at(-1)
  );
  process.exitCode = 1;
});
