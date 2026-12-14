'use strict';
// Sólo contra la copia iniciada por tests.aceptacion9_forense.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium } = require('playwright');
const { login } = require('../scripts/sso.cjs');
const yamcs = require('../integraciones/yamcs/avanzado/ensayo.cjs');
const [lot, scenario, mode, ...users] = process.argv.slice(2);
assert.match(lot, /^[0-9a-f]{16}$/);
assert.match(scenario, /^CYB-0[1235678]$/);
const out = path.resolve(__dirname, '../.local/etapa9/forense', lot, scenario);
assert.match(out, /^[A-Z]:\\/i);
assert.equal(
  path.parse(out).root.toUpperCase(),
  path.parse(fs.realpathSync.native(__dirname)).root.toUpperCase()
);
assert.equal(fs.realpathSync.native(out), out);
const file = (name) => path.join(out, name);
const film =
  process.env.SOCL_GUIA_FORENSE === '1' && mode === 'panel' && scenario === 'CYB-01'
    ? require('./guia9_forense.cjs')(out)
    : null;
const base = 'http://127.0.0.10:8766';
const yOrigin = 'http://127.0.0.9:18090';
const zOrigin = 'http://127.0.0.43:18083';
const wOrigin = 'http://127.0.0.44:18444';
const origins = [base, 'http://127.0.0.5:18082', zOrigin, wOrigin, yOrigin];
const live = '/srv/estacion/presentacion.txt',
  saved = '/evidencia/presentacion.txt',
  ref = '/referencia/presentacion.txt';
const preserve = 'cp ' + live + ' ' + saved,
  restore = 'cp ' + ref + ' ' + live;
