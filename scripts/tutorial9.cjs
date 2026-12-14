// Sólo perfiles Essential de ensayo. Se graba la página, sin escritorio ni navegador personal.
'use strict';
const { chromium } = require('playwright');
const fs = require('node:fs'),
  path = require('node:path'),
  assert = require('node:assert/strict');

// La portada, el Hub y el PNG son páginas diferentes. Se guardan los cortes
// en tiempo real para volver a unir sólo las pestañas visibles del ejercicio.
async function firstMission(c, url, dir) {
  const { createHash } = require('node:crypto');
  const opened = new Map(),
    segments = [],
    rows = [];
  const source = 'http://127.0.0.11:8768';
  c.on('page', (pg) => opened.set(pg, Date.now()));
  const switchTo = (pg) => {
    const now = Date.now();
    if (segments.length) segments.at(-1).ms = now - segments.at(-1).at;
    if (pg) segments.push({ video: pg.video(), at: now, offset: now - opened.get(pg) });
  };
  async function hold(pg, ms, message) {
    await pg.mouse.move(4, 4);
    await pg.evaluate(() => document.fonts.ready);
    assert.equal(segments.at(-1).video, pg.video());
    rows.push({ at: Date.now() - segments[0].at, ms, message });
    await pg.waitForTimeout(ms);
  }
  const p = await c.newPage();
  await p.goto(url);
  await p.waitForSelector('.tiles');
  assert(!p.url().includes('entrada='));
  switchTo(p);
  await hold(p, 6200, 'En tu primera misión vas a obtener una imagen. Abrí Entrenamiento.');
  await p.click('#menu a[href="#practica"]');
  await p.waitForSelector('#start:enabled');
  assert.equal(await p.inputValue('#code'), 'NOM');
  assert.equal(await p.inputValue('#mode'), 'Guiada');
  await hold(p, 7300, 'En Essential elegí Primera observación y modalidad guiada. Iniciá la práctica.');
  await p.click('#start');
  await p.waitForSelector('#open:visible', { timeout: 30000 });
  await hold(p, 4100, 'Cuando el puesto esté listo, abrí el Hub.');
  const [h] = await Promise.all([c.waitForEvent('page'), p.click('#open')]);
  await h.waitForSelector('#enter');
  assert.equal(new URL(h.url()).origin, source);
  assert(!h.url().includes('inicio='));
  const state = async () => {
    const r = await c.request.get(source + '/api/state');
    assert(r.ok());
    return r.json();
  };
  const initial = await state();
  assert(initial.course.introductory && initial.t === 0 && initial.speed === 0);
  const action = async (selector) => {
    const [r] = await Promise.all([
      h.waitForResponse((r) => r.url() === source + '/api/action'),
      h.click(selector),
    ]);
    assert.equal(r.status(), 200);
  };
  switchTo(h);
  await hold(
    h,
    7000,
    'Leé el objetivo y la guía del primer pase. Dejá el reloj en pausa y abrí Meridiano.'
  );
  await h.click('#enter');
  await h.waitForSelector('select[name=kind]');
  await hold(
    h,
    6900,
    'En Planificación, Córdoba tiene contacto. Revisá el espacio libre y la reserva de energía.'
  );
  await h.selectOption('select[name=kind]', 'PAIR');
  assert.equal(await h.inputValue('input[name=id]'), 'IMG01');
  assert.equal(await h.inputValue('input[name=at]'), '5');
  assert.equal(await h.inputValue('input[name=down]'), '45');
  await hold(
    h,
    7700,
    'Elegí adquirir y descargar. Mantené el inicio a los cinco segundos y la bajada a los cuarenta y cinco.'
  );
  await hold(h, 5100, 'Pulsá Validar y reservar. Todavía no enviaste órdenes.');
  await action('form[data-form=plan] button[type=submit]');
  const release = (i) => '[data-act=release][data-id="C000' + i + '"]';
  const showQueue = async () =>
    h.locator('#trace').evaluate((e) => e.parentElement.scrollIntoView({ block: 'center' }));
  await h.waitForSelector(release(1));
  await showQueue();
  await hold(
    h,
    7700,
    'En la cola, leé los horarios. Liberá primero la adquisición, en la fila inferior.'
  );
  await action(release(1));
  await h.waitForSelector(release(1), { state: 'detached' });
  await showQueue();
  await hold(h, 5500, 'Después liberá la descarga. Comprobá que ambas órdenes cambien de estado.');
  await action(release(2));
  await h.waitForSelector(release(2), { state: 'detached' });
  await showQueue();
  await hold(h, 5100, 'Las órdenes están programadas. La imagen todavía no existe.');
  const advance = async () => {
    await h.evaluate(() => window.scrollTo(0, 0));
    await hold(h, 4600, 'Avanzá cuarenta segundos con el botón del reloj.');
    await action('[data-act=step][data-id="40"]');
    await h.waitForFunction(() => !busy);
    await h.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    return state();
  };
  const stored = await advance();
  assert.equal(stored.products[0].status, 'STORED');
  assert.equal(initial.last.values.OBC_FREE - stored.last.values.OBC_FREE, 48);
  await hold(
    h,
    7800,
    'Al pie de la página, la imagen está a bordo. Ocupa cuarenta y ocho mebibytes. Falta recibirla.'
  );
  const delivered = await advance();
  assert.equal(delivered.products[0].status, 'DELIVERED');
  assert.deepEqual(
    delivered.commands.map((x) => x.status),
    ['VERIFICADO', 'VERIFICADO']
  );
  await h.locator('img[alt^="Escena sintética"]').evaluate((img) => img.decode());
  await hold(h, 7600, 'La descarga terminó. Verificá las dos órdenes y abrí el enlace de la imagen.');
  const [picture] = await Promise.all([c.waitForEvent('page'), h.click('a[href="/api/product/IMG01"]')]);
  await picture.waitForSelector('img');
  await picture.locator('img').evaluate((img) => img.decode());
  const product = await c.request.get(picture.url());
  assert.equal(product.headers()['content-type'], 'image/png');
  assert.equal(
    createHash('sha256')
      .update(await product.body())
      .digest('hex'),
    delivered.products[0].digest
  );
  switchTo(picture);
  await hold(
    picture,
    5500,
    'Esta miniatura representa la escena simulada. Cerrá la pestaña para volver.'
  );
  switchTo(h);
  await picture.close();
  await hold(
    h,
    7400,
    'La huella permite comprobar la integridad del archivo. En esta prueba, la comparación fue correcta.'
  );
  await h.evaluate(() => window.scrollTo(0, 0));
  await hold(h, 4600, 'Volvé al Hub y abrí Expediente para documentar el resultado.');
  await h.click('#mast a[href="/"]');
  await h.waitForSelector('#enter');
  await h.click('nav a[href="#expediente"]');
  await h.selectOption('select[name=field]', 'Evidencia');
  await h.selectOption('select[name=seat]', 'controller');
  await h.selectOption('select[name=owner]', 'controller');
  await h.fill(
    'form[data-do=record] textarea',
    'Control recibió IMG01 en T+80 s. Dos órdenes verificadas. La huella de la imagen coincide con la del producto.'
  );
  await h.locator('form[data-do=record] button').scrollIntoViewIfNeeded();
  await hold(
    h,
    7100,
    'Registrá una evidencia. Indicá quién recibió el producto, cuándo llegó y qué comprobaste.'
  );
  await action('form[data-do=record] button');
  await h.waitForSelector('#records article');
  await h.evaluate(() => window.scrollTo(0, 0));
  await hold(h, 5100, 'Confirmá la anotación y entrá en Evaluación.');
  await h.click('nav a[href="#revision"]');
  await h.fill(
    'form[data-do=deliver] textarea',
    'IMG01 entregada y verificada. Sin pendientes. Volver a comprobar el enlace y la reserva antes de la próxima adquisición.'
  );
  await hold(
    h,
    7000,
    'Dejá una consigna de relevo y los pendientes. Elegí Entregar y cerrar. Confirmá la entrega.'
  );
  h.once('dialog', (d) => d.accept());
  await action('form[data-do=deliver] button');
  await h.waitForSelector('a[href="/api/handover"]');
  const result = await state();
  assert.equal(result.run, initial.run);
  assert(result.closed && result.course.outcome.delivered === 1 && result.course.outcome.verified === 2);
  assert.equal(result.handover.records[0].field, 'Evidencia');
  await h.evaluate(() => window.scrollTo(0, 0));
  await hold(
    h,
    7300,
    'El libro está cerrado. Una imagen entregada y dos mandos verificados. Salí del Hub.'
  );
  await h.click('#leave');
  await h.waitForSelector('#leave[hidden]', { state: 'attached' });
  switchTo(p);
  await h.close();
  await hold(p, 5100, 'En la portada, detené la práctica. Así liberás el puesto.');
  p.once('dialog', (d) => d.accept());
  await p.click('#stop');
  await p.waitForSelector('#start:enabled', { timeout: 30000 });
  await hold(p, 4200, 'La misión terminó. Ya podés iniciar otro ejercicio.');
  switchTo(null);
  await p.click('#exit');
  await p.waitForSelector('h1:has-text("Inicio cerrado")');
  await c.close();
  const cuts = [];
  for (const { video, offset, ms } of segments) {
    const file = await video.path();
    assert.equal(path.dirname(file), dir);
    cuts.push({ name: path.basename(file), offset, ms });
  }
  fs.writeFileSync(path.join(dir, 'guion2.json'), JSON.stringify({ cuts, rows }));
  console.log(
    'Primera misión · IMG01 íntegra, dos mandos verificados, evidencia, cierre y parada.',
    cuts.length,
    'segmentos.',
    rows.length,
    'locuciones.'
  );
}
async function capture() {
  const url = fs.readFileSync(0, 'utf8'),
    dir = process.argv[2],
    org = new URL(url).origin;
  assert(/^http:\/\/127\.0\.0\.17:\d+$/.test(org));
  const size = { width: 1536, height: 900 },
    b = await chromium.launch();
  try {
    const c = await b.newContext({
      viewport: size,
      recordVideo: { dir, size },
      locale: 'es-AR',
      reducedMotion: 'reduce',
    });
    const errors = [];
    await c.route('**/*', (r) =>
      [org, 'http://127.0.0.11:8768'].includes(new URL(r.request().url()).origin)
        ? r.continue()
        : r.abort()
    );
    c.on('page', (p) => p.on('pageerror', (e) => errors.push(e.name)));
    if (process.env.SOCL_TUTORIAL_MISION === '1') {
      await firstMission(c, url, dir);
      assert.deepEqual(errors, []);
      return;
    }
    const p = await c.newPage(),
      v = p.video();
    const cues = [[], []],
      hold = async (pg, ms, message) => {
        const i = pg === p ? 0 : 1;
        const t = await pg.evaluate(() => performance.timeOrigin + performance.now());
        cues[i].push({ at: t, ms, message });
        await pg.waitForTimeout(ms);
      };
    await p.goto(url);
    await p.waitForSelector('.tiles');
    assert(!p.url().includes('entrada='));
    await hold(p, 6100, 'Abrí SOC-L. Para estudiar en este equipo, entrá en Academia.');
    await p.click('.tile[href="#academia"]');
    await p.waitForSelector('#exam');
    await p.mouse.move(4, 4);
    await hold(p, 6800, 'Elegí un módulo. Leé su objetivo y los requisitos antes de comenzar.');
    await p.locator('#exam').scrollIntoViewIfNeeded();
    await hold(p, 5100, 'Al final de cada clase podés comprobar tu respuesta.');
    await p.check('#exam input[value="1"]');
    await p.click('#exam button');
    await p.waitForSelector('.rail b[data-id="F01"]:not(:empty)');
    await hold(p, 5600, 'Tu avance se guarda en el equipo. La misión sigue apagada.');
    await p.click('.lesson a[href="#practica/NOM"]');
    await p.waitForSelector('#start:enabled');
    await hold(p, 6900, 'Para practicar, elegí Essential, Primera observación y modalidad guiada.');
    await p.click('#start');
    await p.waitForSelector('#open:visible', { timeout: 30000 });
    await hold(p, 4800, 'Cuando el puesto esté listo, pulsá Abrir Hub.');
    const [h] = await Promise.all([c.waitForEvent('page'), p.click('#open')]),
      w = h.video();
    await h.waitForSelector('#enter');
    assert(!h.url().includes('inicio='));
    await hold(h, 6700, 'El centro de práctica presenta el objetivo del turno. Abrí Meridiano.');
    await h.click('#enter');
    await h.click('#nav [data-id=overview]');
    await h.waitForSelector('#tendencia svg');
    await h.mouse.move(2, 2);
    await hold(
      h,
      7800,
      'En Misión, ubicá la estación, la última muestra y el tiempo que queda de contacto.'
    );
    await h.click('[data-act=step][data-id="5"]');
    await h.waitForFunction(() => document.querySelector('#clockbar').textContent.includes('00:00:05'));
    await hold(h, 6700, 'Avanzá cinco segundos. Verificá la nueva secuencia y el cambio en la gráfica.');
    await h.click('[data-bus=TCS]');
    await h.waitForSelector('#plot svg');
    await hold(
      h,
      7200,
      'En Nave, contrastá las sondas de batería. Revisá la unidad y la hora de la muestra.'
    );
    await h.goto('http://127.0.0.11:8768/');
    await h.waitForSelector('#leave:visible');
    await hold(h, 6800, 'Para terminar, cerrá la sesión. Después, en la portada, detené la práctica.');
    await h.click('#leave');
    await h.waitForSelector('#leave[hidden]', { state: 'attached' });
    await h.close();
    p.once('dialog', (d) => d.accept());
    await p.click('#stop');
    await p.waitForSelector('#start:enabled', { timeout: 30000 });
    await p.click('#exit');
    await p.waitForSelector('h1:has-text("Inicio cerrado")');
    await c.close();
    assert.deepEqual(errors, []);
    for (const [i, video] of [v, w].entries()) {
      const file = await video.path();
      assert.equal(path.dirname(file), dir);
      const start = cues[i][0].at;
      const rows = cues[i].map((x) => ({ ...x, at: Math.round(x.at - start) }));
      fs.writeFileSync(
        path.join(dir, 'guion' + i + '.json'),
        JSON.stringify({ name: path.basename(file), rows })
      );
    }
  } finally {
    await b.close();
  }
}
capture().catch((e) => {
  console.error(e.message.replace(/#entrada=\S+/g, '[omitido]').slice(-300));
  process.exitCode = 1;
});
