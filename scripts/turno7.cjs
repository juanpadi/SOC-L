'use strict';
// Un único navegador, cinco contextos y una misión. Python sincroniza las intervenciones externas.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { chromium } = require('playwright');
const { login } = require('./sso.cjs');
const yamcs = require('../integraciones/yamcs/avanzado/ensayo.cjs');
const base = 'http://127.0.0.10:8766';
const customer = 'http://127.0.0.9:18090';
const origins = [base, customer, 'http://127.0.0.5:18082'];
const [id, ...names] = process.argv.slice(2);
assert.match(id, /^[a-f0-9]{16}$/);
assert.equal(names.length, 5);
const dest = path.resolve('.local/etapa7/aceptacion', id);
assert.equal(
  require('node:path').parse(dest).root.toLowerCase(),
  require('node:path').parse(__dirname).root.toLowerCase()
);
assert.equal(fs.realpathSync.native(dest), dest);
const input = require('node:readline').createInterface({ input: process.stdin })[Symbol.asyncIterator]();
let browser, op, dir, teacher, observer, analyst, page, ya, mct;
const err = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const done = (phase, observation) => console.log(JSON.stringify({ phase, observation }));
async function next(phase) {
  assert.equal((await input.next()).value, phase);
}
async function poll(read, condition, why, limit = 40000) {
  const end = Date.now() + limit;
  while (Date.now() < end) {
    const v = await read();
    if (condition(v)) return v;
    await sleep(350);
  }
  throw Error('No se confirmó ' + why);
}
async function read(ctx = op, route = '/api/state') {
  const r = await ctx.request.get(base + route, { timeout: 45000 });
  assert.equal(r.status(), 200, route + ' ' + r.status());
  return r.json();
}
async function act(ctx, action, data = {}, expected = 200) {
  const s = await read(ctx);
  const r = await ctx.request.post(base + '/api/action', {
    data: { action, revision: s.revision, ...data },
    headers: { Origin: base, 'X-CSRF': s.csrf },
    timeout: 60000,
  });
  const reply = await r.json();
  assert.equal(r.status(), expected, action + ' ' + (reply.error || ''));
  return read(ctx);
}
const step = (seconds) => act(op, 'step', { seconds });
const inject = (fault, at) => act(teacher, 'inject', { fault, at });
const settle = () =>
  poll(
    () => read(),
    (s) => s.centro.services.yamcs.connected && s.centro.yamcs.packets === s.total,
    'archivo vivo de Yamcs'
  );
