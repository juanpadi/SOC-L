'use strict';
const crypto = require('node:crypto');
const assert = require('node:assert/strict');

// Reutilizado por la prueba del escritorio Tk y por la portada. Se devuelve
// el mismo Hub con el libro cerrado y la sesión lista para salir.
module.exports = async (p, shot) => {
  const ctx = p.context(),
    origin = new URL(p.url()).origin;
  assert.equal(origin, 'http://127.0.0.11:8768');
  const state = async () => {
    const r = await ctx.request.get(origin + '/api/state');
    assert(r.ok());
    return r.json();
  };
  const initial = await state();
  assert.equal(initial.course.profile, 'Essential');
  assert.equal(initial.course.mode, 'Guiada');
  assert(initial.course.introductory);
  assert.equal(initial.t, 0);
  await p.click('#enter');
  await p.waitForSelector('select[name=kind]');
  await p.selectOption('select[name=kind]', 'PAIR');
  await p.fill('input[name=id]', 'IMG01');
  assert.equal(await p.inputValue('input[name=at]'), '5');
  assert.equal(await p.inputValue('input[name=down]'), '45');
  const issue = async (q) => {
    const [r] = await Promise.all([
      p.waitForResponse((r) => r.url() === origin + '/api/action'),
      p.click(q),
    ]);
    if (!r.ok()) throw Error((await r.json()).error);
  };
  await issue('form[data-form=plan] button[type=submit]');
  for (const k of ['C0001', 'C0002']) {
    const sel = '[data-act="release"][data-id="' + k + '"]';
    await p.waitForSelector(sel);
    if (k === 'C0001') {
      await p.locator(sel).scrollIntoViewIfNeeded();
      await shot('nom-cola', p);
    }
    await issue(sel);
    await p.waitForSelector(sel, { state: 'detached' });
  }
  const advance = async (seconds) => {
    await issue('[data-act="step"][data-id="' + seconds + '"]');
    await p.waitForFunction(() => !busy);
    return state();
  };
  const a = await state(),
    b = await advance(40);
  assert.equal(b.products[0].status, 'STORED');
  assert.equal(a.last.values.OBC_FREE - b.last.values.OBC_FREE, 48);
  const c = await advance(40);
  assert.equal(c.products[0].status, 'DELIVERED');
  assert.equal(c.run, initial.run);
  assert.deepEqual(
    c.commands.map((x) => x.status),
    ['VERIFICADO', 'VERIFICADO']
  );
  const prod = await ctx.request.get(origin + '/api/product/IMG01');
  assert(prod.ok());
  assert.equal(
    crypto
      .createHash('sha256')
      .update(await prod.body())
      .digest('hex'),
    c.products[0].digest
  );
  console.log(
    'NOM · IMG01 almacenada a T+' +
      b.t +
      ', descargada a T+' +
      c.t +
      ', dos mandos verificados y SHA-256 coincidente. TM',
    c.last.seq
  );
  await p.click('#mast a[href="/"]');
  await p.waitForSelector('#enter');
  const [mct] = await Promise.all([ctx.waitForEvent('page'), p.click('#quick a[href^="/mct6"]')]);
  await mct.waitForSelector('.c-plot canvas', { timeout: 25000 });
  await mct.close();
  await p.click('nav a[href="#expediente"]');
  await p.selectOption('select[name=field]', 'Evidencia');
  await p.fill(
    'form[data-do=record] textarea',
    'Entrega comprobada mediante huella y telemetría posterior.'
  );
  await issue('form[data-do=record] button');
  await p.waitForSelector('#records article');
  await shot('nom-expediente', p);
  await p.click('nav a[href="#revision"]');
  await p.fill(
    'form[data-do=deliver] textarea',
    'Imagen verificada. Conservar margen en la reserva para el próximo pase.'
  );
  p.once('dialog', (d) => d.accept());
  await issue('form[data-do=deliver] button');
  await p.waitForSelector('a[href="/api/handover"]');
  const result = await state();
  assert.equal(result.run, initial.run);
  assert.equal(result.closed, true);
  assert.equal(result.course.code, 'NOM');
  assert.equal(result.course.outcome.delivered, 1);
  assert.equal(result.course.outcome.verified, 2);
  assert.equal(result.handover.records.length, 1);
  assert.equal(result.handover.records[0].field, 'Evidencia');
  assert.deepEqual(result.handover.records, result.course.records);
  await shot('nom-entrega', p);
  console.log('NOM · Open MCT, expediente, relevo y entrega del mismo libro verificados.');
};
