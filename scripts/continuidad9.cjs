'use strict';
// Todas las mutaciones pasan por los controles de la interfaz. Las dos lecturas
// de contraste usan la misma sesión, sin consultar el libro ni el rol docente.
const assert = require('node:assert/strict');

module.exports = async (p, code, shot, fit) => {
  const origin = new URL(p.url()).origin;
  assert.equal(origin, 'http://127.0.0.11:8768');
  assert(['CYB-04', 'CYB-09', 'CYB-10'].includes(code));
  const begin = Date.now();
  await p.setViewportSize({ width: 1536, height: 900 });
  const open = async (url, ready) => {
    await p.goto(origin + url);
    await p.waitForSelector(ready);
    await fit(p);
  };
  const capture = async (name) => {
    const focus = p.locator('#range, #records');
    if (await focus.count()) {
      await p.setViewportSize({ width: 1536, height: 1200 });
      await focus.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
      const box = await focus.boundingBox();
      assert(box && box.y >= 0 && box.y + box.height <= 1201);
    }
    await p.mouse.move(0, 0);
    await shot(code.toLowerCase() + '-' + name, p);
    await p.setViewportSize({ width: 1536, height: 900 });
  };
  const read = (path) =>
    p.evaluate(async (path) => {
      const r = await fetch(path);
      if (!r.ok) throw Error(path + ' · HTTP ' + r.status);
      return r.json();
    }, path);
  const state = () => read('/api/state');
  const samples = async () => (await read('/api/ingenieria/datos')).rows;
  const click = async (selector, confirm = false) => {
    if (confirm) p.once('dialog', (d) => d.accept());
    const [r] = await Promise.all([
      p.waitForResponse((r) => r.url() === origin + '/api/action' && r.request().method() === 'POST'),
      p.click(selector),
    ]);
    assert.equal(r.status(), 200, code + ' · ' + selector + ' · HTTP ' + r.status());
  };
  const advance = async (until) => {
    await open('/meridiano#overview', '#elapsed9');
    let t = (await state()).t;
    assert(t < until && (until - t) % 5 === 0);
    while (t < until) {
      await click('[data-act=step][data-id="5"]');
      t += 5;
      const stamp = new Date(t * 1000).toISOString().slice(11, 19);
      await p.waitForFunction(
        (stamp) => document.querySelector('#elapsed9')?.textContent === 'T+' + stamp,
        stamp
      );
    }
    const s = await state();
    assert.equal(s.t, until);
    assert.equal(s.speed, 0);
    return s;
  };
  const record = async (field, text, ref = '') => {
    const form = 'form[data-do=record]';
    await open('/#expediente', form);
    for (const [name, value] of Object.entries({ field, seat: 'controller', owner: 'controller', ref }))
      await p.selectOption(form + ' [name=' + name + ']', value);
    await p.fill(form + ' textarea', text);
    await click(form + ' button');
    await p.locator('#records article').filter({ hasText: text }).waitFor();
    const item = (await state()).course.records.at(-1);
    assert.equal(item.field, field);
    assert.equal(item.ref, ref);
    return item.id;
  };
  const handover = async (text) => {
    const form = 'form[data-form=handover]';
    await open('/meridiano#shift', form);
    await p.fill(form + ' textarea', text);
    await click(form + ' button[type=submit]');
    await p.getByText(text, { exact: true }).first().waitFor();
    const s = await state();
    assert.equal(s.handover.sample, s.last.seq);
    assert.equal(s.handover.next, text);
  };
  const panel = () => open('/#puestos', '#range [data-range=verify]');
  const gap = async (t) => {
    const s = await advance(t);
    assert.equal(s.previous, 'unexpected');
    assert.equal(s.projection.age, t - s.last.t);
    assert(s.projection.age > 15);
    assert.match(await p.innerText('#clockbar'), /Falta TM/);
    assert.equal((await samples()).at(-1).seq, s.last.seq);
    console.log(code, 'Sin recepción desde TM', s.last.seq, 'edad', s.projection.age, 's');
    await capture('hueco');
    return s.last.seq;
  };
  const initial = await state();
  assert.equal(initial.course.profile, 'Essential');
  assert.equal(initial.course.mode, 'Individual');
  assert.equal(initial.t, 0);
  assert.equal(initial.course.markers, undefined);
  let summary;
  if (code === 'CYB-04') {
    const prior = await gap(45);
    const bad = (await advance(55)).last;
    assert(bad.seq > prior + 1);
    assert.equal(bad.quality.TCS_CAM, 'INVALID');
    await panel();
    assert.match(await p.innerText('#range'), /INVALID/);
    await capture('camara');
    await record(
      'Evidencia',
      'Tras TM ' +
        prior +
        ' hay un hueco. En TM ' +
        bad.seq +
        ' vuelve la recepción con TCS_CAM inválido.'
    );
    const good = (await advance(60)).last;
    assert(good.seq > bad.seq);
    assert.equal(good.quality.TCS_CAM, undefined);
    const history = await samples();
    assert.equal(history.at(-2).seq, bad.seq);
    assert.equal(history.at(-2).quality.TCS_CAM, 'INVALID');
    assert.equal(history.at(-1).seq, good.seq);
    summary =
      'Retomar la supervisión con TM ' +
      good.seq +
      '. Conservar el hueco y la calidad inválida en el análisis.';
  } else if (code === 'CYB-09') {
    const shown = (await advance(10)).last;
    const raw = (await samples()).at(-1);
    assert.equal(shown.seq, raw.seq);
    assert.equal(shown.utc, raw.utc);
    assert.equal(shown.quality.EPS_SOC, 'SUSPECT');
    const v = raw.values;
    assert(Math.abs(v.EPS_SOC - (100 * v.EPS_WH) / v.EPS_CAPACITY) < 0.001);
    assert(Math.abs(shown.values.EPS_SOC - v.EPS_SOC * 0.85) < 0.00001);
    console.log(code, 'TM', raw.seq, 'SOC del puesto y de ingeniería', shown.values.EPS_SOC, v.EPS_SOC);
    await panel();
    await click('[data-range=inspect]');
    await p.waitForSelector('[data-range=repair]');
    assert.match(await p.innerText('#range'), /0,85/);
    await capture('calibracion');
    await record(
      'Evidencia',
      'TM ' +
        raw.seq +
        ' · Carga indicada ' +
        shown.values.EPS_SOC +
        ' %. Energía y capacidad respaldan ' +
        v.EPS_SOC +
        ' % en Ingeniería.'
    );
    await record(
      'Decisión',
      'Restituir la ganancia de referencia del puesto antes de planificar. Esperar una nueva trama.'
    );
    await panel();
    await click('[data-range=repair]', true);
    await p.waitForSelector('[data-range=repair]', { state: 'detached' });
    const renewed = (await advance(15)).last;
    const rows = await samples();
    assert.deepEqual(rows.at(-2), raw);
    assert(renewed.seq > raw.seq);
    assert.equal(renewed.quality.EPS_SOC, undefined);
    assert.deepEqual(renewed.values, rows.at(-1).values);
    summary =
      'EPS_SOC coincide con Ingeniería en TM ' + renewed.seq + '. La muestra anterior sigue intacta.';
  } else {
    await handover('Recibimos telemetría en contacto. Confirmar continuidad antes de intervenir.');
    const prior = await gap(40);
    const id = await record(
      'Pendiente',
      'Control comprobará cobertura y secuencia posterior a TM ' + prior + ' antes del relevo.'
    );
    const next = (await advance(50)).last;
    assert(next.seq > prior + 1);
    await record(
      'Cierre',
      'Contacto y recepción restablecidos en TM ' + next.seq + '. Se concilia el pendiente de Control.',
      id
    );
    assert.equal((await state()).course.records.find((r) => r.id === id).resolved, true);
    await capture('expediente');
    summary =
      'Guardia conciliada en TM ' + next.seq + '. Control confirmó recepción y cerró ' + id + '.';
    await handover(summary);
    await capture('relevo');
  }
  await panel();
  await click('[data-range=verify]');
  await p.locator('#range').getByText('Comprobación técnica', { exact: true }).waitFor();
  const checked = await state();
  assert.equal(checked.course.range.status['Comprobación técnica'], 'TM ' + checked.last.seq);
  assert.deepEqual(checked.course.range.actions, []);
  await capture('verificado');
  await open('/#revision', 'form[data-do=deliver]');
  await p.fill('form[data-do=deliver] textarea', summary);
  await click('form[data-do=deliver] button', true);
  await p.waitForSelector('a[href="/api/handover"]');
  const close = await state();
  assert.equal(close.closed, true);
  assert.equal(close.course.code, code);
  assert.deepEqual(close.course.outcome.pending, []);
  assert.deepEqual(close.handover.records, close.course.records);
  assert.equal(close.handover.next, summary);
  const expected = [
    ...close.course.schedule.map((x) => x.at),
    ...close.course.markers.map((x) => x.t),
    ...close.course.records.map((x) => x.t),
  ].sort((a, b) => a - b);
  const shown = await p.locator('h3:has-text("Secuencia del ejercicio") + ol li').allTextContents();
  assert.deepEqual(
    shown.map((text) => Number(/^T\+(\d+) · /.exec(text)?.[1])),
    expected
  );
  await capture('entrega');
  await p.waitForSelector('#leave:visible');
  await fit(p);
  console.log(
    code,
    'Entregado en TM',
    checked.last.seq,
    'registros',
    close.course.records.length,
    Date.now() - begin,
    'ms'
  );
};