async function enter(user) {
  const ctx = await browser.newContext({
    viewport: { width: 1500, height: 960 },
    serviceWorkers: 'block',
    locale: 'es-AR',
  });
  ctx.setDefaultTimeout(24000);
  await ctx.route('**/*', (route) =>
    origins.includes(new URL(route.request().url()).origin) ? route.continue() : route.abort()
  );
  const p = await ctx.newPage();
  p.on('pageerror', (e) => err.push(e.name));
  await p.goto(base);
  await p.click('#sso');
  await login(p, user, true);
  await p.waitForURL((url) => url.origin === base && url.pathname === '/', { timeout: 25000 });
  await p.waitForFunction(
    () =>
      document.querySelector('#cadena tr[data-service=receiver]') ||
      document.querySelector('#loginmsg')?.innerText
  );
  if (!(await p.locator('#cadena tr[data-service=receiver]').isVisible()))
    throw Error('Inicio de puesto: ' + (await p.innerText('#loginmsg')).slice(0, 130));
  const s = await read(ctx);
  assert(s.validation && s.centro.validation && s.centro.ground.validacion);
  return ctx;
}
async function shot(p, name) {
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: path.join(dest, name + '.png'), fullPage: true, animations: 'disabled' });
}
async function packets() {
  const r = await yamcs.consultar(ya, '/api/archive/austral/packets?order=desc&limit=500');
  return r.packet || r.packets || [];
}
async function archive(n) {
  return poll(packets, (rows) => rows.length === n, 'cantidad de paquetes ' + n);
}
async function verifyTelemetry(row) {
  const reference = {
    seq: row.seq,
    utc: row.utc,
    received: row.received,
    wall: row.wall,
    ...row.values,
  };
  assert.equal(Object.keys(row.values).length, 138);
  for (const key of Object.keys(row.values)) reference['Q_' + key] = row.quality[key] || 'GOOD';
  const decoded = await poll(
    () => yamcs.parametros(ya, Object.keys(reference)),
    (v) => v.seq === row.seq,
    'trama a comparar'
  );
  assert.deepEqual(decoded, reference);
  return Object.keys(decoded).length;
}
async function native(code, args = {}) {
  const before = (await read()).commands.length;
  assert.equal(new URL(ya.url()).origin, customer);
  assert(['SYS_QUERY', 'TCS_ISOLATE', 'SYS_MODE'].includes(code));
  assert.deepEqual(
    args,
    code === 'SYS_QUERY' ? {} : code === 'TCS_ISOLATE' ? { heater: 'BAT' } : { mode: 'NOMINAL' }
  );
  // Se usa el asistente que entrega Yamcs. No repetir una emisión si se pierde la respuesta.
  await ya.goto(customer + '/commanding/send/Austral6/' + code + '?c=austral__realtime');
  try {
    await ya.waitForSelector('app-command-form', { state: 'attached' });
    await ya.getByText(code, { exact: false }).first().waitFor({ state: 'visible' });
    for (const value of Object.values(args)) {
      await ya.locator('app-command-form app-enumeration-argument ya-select').click();
      await ya.getByText(value, { exact: true }).click();
      await ya
        .locator('app-command-form app-enumeration-argument ya-select')
        .filter({ hasText: value })
        .waitFor({ state: 'visible' });
      await ya.locator('.cdk-overlay-pane [role=menu]').waitFor({ state: 'hidden' });
    }
    const arm = ya.locator('ya-slide-toggle').filter({ hasText: 'Arm' });
    if (await arm.isVisible()) await arm.click();
    const button = ya.locator('ya-button[icon=send] button:enabled');
    await button.waitFor({ state: 'visible' });
    await shot(ya, 'enviar-' + code);
    if (code === 'TCS_ISOLATE') {
      await ya.screenshot({
        path: path.join(dest, 'asistente.png'),
        clip: { x: 0, y: 50, width: 914, height: 463 },
        animations: 'disabled',
      });
    }
    const target =
      customer + '/api/processors/austral/realtime/commands/' + encodeURIComponent('/Austral6/' + code);
    const [response] = await Promise.all([
      ya.waitForResponse((r) => r.request().method() === 'POST' && r.url().split('?')[0] === target),
      button.click(),
    ]);
    assert(response.ok(), 'Yamcs rechazó la solicitud visual ' + code);
    await ya.waitForURL((u) => u.origin === customer && u.pathname.includes('/-/report/'));
    await ya.waitForSelector('app-command-report, app-command-arguments, ya-form-content', {
      state: 'attached',
    });
  } catch (error) {
    await shot(ya, 'diagnostico-' + code);
    throw error;
  }
  const s = await poll(
    () => read(),
    (s) => s.commands.length > before,
    'solicitud nativa ' + code
  );
  const last = s.commands.at(-1);
  assert.equal(last.source, 'Yamcs');
  assert.equal(last.code, code);
  return last;
}
async function tc(code, args) {
  const s = await act(op, 'order', { items: [{ code, args }] });
  await act(op, 'release', { id: s.commands.at(-1).id });
  const end = await step(5);
  assert.equal(end.commands.at(-1).status, 'VERIFICADO');
}
async function releasePair(name, at, dl) {
  const s = await act(op, 'plan', {
    items: [
      { code: 'PAY_ACQUIRE', args: { id: name, priority: 2 }, at },
      { code: 'PAY_DOWNLINK', args: { id: name }, at: dl, station: 'COR' },
    ],
  });
  for (const c of s.commands.slice(-2)) await act(op, 'release', { id: c.id });
}
async function main() {
  browser = await chromium.launch({ headless: true });
  try {
    // Contextos aislados, incluso al completar el primer ingreso con TOTP.
    const users = [];
    for (const name of names) {
      users.push(await enter(name));
      console.error('Puesto abierto', users.length);
    }
    [op, dir, teacher, observer, analyst] = users;
    page = op.pages()[0];
    await act(observer, 'step', { seconds: 5 }, 403);
    await act(teacher, 'order', { items: [] }, 403);
    await act(op, 'inject', { fault: 'GAP', at: 5 }, 403);
    await act(analyst, 'import', { case: 'D' }, 403);
    ya = await op.newPage();
    const permissions = await yamcs.abrir(ya);
    assert(permissions.includes('Emisor'));
    const opening = await settle();
    assert.equal(opening.total, 1);
    const planLists = await yamcs.consultar(ya, '/api/parameter-lists/austral/lists');
    assert(planLists.lists.length >= 10);
    await archive(1);
    await shot(page, 'apertura');
    await shot(ya, 'yamcs');
    done('apertura', {
      run: opening.run,
      tm: opening.last.seq,
      permissions,
      compared: await verifyTelemetry(opening.last),
      links: opening.centro.services.receiver.status,
    });
    await next('A');
    await page.reload();
    await page.waitForSelector('#nav button');
    await page.locator('[data-act="go"][data-id="planning"]').first().click();
    await page.selectOption('select[name=kind]', 'PAIR');
    await page.fill('input[name=id]', 'AUSTRAL');
    const [planned] = await Promise.all([
      page.waitForResponse((r) => r.url() === base + '/api/action'),
      page.click('form[data-form=plan] button[type=submit]'),
    ]);
    if (!planned.ok()) throw Error('Plan rechazado ' + (await planned.json()).error);
    await page.waitForFunction(
      () => document.querySelector('[data-act=release]') || !document.querySelector('#notice').hidden
    );
    if (!(await page.locator('[data-act=release]').count()))
      throw Error('Plan sin liberar: ' + (await page.innerText('#notice')));
    await shot(page, 'plan');
    for (const key of ['C0001', 'C0002']) {
      const selector = '[data-act="release"][data-id="' + key + '"]';
      await page.click(selector);
      await page.waitForSelector(selector, { state: 'detached' });
    }
    const busy = await step(10);
    assert.equal(busy.last.values.PAY_STATE, 'IMAGING');
    const middle = await step(30);
    assert.equal(middle.products[0].status, 'STORED');
    assert.equal(middle.last.values.OBC_FREE, opening.last.values.OBC_FREE - 48);
    assert(busy.last.values.EPS_LOAD > middle.last.values.EPS_LOAD);
    const s = await step(40);
    assert.equal(s.products[0].status, 'DELIVERED');
    const response = await op.request.get(base + '/api/product/AUSTRAL');
    const hash = crypto
      .createHash('sha256')
      .update(await response.body())
      .digest('hex');
    assert.equal(hash, s.products[0].digest);
    await settle();
    await archive(s.total);
    done('A', {
      total: s.total,
      sha256: hash,
      watts: [busy.last.values.EPS_LOAD, middle.last.values.EPS_LOAD],
      free: middle.last.values.OBC_FREE,
    });
    await next('E');
    await releasePair('ANDES', 85, 140);
    await inject('GS_COR', 120);
    const loss = await step(40);
    assert(loss.now.sites[0].failed);
    await act(op, 'cancel', { id: 'C0004', reason: 'COR fuera de servicio.' });
    await act(op, 'station', {
      name: 'USH',
      operation: 'select',
      reason: 'Reservar la segunda oportunidad.',
    });
    await act(op, 'plan', {
      items: [{ code: 'PAY_DOWNLINK', args: { id: 'ANDES' }, station: 'USH', at: 5240 }],
    });
    await act(op, 'release', { id: 'C0005' });
    const los = await step(500);
    assert.equal(los.previous, 'los');
    assert.equal(los.incidents.length, 0);
    assert.equal(los.centro.services.receiver.status, 'LOS previsto');
    const us = await step(4650);
    assert.equal(us.last.station, 'USH');
    assert.equal(us.products[1].status, 'DELIVERED');
    await settle();
    done('E', {
      contacto: us.last.station,
      tm: us.last.seq,
      t: us.t,
      entrega: us.products[1].status,
      los: los.centro.services.receiver.status,
    });
    await next('B');
    const query = await native('SYS_QUERY');
    assert.equal(query.status, 'EJECUTADO');
    const confirmed = await step(5);
    assert.equal(confirmed.commands.at(-1).status, 'VERIFICADO');
    await inject('HEATER_STUCK', 5280);
    const hot = await step(75);
    assert(!JSON.stringify(hot).includes('HEATER_STUCK') && !hot.tasks);
    assert(hot.alarms.TCS_HOT.active);
    await settle();
    const peak = await poll(
      () => yamcs.parametros(ya, ['TCS_BAT_A', 'seq']),
      (v) => v.seq === hot.last.seq,
      'temperatura en Yamcs'
    );
    assert(Math.abs(peak.TCS_BAT_A - hot.last.values.TCS_BAT_A) < 1e-4);
    const alerts = await yamcs.consultar(ya, '/api/processors/austral/realtime/alarms');
    assert(JSON.stringify(alerts).includes('TCS_BAT_A'));
    mct = await op.newPage();
    await mct.goto(base + '/mct6?grupo=TCS');
    await mct.waitForSelector('.c-plot canvas');
    const bounds = await mct.evaluate(() => window.openmct.time.getBounds());
    assert(bounds.start <= hot.last.utc && bounds.end >= hot.last.utc);
    await shot(mct, 'temperatura');
    await page.locator('[data-act=go][data-id=procedures]').first().click();
    await page.locator('[data-act=procedure][data-id="FL-02"]').first().click();
    await page.waitForSelector('form[data-form=procedure]');
    const proc = (text) => act(op, 'procedure', { key: 'FL-02', text, status: 'PASO' });
    await act(op, 'incident', {
      domain: 'MISIÓN',
      text: 'Temperatura y consumo en ascenso.',
      ref: 'TCS_HOT',
    });
    const follow = (status, text, ref) => act(op, 'follow', { id: 'I001', status, text, ref });
    await proc('Contrastar sondas, corriente y demanda.');
    await proc('Sin demanda, contrastar alimentación.');
    await follow('DIAGNÓSTICO', 'Consumo incompatible con la solicitud de calefacción.');
    const heating = hot.last.values;
    assert(!heating.TCS_BAT_CMD && heating.TCS_BAT_ON && heating.EPS_W_BAT === 38);
    await mct.click('#leer9');
    assert.match(await mct.innerText('#lecturas9 tbody'), /EPS_W_BAT/);
    await shot(mct, 'comparacion-termica');
    await mct.keyboard.press('Escape');
    const isolation = await native('TCS_ISOLATE', { heater: 'BAT' });
    assert.equal(isolation.status, 'EJECUTADO');
    const afterIsolation = (await step(5)).commands.at(-1);
    assert.deepEqual(
      afterIsolation.history.slice(-5).map((x) => x.status),
      ['TRANSMITIDO', 'RECIBIDO', 'ACEPTADO', 'EJECUTADO', 'VERIFICADO']
    );
    assert(afterIsolation.sample_after > afterIsolation.sample_before);
    await follow('INTERVENCIÓN', 'Aislamiento comprobado.', 'C0007');
    await proc('La alimentación quedó aislada.');
    await tc('FDIR_ACK', { alarm: 'TCS_HOT' });
    await step(90);
    await proc('La tendencia de temperatura descendió.');
    await act(op, 'procedure', { key: 'FL-02', status: 'CERRADO', text: 'Margen comprobado.' });
    const critical = await native('SYS_MODE', { mode: 'NOMINAL' });
    assert.equal(critical.status, 'SOLICITADO');
    await act(op, 'release', { id: critical.id }, 409);
    await act(op, 'approve', { id: critical.id, reason: 'No corresponde.' }, 403);
    await act(dir, 'approve', { id: critical.id, reason: 'Temperatura segura y estable.' });
    await act(op, 'release', { id: critical.id });
    const normal = await step(5);
    assert.equal(normal.commands.at(-1).status, 'VERIFICADO');
    assert(normal.last.values.OBC_MODE === 'NOMINAL' && normal.last.values.TCS_BAT_ISO);
    await follow('VERIFICACIÓN', 'Modo nominal y degradación conocida.', critical.id);
    await follow('CERRADO', 'Conservar aislamiento al entregar la guardia.');
    await settle();
    const history = await poll(
      () => yamcs.consultar(ya, '/api/archive/austral/commands?limit=100'),
      (r) =>
        JSON.stringify(r).includes('Verifier_Verificado') &&
        (JSON.stringify(r).includes(critical.id) || JSON.stringify(r).includes(critical.native)),
      'historial de verificación'
    );
    assert(JSON.stringify(history).includes('SYS_QUERY'));
    const actual = normal.last.values;
    assert(
      actual.TCS_BAT_A < heating.TCS_BAT_A &&
        !actual.TCS_BAT_ON &&
        actual.EPS_W_BAT === 0 &&
        actual.EPS_NET > heating.EPS_NET
    );
    const match = history.commands
      .map((cmd) => Object.fromEntries(cmd.attr.map((a) => [a.name, a.value.stringValue])))
      .find((r) => r.SolicitudSOCL === isolation.native);
    assert(match);
    for (const stage of ['Transmitido', 'Recibido', 'Aceptado', 'Ejecutado', 'Verificado'])
      assert.equal(match['Verifier_' + stage + '_Status'], 'OK', stage);
    assert.equal(match.CommandComplete_Status, 'OK');
    await shot(ya, 'informe-modo');
    await ya.screenshot({
      path: path.join(dest, 'confirmacion.png'),
      clip: { x: 0, y: 50, width: 1150, height: 787 },
      animations: 'disabled',
    });
    await mct.reload();
    await mct.waitForSelector('.c-plot canvas');
    await mct.click('#leer9');
    await mct.selectOption('#muestra9', String(hot.last.seq));
    await mct.selectOption('#grupo9', 'Cruce');
    const cells = (key) =>
      mct.locator('#lecturas9 tbody tr').filter({ hasText: key }).locator('td').allTextContents();
    const power = await cells('EPS_W_BAT');
    const temperature = await cells('TCS_BAT_A');
    assert.deepEqual([power[1], power[3], power[5]], ['38', '0', 'W']);
    assert.equal(+temperature[1].replace(',', '.'), heating.TCS_BAT_A);
    assert.equal(+temperature[3].replace(',', '.'), actual.TCS_BAT_A);
    await shot(mct, 'recuperacion-mct');
    await mct.keyboard.press('Escape');
    await page.locator('[data-act=go][data-id=overview]').first().click();
    await page.waitForSelector('#tendencia svg');
    const latest = page.locator('.meridian .row-bottom');
    await latest
      .getByText('Puesto · #' + normal.last.seq, { exact: false })
      .waitFor({ state: 'visible' });
    const channel = await latest
      .locator('tr')
      .filter({ hasText: 'TCS_BAT_A' })
      .locator('td')
      .allTextContents();
    assert(Math.abs(+channel[2].replace(',', '.') - actual.TCS_BAT_A) < 0.0051);
    assert.equal(channel[4], 'GOOD');
    await shot(page, 'recuperacion-puesto');
    done('B', {
      visual: ['SYS_QUERY', 'TCS_ISOLATE', 'SYS_MODE', 'Open MCT', 'Meridiano'],
      isolation: {
        native: isolation.native,
        completion: match.CommandComplete_Status,
        watts: [heating.EPS_W_BAT, actual.EPS_W_BAT],
        net: [heating.EPS_NET, actual.EPS_NET],
        phases: afterIsolation.history.map((x) => x.status),
      },
      peak,
      compared: await verifyTelemetry(normal.last),
      after: normal.last.values.TCS_BAT_A,
      tm: normal.last.seq,
      bounds,
      mode: normal.last.values.OBC_MODE,
      procedure: normal.procedures['FL-02'].status,
      critical: critical.history[0].status,
      correlation: normal.commands.at(-1).native,
    });
    await page.goto(base + '/#apertura');
    await page.reload();
    let previous;
    for (const phase of ['sano', 'caido', 'recuperado', 'revocado']) {
      await next(phase);
      if (phase === 'revocado') {
        const state = await poll(
          () => read(analyst),
          (r) => r.centro.ground.identidad.sessions === 0 && r.centro.ground.identidad.enabled === false,
          'revocación efectiva'
        );
        assert(state.centro.ground.wazuh.alerts.some((x) => String(x.rule) === '110725'));
        done(phase, { sessions: 0, enabled: false, rule: '110725' });
        continue;
      }
      await step(phase === 'caido' ? 25 : 5);
      const snap = await settle();
      const ground = snap.centro.ground;
      const set = await archive(snap.total);
      const last = await yamcs.parametros(ya, ['seq']);
      assert.equal(last.seq, snap.last.seq);
      const down = Number(phase === 'caido');
      const gnd = await poll(
        () => yamcs.parametros(ya, ['GND_AGE_MS', 'GND_SERVICE', 'GND_LOSS', 'GND_STALE']),
        (v) =>
          v.GND_AGE_MS === down * 25000 &&
          v.GND_SERVICE === 1 - down &&
          v.GND_LOSS === down &&
          v.GND_STALE === down,
        'calidad de enlace en Yamcs'
      );
      if (phase === 'caido') {
        assert.equal(previous.seq, snap.last.seq);
        assert.equal(previous.count, set.length);
        assert.equal(snap.centro.age, 25);
        assert(!snap.centro.services.receiver.available && ground.zabbix.problem);
        await mct.waitForFunction(() => document.body.innerText.includes('25 s'), null, {
          timeout: 14000,
        });
        await page.waitForFunction(
          () =>
            document.querySelector('#pulse7')?.innerText.includes('25 s') &&
            document
              .querySelector('#cadena tr[data-service=zabbix]')
              ?.innerText.includes('Problema activo')
        );
        await shot(page, 'corte');
        await shot(mct, 'edad');
      } else {
        assert.equal(snap.centro.age, 0);
        assert(snap.centro.services.receiver.available && !ground.zabbix.problem);
        if (previous) assert.equal(snap.last.seq, previous.seq + 6);
      }
      previous = { seq: snap.last.seq, count: set.length };
      done(phase, {
        ...previous,
        gnd,
        edad: snap.centro.age,
        value: ground.zabbix.value,
        estado: snap.centro.services.receiver.status,
      });
    }
    await next('F');
    await inject('DUP', 5495);
    await inject('DELAY', 5500);
    await inject('CRC', 5505);
    await step(30);
    const tested = await settle();
    const q = await read(op, '/api/ingenieria/estado');
    assert(q.late === 1 && q.out_of_order === 1 && q.duplicates === 1);
    assert.equal(tested.centro.delivery.corrupted, 1);
    const records = await archive(tested.total);
    const counts = new Map();
    for (const r of records) counts.set(r.generationTime, (counts.get(r.generationTime) || 0) + 1);
    assert([...counts.values()].includes(2));
    const span = await read(
      op,
      '/api/ingenieria/intervalo?start=' + hot.last.utc + '&end=' + normal.last.utc + '&run=' + hot.run
    );
    assert(span.rows.length >= 2);
    const health = await poll(
      () => yamcs.parametros(ya, ['GND_DUPLICATES', 'GND_LATE', 'GND_GAPS', 'GND_ORDER']),
      (v) => v.GND_DUPLICATES === 1 && v.GND_LATE === 1 && v.GND_ORDER === 1,
      'calidad de archivo en Yamcs'
    );
    done('F', {
      health,
      recepciones: records.length,
      rechazos: 1,
      demora: q.late,
      fuera: q.out_of_order,
      duplicadas: q.duplicates,
      huecos: q.missing,
    });
    await next('G');
    await yamcs.abrir(ya);
    const restored = await archive(tested.total);
    assert.deepEqual(
      restored.map((r) => r.generationTime).sort(),
      records.map((r) => r.generationTime).sort()
    );
    await step(5);
    const recovered = await settle();
    assert.equal(recovered.run, tested.run);
    await archive(tested.total + 1);
    done('G', { restored: restored.length, recepciones: recovered.total, tm: recovered.last.seq });
    await next('H');
    const revoked = await analyst.request.get(base + '/api/state');
    assert.equal(revoked.status(), 401);
    await act(op, 'incident', {
      domain: 'TÉCNICO',
      text: 'Pérdida de recepción durante la guardia. Servicio ya recuperado.',
    });
    await act(op, 'handover', {
      text: 'Mantener el aislamiento del calefactor y la restricción de Córdoba. Revisar la continuidad de recepción.',
    });
    const report = await read(op, '/api/handover');
    assert.equal(report.run, opening.run);
    assert(
      report.cases.length === 1 &&
        report.products.length === 2 &&
        report.restrictions.includes('COR indisponible')
    );
    await page.goto(base + '/#shift');
    await page.reload();
    await page.waitForSelector('#main h1');
    await shot(page, 'relevo');
    await act(teacher, 'finish', { reason: 'Turno integral cerrado.' });
    await act(teacher, 'grade', {
      diagnosis: 4,
      decision: 4,
      verification: 4,
      text: 'Rúbrica sintética de validación.',
    });
    assert.deepEqual(err, []);
    done('H', {
      run: report.run,
      tm: report.sample,
      revocacion_analisis: revoked.status(),
      pendientes: report.cases.length,
      restricciones: report.restrictions,
      productos: report.products.length,
    });
  } finally {
    await browser.close();
    await input.return();
    process.stdin.destroy();
  }
}
main().catch((error) => {
  console.error(
    String(error.message).slice(0, 300),
    error.stack
      ?.split('\n')
      .filter((s) => s.includes('turno7.cjs'))
      .slice(-3)
  );
  process.exitCode = 1;
});