const report = { scenario };
function stage(text) {
  console.log(scenario, text);
}
async function get(p, route = '/api/state') {
  const response = await p.context().request.get(base + route, { timeout: 65000 });
  assert.equal(response.status(), 200, route);
  return response.json();
}
async function until(page, condition, timeout = 40000) {
  const limit = Date.now() + timeout;
  do {
    const state = await get(page);
    if (condition(state)) return state;
    await page.waitForTimeout(650);
  } while (Date.now() < limit);
  throw Error('Condición no confirmada');
}
async function action(p, action, data, expected = 200) {
  const s = await get(p);
  const response = await p.context().request.post(base + '/api/action', {
    headers: { Origin: base, 'X-CSRF': s.csrf },
    data: { action, revision: s.revision, ...data },
    timeout: 65000,
  });
  assert.equal(response.status(), expected, action + ' HTTP ' + response.status());
  return get(p);
}
async function signIn(browser, name) {
  const ctx = await browser.newContext({
    viewport: { width: 1600, height: 1000 },
    serviceWorkers: 'block',
  });
  await ctx.route('**/*', (r) =>
    origins.includes(new URL(r.request().url()).origin) ? r.continue() : r.abort()
  );
  const p = await ctx.newPage();
  await p.goto(base);
  await p.click('a[href="/auth/login"]');
  await login(p, name, true);
  await p.waitForSelector('nav a[href="#consola"]', { timeout: 35000 });
  assert((await get(p, '/api/permisos')).recent);
  return p;
}
async function snap(p, key) {
  if (film) return;
  await p.screenshot({
    path: file(key + '.png'),
    fullPage: true,
    mask: [
      p.locator('#user'),
      p.locator('#who'),
      p.getByText(/ensayo-[a-z0-9-]+/i),
      p.locator('#notice').filter({ hasText: 'ensayo-' }),
    ],
    maskColor: '#313B44',
  });
}
async function go(p, key) {
  await p.goto(base + '/#' + key);
  await p.reload();
  await p.waitForSelector('nav a[aria-current="page"][href="#' + key + '"]');
}
async function submit(p, selector, confirm = false) {
  if (confirm) p.once('dialog', (d) => d.accept());
  const wait = p.waitForResponse(
    (r) => r.request().method() === 'POST' && r.url() === base + '/api/action',
    { timeout: 65000 }
  );
  await p.click(selector);
  const res = await wait;
  assert.equal(res.status(), 200, selector + ' HTTP ' + res.status());
  await p.waitForFunction(
    () =>
      !document.querySelector('main[aria-busy=true]') &&
      /registrada en el libro|^L\d+ · /.test(document.querySelector('#notice').textContent)
  );
  return get(p);
}
async function command(p, text, code = 0, edit = null) {
  if (!(await p.locator('#terminal').isVisible())) await go(p, 'consola');
  const change = (await get(p)).course.range.terminal.changes.includes(text);
  if (film?.active(p)) await film.input(p, '#terminal input[name=command]', text);
  else await p.fill('#terminal input[name=command]', text);
  if (edit) {
    await p.click('#terminal summary');
    await p.fill('#terminal input[name=line]', String(edit[0]));
    await p.fill('#terminal input[name=text]', edit[1]);
  }
  const s = await submit(p, '#terminal button', change);
  const row = s.course.range.terminal.receipt;
  assert.equal(row.command, text);
  assert.equal(row.by, s.actor);
  assert.equal(row.code, code);
  assert.equal(row.ok, code === 0 || text.startsWith('diff '));
  await p.locator('#receipt').getByText(row.id, { exact: true }).waitFor();
  assert((await p.innerText('#receipt')).includes(row.status));
  return row;
}
async function record(p, field, text, proof = '', ref = '', owner = 'ground') {
  await go(p, 'expediente');
  if (film) {
    await film.open(p);
    if (field === 'Escalamiento') {
      assert.equal(report.antes.seq, 21);
      assert.equal(Math.round(report.antes.yamcs), 49);
      assert.equal(Math.round(report.antes.meridiano), 22);
      await film.say(
        7900,
        'En la trama veintiuno se recibieron casi cuarenta y nueve grados. El puesto mostraba apenas veintidós.'
      );
    }
    await film.say(
      6100,
      {
        Escalamiento: 'En el expediente, elegí Escalamiento. Adjuntá el recibo de la copia.',
        Acuse: 'Ahora responde Ingeniería terrestre desde otra cuenta. Vinculá el acuse al pedido.',
        Cierre: 'Cerrá la intervención terrestre. Adjuntá el recibo de restitución.',
      }[field]
    );
  }
  for (const [key, value] of Object.entries({ owner, field, proof, ref })) {
    await p.selectOption('form[data-do=record] [name=' + key + ']', value);
    if (film) await p.waitForTimeout(260);
  }
  if (film) await film.input(p, 'form[data-do=record] textarea', text);
  else await p.fill('form[data-do=record] textarea', text);
  const state = await submit(p, 'form[data-do=record] button');
  assert.equal(state.course.records.at(-1).field, field);
  if (film) {
    await p.mouse.wheel(0, -720);
    await film.say(
      5600,
      {
        Escalamiento: 'Pedí una acción concreta y dejá constancia de la muestra afectada.',
        Acuse: 'El pedido ya tiene acuse. Todavía falta comprobar la recuperación.',
        Cierre: 'La alarma térmica sigue activa. Corregir el puesto no enfría la batería.',
      }[field]
    );
    await film.close();
  }
  return state.course.records.at(-1);
}
async function dashboard(p, key, expected = 1) {
  stage('Abriendo ' + key);
  await until(p, (s) => s.centro.ground.interfaces[key], 240000);
  await go(p, 'puestos');
  const open = p.context().waitForEvent('page');
  await p.click('#all [data-panel=' + key + ']');
  const tab = await open;
  const item = key === 'zabbix' ? /Ground Segment Operations · SOCL/ : /presentacion\.txt/;
  await tab.getByText(item).last().waitFor({ timeout: 60000 });
  assert.equal(new URL(tab.url()).origin, key === 'zabbix' ? zOrigin : wOrigin);
  if (key === 'zabbix')
    await tab.waitForFunction(
      () => (document.body.innerText.match(/\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}/g) || []).length >= 12
    );
  await tab.evaluate(() => document.fonts.ready);
  await tab.waitForTimeout(680);
  if (!film) await tab.screenshot({ path: file(key + (expected === 1 ? '' : '-despues') + '.png') });
  if (key === 'wazuh') {
    assert.equal(new URL(tab.url()).origin, wOrigin);
    const denied = [];
    tab.on('response', (r) => {
      if ([401, 403].includes(r.status())) denied.push(r.status());
    });
    const events = {};
    for (const [route, title, heading, name] of [
      ['threat-hunting', 'Threat Hunting', 'Top 10 Alert level evolution', 'amenazas'],
      ['file-integrity-monitoring', 'File Integrity Monitoring', 'Alerts by action over time', 'fim'],
    ]) {
      stage(title + ' Events · ' + expected);
      await tab.goto(wOrigin + '/app/' + route);
      await tab.waitForFunction(
        (items) => items.every((q) => document.body.innerText.includes(q)),
        [title, heading, 'terminal-aula'],
        { timeout: 50000 }
      );
      await tab.getByText('Events', { exact: true }).first().click();
      await tab.waitForFunction(
        (count) => {
          const t = document.body.innerText;
          return (
            t.includes('terminal-aula') &&
            t.includes('550') &&
            (t.match(/Integrity checksum changed\./g) || []).length >= count
          );
        },
        expected,
        { timeout: 46000 }
      );
      await tab.waitForTimeout(850);
      const body = await tab.locator('body').innerText();
      assert(!/Error fetching|Unauthorized|No permissions for|Acceso denegado/i.test(body));
      events[name] = (body.match(/Integrity checksum changed\./g) || []).length;
      assert.equal(events[name], expected);
      await snap(tab, name + '-' + expected);
    }
    assert.deepEqual(denied, []);
    report['eventos' + expected] = events;
  }
  await tab.close();
  report[key] = true;
}
async function contrast(p, state, value, seq, phase) {
  stage('Meridiano, MCT y archivo Yamcs · ' + phase);
  const index = state.last.seq;
  await until(p, (s) => s.centro.services.yamcs.connected);
  const consolePage = await p.context().newPage();
  await consolePage.goto(base + '/meridiano#overview');
  await consolePage.waitForSelector('#tendencia svg');
  const row = consolePage.locator('.meridian .row-bottom tr').filter({ hasText: 'TCS_BAT_A' });
  const cells = await row.locator('td').allTextContents();
  assert.equal(cells[0], 'TCS_BAT_A');
  assert.equal(cells[3], '°C');
  assert.equal(cells[4], 'GOOD');
  const reading = Number(cells[2].replace(',', '.'));
  assert(Math.abs(reading - state.last.values.TCS_BAT_A) <= 0.0051);
  assert((await consolePage.innerText('.meridian .row-bottom')).includes('Puesto · #' + index));
  await snap(consolePage, 'meridiano-' + phase);
  await consolePage.close();
  stage('Puesto · TM ' + index + ' · ' + reading + ' °C');
  const mct = await p.context().newPage();
  await mct.goto(base + '/mct6?grupo=TCS');
  await mct.waitForSelector('.c-plot canvas');
  await mct.click('#leer9');
  await mct.selectOption('#muestra9', String(seq));
  await mct.selectOption('#grupo9', 'Cruce');
  const values = await mct
    .locator('#lecturas9 tbody tr')
    .filter({ hasText: 'TCS_BAT_A' })
    .locator('td')
    .allTextContents();
  assert.equal(values[5], '°C');
  assert.match(values[4], /GOOD/);
  const current = Number(values[3].replace(',', '.'));
  assert.equal(current, value);
  assert.equal(Number(values[1].replace(',', '.')), report.received);
  const details = await mct.innerText('#referencia9');
  assert(details.includes('Selección · TM ' + seq));
  assert(details.includes('Última · TM ' + index));
  const channel = async (id) =>
    mct.locator('#lecturas9 tbody tr').filter({ hasText: id }).locator('td').allTextContents();
  const demand = await channel('TCS_BAT_CMD');
  const power = await channel('TCS_BAT_ON');
  const watts = await channel('EPS_W_BAT');
  assert.deepEqual([demand[1], power[1], watts[1]], ['No', 'Sí', '38']);
  assert.equal(watts[5], 'W');
  if (phase === 'despues') assert.deepEqual([power[3], watts[3]], ['No', '0']);
  await snap(mct, 'mct-' + phase);
  await mct.keyboard.press('Escape');
  const archive = new URL(await mct.locator('#archivo-yamcs').getAttribute('href'));
  assert.equal(archive.origin, yOrigin);
  assert.equal(archive.pathname, '/telemetry/packets');
  assert.equal(archive.searchParams.get('interval'), 'CUSTOM');
  assert(Date.parse(archive.searchParams.get('customStart')) <= state.last.utc);
  assert(Date.parse(archive.searchParams.get('customStop')) > state.last.utc);
  await mct.close();
  stage('Open MCT · TM ' + index + ' · ' + current + ' °C');
  const y = await p.context().newPage();
  const permissions = await yamcs.abrir(y);
  assert.deepEqual(permissions, ['Lector']);
  const url = '/api/archive/austral/parameters/Austral6/';
  const replay = async (key) =>
    (await yamcs.consultar(y, url + key + '?source=replay&limit=100&order=asc')).parameter;
  const sequence = await replay('seq');
  const temp = await replay('TCS_BAT_A');
  const packets = (await yamcs.consultar(y, '/api/archive/austral/packets?order=asc&limit=100')).packets;
  assert.equal(packets.length, index);
  assert.equal(sequence.length, temp.length);
  assert.equal(sequence.length, index);
  assert.deepEqual(
    sequence.map((x) => Number(x.engValue.uint32Value)),
    Array.from({ length: index }, (_, i) => i + 1)
  );
  assert.equal(Date.parse(temp.at(-1).generationTime), state.last.utc);
  assert.equal(Date.parse(packets.at(-1).generationTime), state.last.utc);
  assert.equal(temp.at(-1).engValue.doubleValue, value);
  assert.equal(temp[seq - 1].engValue.doubleValue, report.received);
  stage('Yamcs · ' + index + ' paquetes · ' + temp.at(-1).engValue.doubleValue + ' °C');
  await y.goto(archive.href);
  await y.waitForFunction(
    () =>
      document.querySelectorAll('table tbody tr').length > 0 ||
      document.querySelectorAll('ya-packet-list tr').length > 1 ||
      document.body.innerText.includes('/Austral6/TM'),
    null,
    { timeout: 20000 }
  );
  await y.waitForTimeout(630);
  await snap(y, 'yamcs-' + phase);
  await y.close();
  report[phase] = {
    seq: index,
    meridiano: reading,
    mct: current,
    yamcs: temp.at(-1).engValue.doubleValue,
    generation: state.last.utc,
    packets: packets.length,
    power: Number(watts[3]),
    on: power[3] === 'Sí',
  };
}
async function verify(p) {
  await until(p, (s) => s.centro.services.yamcs.connected && s.centro.services.receiver.available);
  await go(p, 'puestos');
  const s = await submit(p, 'button[data-range=verify]');
  assert.equal(s.course.range.terminal.receipt.command, 'verify');
  assert.equal(s.course.range.status['Comprobación técnica'], 'TM ' + s.last.seq);
  return s;
}
async function exportFile(p) {
  if (!film?.active(p)) await go(p, 'consola');
  const pending = p.waitForEvent('download');
  await p.click('#export');
  const download = await pending;
  await download.saveAs(file('evidencia.json'));
  const data = JSON.parse(fs.readFileSync(file('evidencia.json'), 'utf8'));
  assert(data.actions.every((row) => !('output' in row)));
  assert(data.records.every((row) => !('text' in row)));
  return data;
}
async function thermal(op) {
  const s = await action(op, 'order', { items: [{ code: 'TCS_ISOLATE', args: { heater: 'BAT' } }] });
  await action(op, 'release', { id: s.commands.at(-1).id });
  const confirmation = await action(op, 'step', { seconds: 5 });
  report.isolation = confirmation.commands.at(-1).status;
  assert.equal(report.isolation, 'VERIFICADO');
  const cooled = await action(op, 'step', { seconds: 100 });
  assert(
    cooled.last.values.TCS_BAT_ISO && !cooled.last.values.TCS_BAT_ON && cooled.last.values.TCS_BAT_A < 37
  );
  report.cooled = cooled.last.values.TCS_BAT_A;
}
async function deliver(op, incident) {
  stage('Entrega y comprobación sintética de rúbrica');
  await go(op, 'revision');
  await op.fill('form[data-do=deliver] textarea', incident);
  const state = await submit(op, 'form[data-do=deliver] button', true);
  assert(state.closed && state.handover.next === incident);
  assert.equal(state.course.outcome.pending.length, 0);
  assert.equal(state.course.review, null);
  return state;
}
async function closeCase(op, soc, teacher, data) {
  const incident =
    'El puesto quedó restituido y el calefactor aislado. Mantener restricciones y vigilancia térmica. Conservar la copia y revisar el origen del cambio sin atribuir autoría.';
  const state = await deliver(op, incident);
  const { antes, despues, shown, received, seq, next, cooled, isolation, eventos1, eventos2 } = report;
  const [request, ack, resolved] = data.records;
  const copy = data.actions.find((a) => a.command === preserve);
  const restored = data.actions.find((a) => a.command === restore);
  const tc = state.commands.at(-1);
  const table = {
    Detección: [
      eventos1.amenazas === 1,
      eventos1.fim === 1,
      report.zabbix,
      String(data.events[0].regla) === '550',
    ],
    Hipótesis: [
      shown !== received,
      antes.mct === received,
      antes.yamcs === received,
      data.artifact.content.includes('retenida'),
    ],
    Fuentes: [
      antes.packets === seq,
      antes.meridiano !== received,
      antes.mct === antes.yamcs,
      report.wazuh,
    ],
    Evidencias: [
      copy.ok,
      copy.before === copy.after,
      data.artifact.sha256 === copy.before,
      data.events.length === 2,
    ],
    Prioridad: [
      received > 42,
      antes.power === 38 && antes.on,
      tc.code === 'TCS_ISOLATE',
      tc.args.heater === 'BAT',
    ],
    Responsabilidades: [
      copy.by !== restored.by,
      request.by !== ack.by,
      request.owner === 'ground',
      ack.by === restored.by,
    ],
    Decisiones: [
      copy.finished <= restored.started,
      restored.ok,
      restored.before !== restored.after,
      isolation === 'VERIFICADO',
    ],
    Continuidad: [
      next > seq,
      despues.seq > next,
      despues.packets === despues.seq,
      despues.generation > antes.generation,
    ],
    Contención: [
      state.last.values.TCS_BAT_ISO,
      !state.last.values.TCS_BAT_ON && !despues.on && despues.power === 0,
      cooled < received,
      restored.after === data.events[1].referencia,
    ],
    Verificación: [
      eventos2.amenazas === 2,
      eventos2.fim === 2,
      despues.yamcs === cooled,
      despues.mct === cooled,
    ],
    Comunicación: [
      request.proof === copy.id,
      request.ack === ack.id,
      request.resolved,
      resolved.ref === request.id,
    ],
    Informe: [
      state.closed,
      state.handover.next === incident,
      state.course.outcome.pending.length === 0,
      state.course.records.length === data.records.length,
    ],
  };
  await review(op, soc, teacher, state, table);
}
async function review(op, soc, teacher, state, table) {
  assert.deepEqual(Object.keys(table), state.course.rubric);
  const marks = Object.values(table).map((row) => row.filter(Boolean).length);
  const feedback =
    'Ensayo sintético automatizado. Se cuentan comprobaciones técnicas observadas por dimensión. No califica a una persona ni acredita desempeño humano.';
  await action(op, 'rubric', { marks, text: feedback }, 403);
  await go(teacher, 'revision');
  for (const [i, mark] of marks.entries())
    await teacher.selectOption('form[data-do=rubric] [name=m' + i + ']', String(mark));
  await teacher.fill('form[data-do=rubric] textarea', feedback);
  const marked = await submit(teacher, 'form[data-do=rubric] button');
  assert.deepEqual(marked.course.review.marks, marks);
  assert.equal(marked.course.review.feedback, feedback);
  assert.notEqual(marked.course.review.by, state.actor);
  await go(soc, 'revision');
  await soc.getByText('Revisión docente registrada', { exact: true }).waitFor();
  const timeline = await soc
    .locator('h3:has-text("Secuencia del ejercicio") + ol > li')
    .allTextContents();
  const observed = timeline.map((row) => {
    const when = row.match(/T\+(\d+)\b/);
    assert(when, 'Falta el instante de la anotación.');
    return Number(when[1]);
  });
  const { schedule, markers, records } = (await get(soc)).course;
  const expected = [
    ...schedule.map((event) => event.at),
    ...markers.map((event) => event.t),
    ...records.map((event) => event.t),
  ].sort((a, b) => a - b);
  assert(expected.length >= records.length && records.length >= 3);
  assert.deepEqual(observed, expected);
  report.timeline = observed;
  await snap(soc, 'evaluacion');
  const handover = await get(op, '/api/handover');
  assert.equal(handover.next, state.handover.next);
  assert.deepEqual(handover.records, state.course.records);
  assert.deepEqual(handover.review, marked.course.review);
  assert.deepEqual(handover.rubric, state.course.rubric);
  report.closed = true;
  report.syntheticReview = { marks, checks: table };
}
// Evidencia a la vista de Análisis. El caso y sus eventos siguen reservados
// al instructor hasta la entrega. El piloto no inyecta la causa en el estado.
const findings = {
  'CYB-02': [
    'ground',
    'El problema de Zabbix y la antigüedad de la última trama sugieren una caída del receptor. Revisar configuración y proceso.',
    'Se validó la sintaxis, volvió el servicio HTTP y Zabbix cerró el problema. Llegaron nuevas tramas.',
    'Conservar el hueco y cotejar cualquier solicitud que coincidiera con la interrupción.',
  ],
  'CYB-03': [
    'security',
    'El alta de factor requiere revisar la sesión del objetivo de aula. No implica por sí sola que se hayan enviado órdenes.',
    'Administración revocó la sesión y suspendió la cuenta de aula. Los dos eventos administrativos están presentes y no se observaron mandos.',
    'Mantener la suspensión hasta completar la revisión de accesos. El alta de un factor no identifica al responsable.',
  ],
  'CYB-05': [
    'ground',
    'Cambió la huella de presentación. Verificar si el dato del puesto difiere de la recepción antes de atribuir un efecto.',
    'La lectura coincidía con el archivo antes de la restitución. Se preservó la copia y se verificó una nueva recepción.',
    'Conservar ambas huellas e investigar el origen del cambio sin atribuir una desviación de temperatura.',
  ],
  'CYB-06': [
    'ground',
    'El receptor no responde. Con la telemetría detenida no se puede descartar una degradación térmica.',
    'Tras recuperar el proceso se observó una condición térmica. Control aisló el calefactor y una nueva muestra confirmó el descenso.',
    'Conservar el hueco y el aislamiento. Vigilar potencia y temperatura en la próxima recepción.',
  ],
  'CYB-07': [
    'analyst',
    'La sonda dejó de renovarse mientras avanzaba la recepción. Comprobar el consumidor antes de intervenir el receptor.',
    'La nueva marca de sondeo, el agente activo y la lectura válida de Zabbix confirman el retorno del consumidor.',
    'Delimitar el intervalo sin observación. No inferir que durante el hueco todos los servicios estaban disponibles.',
  ],
  'CYB-08': [
    'station',
    'Córdoba está en mantenimiento. Contrastar la condición administrativa y el contacto antes de atribuir una avería.',
    'Tras retirar el mantenimiento de la estación de práctica se recibió una trama posterior desde Córdoba.',
    'Conservar la justificación del cambio. La simulación no certifica disponibilidad física de la estación.',
  ],
};
async function hypothesis(p) {
  const [owner, text] = findings[scenario];
  return record(p, 'Hipótesis', text, '', '', owner);
}
async function debrief(op, soc, teacher) {
  const [owner, proposed, text, remainder] = findings[scenario];
  assert.equal(new Set([proposed, text, remainder]).size, 3);
  assert(remainder);
  const current = await get(soc);
  const receipt = current.course.range.terminal.receipt;
  assert(receipt.command === 'verify' && receipt.ok && receipt.after === 'TM ' + current.last.seq);
  const observation = current.course.records.find((x) => x.field === 'Hipótesis');
  assert(observation && observation.time <= receipt.started);
  const recovery = await record(soc, 'Recuperación', text, receipt.id, '', owner);
  const risk = await record(soc, 'Riesgo residual', remainder, receipt.id, '', owner);
  const evidence = await exportFile(soc);
  assert.equal(evidence.run, current.run);
  assert.equal(evidence.actions.at(-1).id, receipt.id);
  assert.deepEqual(
    evidence.records.slice(-2).map((x) => x.proof),
    [receipt.id, receipt.id]
  );
  const incident = 'TM ' + current.last.seq + ' · ' + text + ' ' + remainder;
  const final = await deliver(op, incident);
  const last = final.last;
  const raw = final.course.records;
  assert.equal(raw.find((x) => x.field === 'Hipótesis').text, proposed);
  assert.equal(raw.at(-2).text, findings[scenario][2]);
  assert.equal(raw.at(-1).text, findings[scenario][3]);
  const test = () => {
    switch (scenario) {
      case 'CYB-02':
        return [
          report.age === 25,
          report.zabbix[0] === 0,
          report.zabbix[1] === 1,
          report.after === last.seq,
        ];
      case 'CYB-03':
        return [
          report.sessions[0] > 0,
          report.sessions[1] === 0,
          report.disabled,
          final.commands.length === 0,
        ];
      case 'CYB-05':
        return [
          report.shown === report.received,
          report.fim.length === 2,
          report.next > report.seq,
          report.next === last.seq,
        ];
      case 'CYB-06':
        return [
          report.age === 85,
          report.zabbix[1] === 1,
          report.isolation === 'VERIFICADO',
          report.cooled < 37,
        ];
      case 'CYB-07':
        return [
          report.probes[1] > report.probes[0],
          current.centro.ground.activo,
          current.centro.ground.wazuh.agente,
          current.centro.ground.zabbix.valid,
        ];
      case 'CYB-08':
        return [
          report.maintenance,
          !current.now.sites[0].maintenance,
          last.station === 'COR',
          last.seq > report.before,
        ];
    }
  };
  const verified = test();
  assert(verified.every(Boolean));
  // Los valores prueban la persistencia de la rúbrica, no califican el desempeño.
  await review(op, soc, teacher, final, {
    Detección: [observation.tm > 0, observation.time <= receipt.started],
    Hipótesis: [
      observation.field === 'Hipótesis',
      observation.text === findings[scenario][1],
      observation.by === current.actor,
    ],
    Fuentes: [
      last.seq === current.last.seq,
      evidence.run === final.run,
      receipt.after === 'TM ' + last.seq,
    ],
    Evidencias: [
      evidence.records.length === raw.length,
      receipt.ok,
      recovery.proof === receipt.id,
      risk.proof === receipt.id,
    ],
    Prioridad: [observation.t <= recovery.t, risk.t >= recovery.t],
    Responsabilidades: [
      recovery.owner === owner,
      observation.by !== final.actor,
      receipt.by === current.actor,
    ],
    Decisiones: [recovery.text === text, risk.text === remainder],
    Continuidad: [
      current.centro.services.yamcs.connected,
      current.centro.services.receiver.available,
      final.course.outcome.age <= 15,
    ],
    Contención: [receipt.code === 0, receipt.finished >= receipt.started, verified[2]],
    Verificación: verified,
    Comunicación: [
      risk.by === recovery.by,
      observation.owner === owner,
      final.handover.next === incident,
    ],
    Informe: [
      final.closed,
      final.course.outcome.pending.length === 0,
      raw.at(-1).id === risk.id,
      final.handover.records.length === raw.length,
    ],
  });
}
async function investigate(op, soc, engineering, teacher) {
  const tick = (seconds) => action(op, 'step', { seconds });
  const first = await tick(5);
  const hot = await tick(95);
  if (mode === 'panel') await dashboard(soc, 'wazuh');
  const history = async () =>
    (await get(op, '/api/history?keys=TCS_BAT_A')).rows.at(-1).values.TCS_BAT_A;
  const shown = hot.last.values.TCS_BAT_A,
    received = await history();
  if (scenario === 'CYB-01') {
    assert.equal(shown, first.last.values.TCS_BAT_A);
    assert(shown < received && received > 42 && hot.alarms.TCS_HOT.active);
  } else assert.equal(shown, received);
  Object.assign(report, { shown, received, seq: hot.last.seq });
  stage('Evento y discrepancia evaluados');
  await until(soc, (s) => s.centro.ground.wazuh.alerts.some((a) => a.rule === '550'));
  await dashboard(soc, 'zabbix');
  if (scenario === 'CYB-05') await hypothesis(soc);
  if (mode === 'panel') {
    const live = await until(
      soc,
      (s) => s.centro.ground.zabbix.valid && s.centro.ground.zabbix.value === 1
    );
    report.receptor = live.centro.ground.zabbix.value;
  }
  await action(op, 'range', { operation: 'terminal', command: preserve, confirm: true }, 403);
  await action(soc, 'range', { operation: 'terminal', command: restore, confirm: true }, 403);
  await action(soc, 'order', { items: [{ code: 'SYS_QUERY', args: {} }] }, 403);
  await go(soc, 'consola');
  assert.equal((await command(soc, 'cat ' + saved, 1)).ok, false);
  assert.match((await command(soc, 'id')).output, /65532/);
  assert.match((await command(soc, 'cat /proc/self/status')).output, /NoNewPrivs:\s*1/);
  await command(soc, 'stat ' + live);
  if (film) {
    await film.open(soc);
    await film.say(
      7600,
      'En la estación de práctica se detectó un cambio de integridad. Compará el archivo con su referencia.'
    );
  }
  const diff = await command(soc, 'diff -u ' + ref + ' ' + live, 1);
  assert.match(diff.output, /revision=B/);
  if (film) {
    await soc.mouse.wheel(0, 390);
    await film.say(
      7200,
      'La revisión B retiene la lectura de la sonda. El código uno indica que hay diferencias.'
    );
    await film.close();
  }
  await snap(soc, '01-diferencia');
  await command(soc, 'grep 550 /var/log/administracion.log');
  if (film) {
    await film.open(soc);
    await film.say(
      6700,
      'La regla quinientos cincuenta confirma un cambio. Preservá una copia antes de intervenir.'
    );
  }
  const copy = await command(soc, preserve);
  assert.equal(copy.before, copy.after);
  if (film)
    await film.say(
      6500,
      'Confirmá la operación en el laboratorio. Conservá el recibo y compará las huellas.'
    );
  const hashes = await command(soc, 'sha256sum ' + saved + ' ' + live);
  assert.equal(hashes.output.split(copy.before).length, 3);
  if (film) {
    await soc.mouse.wheel(0, 480);
    await film.say(
      6500,
      'Las dos huellas coinciden. La copia conserva el contenido que encontró el analista.'
    );
    await film.close();
  }
  await snap(soc, '02-custodia');
  stage('Preservación y hash confirmados');
  if (mode === 'panel') await contrast(soc, hot, received, hot.last.seq, 'antes');
  const request = await record(
    soc,
    'Escalamiento',
    'Se preservó el archivo del puesto. Contrastá la huella y restituí la referencia.',
    copy.id
  );
  const ack = await record(
    engineering,
    'Acuse',
    'Recibí la solicitud de restitución. Aislaré el cambio en el puesto.',
    copy.id,
    request.id
  );
  assert.notEqual(ack.by, request.by);
  await snap(engineering, '03-acuse');
  await go(engineering, 'consola');
  if (film) {
    await film.open(engineering);
    await film.say(
      6500,
      'Ingeniería repone la referencia aprobada del puesto. La copia se conserva aparte.'
    );
  }
  const repaired = await command(engineering, restore);
  assert.notEqual(repaired.before, repaired.after);
  if (film) {
    await film.say(
      6900,
      'Observá el segundo cambio de integridad. La nueva huella debe coincidir con la referencia.'
    );
    await film.close();
  }
  await snap(engineering, '04-restitucion');
  const restored = await get(op);
  assert.equal(restored.last.seq, hot.last.seq);
  assert.equal(restored.last.values.TCS_BAT_A, received);
  if (scenario === 'CYB-01') assert(restored.alarms.TCS_HOT.active);
  await record(
    engineering,
    'Cierre',
    'Se confirmó el hash de referencia. Revisar el estado de la nave por separado.',
    repaired.id,
    request.id
  );
  const next = await tick(5);
  assert(next.last.seq > hot.last.seq);
  assert.equal(next.last.values.TCS_BAT_A, await history());
  report.next = next.last.seq;
  if (scenario === 'CYB-01') await thermal(op);
  await until(soc, (s) => s.centro.ground.wazuh.alerts.filter((a) => a.rule === '550').length >= 2);
  const checked = await verify(soc);
  await snap(soc, '05-verificacion');
  if (film) {
    await go(soc, 'consola');
    await film.open(soc);
    await film.say(
      8200,
      'Control aisló el calefactor. Una muestra posterior confirmó el descenso de temperatura. Verificá el recibo final.'
    );
  }
  const data = await exportFile(soc);
  assert.equal(data.run, checked.run);
  assert.equal(data.events.length, 2);
  const escalation = data.records.find((r) => r.id === request.id);
  assert.equal(escalation.ack, ack.id);
  assert(escalation.resolved);
  assert.equal(crypto.createHash('sha256').update(data.artifact.content).digest('hex'), copy.before);
  assert.equal(data.events[0].sha256, copy.before);
  assert.equal(data.events[1].sha256, repaired.after);
  if (film) {
    await film.say(
      7300,
      'Exportá la evidencia y revisá el expediente. Conservá la restricción del calefactor en el relevo.'
    );
    await film.finish();
  }
  report.fim = data.events.map((e) => e.evento);
  stage('Cierre técnico, custodia y exportación verificados');
  if (mode === 'panel') {
    await dashboard(soc, 'wazuh', 2);
    await contrast(soc, checked, checked.last.values.TCS_BAT_A, hot.last.seq, 'despues');
    await closeCase(op, soc, teacher, data);
  }
}
async function outage(op, soc, eng) {
  stage('Corte de recepción');
  const multi = scenario === 'CYB-06';
  const state = await action(op, 'step', { seconds: multi ? 90 : 30 });
  assert.equal(state.last.seq, 2);
  assert.equal(state.centro.age, multi ? 85 : 25);
  const down = await until(
    soc,
    (s) =>
      s.centro.ground.zabbix.valid &&
      s.centro.ground.zabbix.value === 0 &&
      s.centro.ground.zabbix.problem
  );
  if (!multi) await dashboard(soc, 'zabbix');
  await hypothesis(soc);
  await go(eng, 'consola');
  const changed = await command(eng, 'diff -u /referencia/estacion.conf /etc/estacion.conf', 1);
  assert.match(changed.output, /client_max_body_size 32;/);
  await snap(eng, '01-configuracion');
  if (multi) {
    const line = await command(eng, 'grep -n client_max_body_size /etc/estacion.conf');
    await command(eng, 'ed -s /etc/estacion.conf', 0, [
      Number(line.output.split(':')[0]),
      'client_max_body_size 2048;',
    ]);
  } else await command(eng, 'cp /referencia/estacion.conf /etc/estacion.conf');
  await command(eng, 'nginx -t -c /etc/estacion.conf');
  await command(eng, 'nginx -c /etc/estacion.conf');
  await snap(eng, '02-inicio');
  assert.match(
    (await command(eng, 'curl -fsS --max-time 2 http://192.0.2.2:18120/ready')).output,
    /SOCL-AULA/
  );
  const live = await until(
    soc,
    (s) =>
      s.centro.ground.zabbix.valid &&
      s.centro.ground.zabbix.value === 1 &&
      !s.centro.ground.zabbix.problem
  );
  if (!multi) await dashboard(soc, 'zabbix', 2);
  const next = await action(op, 'step', { seconds: 10 });
  assert(next.last.seq > state.last.seq && next.centro.age === 0);
  if (multi) {
    assert(next.alarms.TCS_HOT.active);
    await thermal(op);
  }
  await verify(soc);
  Object.assign(report, {
    before: state.last.seq,
    age: state.centro.age,
    after: next.last.seq,
    zabbix: [down.centro.ground.zabbix.value, live.centro.ground.zabbix.value],
  });
}
async function observer(op, soc) {
  if (scenario === 'CYB-07') {
    const state = await action(op, 'step', { seconds: 25 });
    assert.equal(state.last.seq, 6);
    const gap = await until(soc, (s) => !s.centro.ground.activo);
    await hypothesis(soc);
    await action(op, 'range', { operation: 'resume' }, 403);
    await record(
      soc,
      'Evidencia',
      'Sin renovación de la sonda mientras prosigue la recepción. No asumir cobertura.'
    );
    await go(soc, 'puestos');
    await submit(soc, 'button[data-range=resume]', true);
    const live = await until(
      soc,
      (s) =>
        s.centro.ground.activo &&
        s.centro.ground.sonda > gap.centro.ground.sonda &&
        s.centro.ground.zabbix.valid &&
        s.centro.ground.wazuh.agente
    );
    report.probes = [gap.centro.ground.sonda, live.centro.ground.sonda];
    await dashboard(soc, 'zabbix');
  } else {
    const state = await action(op, 'step', { seconds: 15 });
    assert(state.now.sites[0].maintenance);
    report.maintenance = state.now.sites[0].maintenance;
    report.before = state.last.seq;
    await hypothesis(soc);
    const meridian = await op.context().newPage();
    await meridian.goto(base + '/meridiano#stations');
    const form = meridian.locator('form[data-form=station]');
    await form.locator('[name=name]').selectOption('COR');
    await form.locator('[name=operation]').selectOption('enable');
    await form.locator('[name=reason]').fill('Vuelta al servicio de la estación de práctica.');
    await snap(meridian, '00-cambio');
    const post = meridian.waitForResponse(
      (r) => r.url() === base + '/api/action' && r.request().method() === 'POST'
    );
    await form.locator('button[type=submit]').click();
    assert.equal((await post).status(), 200);
    assert(!(await get(op)).now.sites[0].maintenance);
    await meridian.close();
    const live = await action(op, 'step', { seconds: 5 });
    assert.equal(live.last.station, 'COR');
    report.station = live.last.station;
  }
  await verify(soc);
  await snap(soc, '01-verificacion');
}
async function identity(op, soc, admin) {
  const tick = await action(op, 'step', { seconds: 10 });
  await until(soc, (s) => s.centro.ground.wazuh.alerts.some((r) => r.rule === '110725'), 60000);
  await hypothesis(soc);
  const denied = await soc.context().request.post(base + '/api/permisos/aula', {
    headers: { Origin: base, 'X-CSRF': (await get(soc)).csrf },
    data: { operation: 'revocar', run: tick.run },
  });
  assert.equal(denied.status(), 403);
  await admin.goto(base + '/api/permisos/vista');
  async function perform(label, modify = false) {
    const reply = admin.waitForResponse(
      (r) => r.request().method() === 'POST' && r.url() === base + '/api/permisos/aula'
    );
    await admin.locator('#aula-actions').getByRole('button', { name: label, exact: true }).click();
    if (modify) await admin.click('#confirm button[value=ok]');
    const r = await reply;
    assert.equal(r.status(), 200);
    await admin.getByText('Solicitud confirmada.', { exact: false }).waitFor();
    return (await r.json()).result;
  }
  const first = await perform('Estado');
  assert(first.enabled && first.sessions > 0);
  const rev = await perform('Revocar sesiones', true);
  assert(!rev.after.sessions && rev.after.logout_audit);
  const lock = await perform('Suspender', true);
  assert(!lock.after.enabled && lock.after.update_audit);
  await snap(admin, '01-restriccion');
  const after = await until(
    soc,
    (s) =>
      s.centro.ground.wazuh.alerts.some((r) => r.rule === '110747') &&
      s.centro.ground.wazuh.alerts.some((r) => r.rule === '110748') &&
      s.centro.ground.identidad.update_audit,
    60000
  );
  assert.equal(after.commands.length, 0);
  await action(op, 'step', { seconds: 5 });
  await verify(soc);
  await snap(soc, '02-verificacion');
  Object.assign(report, {
    sessions: [first.sessions, rev.after.sessions],
    disabled: !lock.after.enabled,
    administrativeEvents: 2,
    rules: ['110725', '110747', '110748'],
  });
}
async function run() {
  const browser = await chromium.launch({ headless: true });
  try {
    const pages = [];
    for (const user of users) pages.push(await signIn(browser, user));
    stage(pages.length + ' funciones OIDC con MFA');
    const op = pages[0];
    const initial = await get(op);
    assert.equal(initial.last.seq, 1);
    assert(
      !initial.closed &&
        !initial.course.code &&
        !initial.course.schedule &&
        initial.course.records.length === 0
    );
    const permissions = await get(op, '/api/permisos');
    assert.equal(permissions.admin, false);
    assert.equal(permissions.access.Zabbix, 'Consulta del ejercicio');
    assert(['Consulta del ejercicio', 'Panel sin confirmar'].includes(permissions.access.Wazuh));
    const denied = await op.context().request.post(base + '/api/permisos/aula', {
      headers: { Origin: base, 'X-CSRF': permissions.csrf },
      data: { operation: 'suspender', run: permissions.run },
    });
    assert.equal(denied.status(), 403);
    if (['CYB-01', 'CYB-05'].includes(scenario)) await investigate(...pages);
    else if (scenario === 'CYB-03') await identity(pages[0], pages[1], pages[3]);
    else if (['CYB-02', 'CYB-06'].includes(scenario)) await outage(...pages);
    else if (['CYB-07', 'CYB-08'].includes(scenario)) await observer(...pages);
    else throw Error('No se preparó este escenario.');
    if (findings[scenario]) await debrief(op, pages[1], pages.at(-1));
    fs.writeFileSync(file('navegador.json'), JSON.stringify(report, null, 2), { flag: 'wx' });
  } finally {
    film?.abort();
    await browser.close();
  }
}
run().catch((e) => {
  // Los errores de navegación pueden contener la URL de retorno del emisor.
  const status = String(e.message).match(/\bHTTP \d{3}\b/);
  console.error(
    e.name,
    status?.[0] ?? 'Interrumpido antes de verificar el caso',
    e.stack
      .split('\n')
      .filter((s) => s.includes('aceptacion9_forense.cjs'))
      .slice(0, 4)
  );
  process.exitCode = 1;
});
