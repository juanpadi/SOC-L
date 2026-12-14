'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  assert = require('node:assert/strict'),
  { chromium } = require('playwright');
async function run() {
  const entry = fs.readFileSync(0, 'utf8'),
    org = new URL(entry).origin,
    dir = process.argv[2],
    continuous = process.argv[3] === 'continuity',
    study = process.argv[3] === 'study';
  assert(/^http:\/\/127\.0\.0\.17:\d+$/.test(org));
  const b = await chromium.launch();
  try {
    const c = await b.newContext({
      ...(process.env.SOCL_VIDEO_LOCAL === '1'
        ? { recordVideo: { dir: path.join(dir, 'video'), size: { width: 1366, height: 768 } } }
        : {}),
      viewport: { width: 1536, height: 900 },
      locale: 'es-AR',
      reducedMotion: 'reduce',
    });
    let errors = [],
      requests = [],
      operating = false;
    await c.route('**/*', (r) => {
      const uri = new URL(r.request().url());
      if (uri.origin === org || (operating && uri.origin === 'http://127.0.0.11:8768'))
        return r.continue();
      requests.push(uri.hostname);
      return r.abort();
    });
    const p = await c.newPage();
    p.setDefaultTimeout(8000);
    c.on('page', (pg) => pg.on('pageerror', (e) => errors.push(e.name)));
    p.on('pageerror', (e) => {
      console.log(e.name, e.message.slice(0, 70));
      errors.push(e.name);
    });
    const fit = async (pg = p) =>
      assert(
        await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
        'Desborde horizontal ' + new URL(pg.url()).pathname
      );
    const shot = async (name, pg = p) => {
      await pg.evaluate(() => document.fonts.ready);
      await pg.waitForTimeout(240);
      await pg.screenshot({ path: path.join(dir, name + '.png') });
      await fit(pg);
    };
    const begin = Date.now();
    await p.goto(entry);
    await p.waitForSelector('.tiles');
    assert(!p.url().includes('entrada='));
    console.log('Portada', Date.now() - begin, 'ms');
    await shot('inicio');
    const contrast = await p.evaluate(() => {
      const el = document.documentElement;
      const brightness = (val) => {
        if (val.length === 4) val = '#' + [...val.slice(1)].map((x) => x + x).join('');
        const [r, g, b] = val
          .slice(1)
          .match(/../g)
          .map((part) => parseInt(part, 16) / 255)
          .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
      };
      const pairs = [];
      for (const theme of ['oscuro', 'claro', 'turno'])
        for (const contrast of ['normal', 'alto']) {
          el.dataset.theme = theme;
          el.dataset.contrast = contrast;
          const val = (name) =>
            brightness(
              getComputedStyle(el)
                .getPropertyValue('--' + name)
                .trim()
            );
          for (const bg of ['panel', 'raised', 'base', 'amber'])
            for (const fg of bg === 'amber' ? ['on'] : ['ink', 'dim', 'amber', 'cyan', 'ok', 'bad']) {
              const a = val(bg),
                b = val(fg);
              pairs.push({
                theme,
                contrast,
                bg,
                fg,
                ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05),
              });
            }
        }
      el.dataset.theme = 'oscuro';
      el.dataset.contrast = 'normal';
      return pairs.sort((a, b) => a.ratio - b.ratio);
    });
    console.log('Contraste de variables', contrast.length, 'pares', contrast[0]);
    assert(contrast.every((x) => x.ratio >= 4.5));
    await p.focus('[data-lectura]');
    await p.keyboard.press('Enter');
    await p.waitForSelector('dialog[open]');
    await p.keyboard.press('Escape');
    await p.waitForSelector('dialog[open]', { state: 'hidden' });
    assert.equal(
      (
        await c.request.post(org + '/local', { data: { action: 'status' }, headers: { Origin: org } })
      ).status(),
      403
    );
    assert.equal(
      (
        await c.request.post(org + '/local', {
          data: { action: 'enter', key: entry.split('=')[1] },
          headers: { Origin: org },
        })
      ).status(),
      403
    );
    assert.equal((await c.request.get(org + '/manual/instructor')).status(), 404);
    const first = Date.now();
    await p.click('.tile[href="#academia"]');
    await p.waitForSelector('#exam');
    console.log('Abrir Academia', Date.now() - first, 'ms');
    await p.mouse.move(2, 2);
    await shot('academia');
    const lessons = await p.evaluate(() => window.ACADEMY.es.map(({ id, answer }) => ({ id, answer })));
    assert.equal(lessons.length, 20);
    for (const l of lessons) {
      await p.locator('.rail a[href="#academia/' + l.id + '"]').click();
      await p.waitForSelector('#exam[data-id="' + l.id + '"]');
      const img = p.locator('.lesson img');
      await img.evaluate((e) => e.decode());
      if (l.id === 'F01') {
        await p.check('#exam input[value="0"]');
        await p.click('#exam button');
        assert.match(await p.innerText('#answer'), /Revisá/);
      }
      await p.check('#exam input[value="' + l.answer + '"]');
      await p.click('#exam button');
      await p.waitForSelector('.rail b[data-id="' + l.id + '"]:not(:empty)');
    }
    await p.reload();
    await p.waitForSelector('#exam');
    assert.match(await p.innerText('#adv'), /20 de 20/);
    for (const id of ['biblioteca', 'admin', 'operaciones', 'cyber', 'practica', 'inicio']) {
      await p.click('#menu a[href="#' + id + '"]');
      await p.waitForSelector('#menu a[aria-current][href="#' + id + '"]');
      if (id === 'biblioteca') {
        for (const link of await p.locator('.rail a').all()) {
          await link.click();
          await p.waitForFunction(() => document.querySelector('#read')?.textContent.length > 120);
        }
      }
      await p.mouse.move(0, 0);
      await shot(id);
    }
    for (const width of [1280, 390, 768, 1920]) {
      await p.setViewportSize({ width, height: width === 390 ? 844 : 900 });
      for (const id of ['inicio', 'academia', 'practica']) {
        await p.click('#menu a[href="#' + id + '"]');
        await p.waitForSelector('#menu a[aria-current][href="#' + id + '"]');
        await fit();
        if (width === 390) await shot(id + '-movil');
      }
    }
    await p.setViewportSize({ width: 1366, height: 768 });
    await p.click('[data-lectura]');
    await p.selectOption('dialog [name=size]', '200');
    await p.selectOption('dialog [name=contrast]', 'alto');
    await p.click('dialog button');
    await fit();
    await shot('zoom');
    await p.click('[data-lectura]');
    await p.selectOption('dialog [name=size]', '100');
    await p.selectOption('dialog [name=contrast]', 'normal');
    await p.selectOption('dialog [name=theme]', 'claro');
    await p.click('dialog button');
    await shot('claro');
    await p.click('[data-lectura]');
    await p.selectOption('dialog [name=theme]', 'oscuro');
    await p.click('dialog button');
    console.log('20 lecciones, persistencia, 6 destinos, 4 anchos y ampliación verificados');
    if (!study) {
      await p.click('#menu [href="#academia"]');
      await p.click('.lesson a[href="#practica/NOM"]');
      await p.waitForSelector('#start:enabled');
      if (continuous) await p.selectOption('#mode', 'Individual');
      else {
        assert.equal(await p.inputValue('#code'), 'NOM');
        assert.equal(await p.inputValue('#mode'), 'Guiada');
      }
      let switching;
      for (const scenario of continuous ? ['CYB-04', 'CYB-09', 'CYB-10'] : ['NOM', 'GUARDIA', 'TERM']) {
        await p.selectOption('#code', scenario);
        const t = Date.now();
        await p.click('#start');
        await p.waitForSelector('#open:visible', { timeout: 30000 });
        if (switching)
          console.log('Cambio de escenario hasta ' + scenario, Date.now() - switching, 'ms');
        operating = true;
        console.log(scenario, 'listo desde el clic', Date.now() - t, 'ms');
        const hubTime = Date.now();
        const [h] = await Promise.all([c.waitForEvent('page'), p.click('#open')]);
        h.setDefaultTimeout(11000);
        await h.waitForSelector('#enter');
        assert(!h.url().includes('inicio='));
        console.log('Hub', Date.now() - hubTime, 'ms');
        await shot('hub-' + scenario, h);
        if (continuous)
          await require('./continuidad9.cjs')(h, scenario, (name, pg) => shot(name, pg), fit);
        if (scenario === 'NOM') await require('./nominal9.cjs')(h, shot);
        if (scenario === 'TERM') await require('./meridiano9.cjs')(h, (name, pg) => shot(name, pg), fit);
        await h.click('#leave');
        await h.waitForSelector('#leave[hidden]', { state: 'attached' });
        await h.close();
        p.once('dialog', (d) => d.accept());
        switching = Date.now();
        await p.click('#stop');
        await p.waitForSelector('#start:enabled', { timeout: 30000 });
        operating = false;
        console.log('Ciclo completo', Date.now() - t, 'ms');
      }
    }
    assert.deepEqual(requests, []);
    assert.deepEqual(errors, []);
    await p.click('#exit');
    await p.waitForSelector('h1:has-text("Inicio cerrado")');
    await p.waitForTimeout(150);
    assert.deepEqual(errors, []);
    await c.close();
  } finally {
    await b.close();
  }
}
run().catch((e) => {
  console.error(e.message.replace(/#entrada=\S+/g, '[omitido]').slice(-530));
  process.exitCode = 1;
});
