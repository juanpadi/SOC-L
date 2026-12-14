'use strict';
// Aceptación integral contra el proceso de validación y el proveedor restaurado.
const fs = require('node:fs'),
  path = require('node:path'),
  assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { login } = require('./sso.cjs');
const base = 'http://127.0.0.7:8766';
const auth = 'http://127.0.0.5:18082';
const dest = path.resolve('.local/etapa6/validacion');
assert.equal(
  require('node:path').parse(dest).root.toLowerCase(),
  require('node:path').parse(__dirname).root.toLowerCase()
);
fs.mkdirSync(dest, { recursive: true });
assert.equal(fs.realpathSync.native(dest), dest);
const report = {},
  errors = [];
const users = process.argv.slice(2);
assert.equal(users.length, 5);
let browser;
async function read(ctx, url = '/api/state') {
  const r = await ctx.request.get(base + url, { timeout: 60000 });
  assert.equal(r.status(), 200, url + ' · ' + r.status());
  return r.json();
}
async function act(ctx, action, body = {}, status = 200) {
  const s = await read(ctx);
  const r = await ctx.request.post(base + '/api/action', {
    data: { action, revision: s.revision, ...body },
    headers: { Origin: base, 'X-CSRF': s.csrf },
  });
  const info = await r.json();
  assert.equal(r.status(), status, action + ' · ' + (info.error || r.status()));
  return read(ctx);
}
async function enter(user) {
  const ctx = await browser.newContext({
    viewport: { width: 1500, height: 970 },
    serviceWorkers: 'block',
    locale: 'es-AR',
  });
  ctx.setDefaultTimeout(16000);
  await ctx.route('**/*', (route) =>
    [base, auth].includes(new URL(route.request().url()).origin) ? route.continue() : route.abort()
  );
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errors.push(e.message.slice(0, 100)));
  await page.goto(base);
  await page.click('#sso');
  await login(page, user, true);
  await page.waitForSelector('#desk:not([hidden]) #nav button');
  const s = await read(ctx);
  assert.equal(s.validation, true);
  return ctx;
}
async function capture(page, name) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: path.join(dest, name + '.png'),
    fullPage: true,
    animations: 'disabled',
  });
}
function evidence(key, data) {
  report[key] = data;
  console.log('Caso ' + key, JSON.stringify(data));
  fs.writeFileSync(path.join(dest, 'informe.json'), JSON.stringify(report, null, 2));
}
async function run() {
  browser = await chromium.launch({ headless: true });
  try {
    const op = await enter(users[0]),
      director = await enter(users[1]),
      teacher = await enter(users[2]),
      viewer = await enter(users[3]),
      analyst = await enter(users[4]);
    const page = op.pages()[0];
    const step = (seconds) => act(op, 'step', { seconds });
    const tc = async (code, args, critical = false) => {
      let s = await act(op, 'order', { items: [{ code, args }] });
      const id = s.commands.at(-1).id;
      if (critical) {
        await act(op, 'release', { id }, 409);
        await act(op, 'approve', { id, reason: 'Prueba de separación' }, 403);
        await act(director, 'approve', { id, reason: 'Se comprobaron temperaturas y enclavamientos.' });
      }
      await act(op, 'release', { id });
      s = await step(5);
      assert.equal(s.commands.at(-1).status, 'VERIFICADO');
      return s;
    };
    const restart = async (mode = 'operativo') => {
      await act(teacher, 'finish', { reason: 'Cerrado tras revisión de la evidencia.' });
      await act(teacher, 'grade', {
        diagnosis: 3,
        decision: 4,
        verification: 4,
        text: 'Rúbrica sintética de prueba. Sin evaluación de una persona real.',
      });
      return act(teacher, 'exercise', {
        mode,
        goal: 'Demostrar la continuidad del servicio con evidencia posterior.',
      });
    };
    const event = (fault, at = 5) => act(teacher, 'inject', { fault, at });
    await act(viewer, 'step', { seconds: 5 }, 403);
    await act(teacher, 'order', { items: [] }, 403);
    await act(op, 'inject', { fault: 'GAP', at: 5 }, 403);
    assert.equal(
      (await op.request.post(base + '/api/action', { data: { action: 'step' } })).status(),
      403
    );
    await page.reload();
    await page.waitForSelector('#nav button');
    await capture(page, 'mision');
    await page.locator('[data-act="go"][data-id="planning"]').first().click();
    await page.selectOption('select[name="kind"]', 'PAIR');
    await page.fill('input[name="id"]', 'AUSTRAL');
    await page.locator('form[data-form=plan] button[type=submit]').click();
    await page.waitForSelector('[data-act="release"]');
    await capture(page, 'plan');
    for (const id of ['C0001', 'C0002']) {
      const selector = '[data-act="release"][data-id="' + id + '"]';
      await page.click(selector);
      await page.waitForSelector(selector, { state: 'detached' });
    }
    let s = await step(40);
    assert.equal(s.products[0].status, 'STORED');
    s = await step(40);
    assert.equal(s.products[0].status, 'DELIVERED');
    const image = await op.request.get(base + '/api/product/AUSTRAL');
    const hash = require('node:crypto')
      .createHash('sha256')
      .update(await image.body())
      .digest('hex');
    assert.equal(hash, s.products[0].digest);
    evidence('A', {
      orders: s.commands.map((c) => c.status),
      tm: s.last.seq,
      delivered: s.products[0].status,
      sha256: hash,
    });
    await restart();
    await event('HEATER_STUCK');
    let hot = await step(75);
    assert(!JSON.stringify(hot).includes('HEATER_STUCK'));
    assert.equal(hot.tasks, undefined);
    assert(hot.alarms.TCS_HOT.active);
    await page.goto(base + '/#health');
    await page.reload();
    await page.click('[data-act=sub][data-id=TCS]');
    await page.waitForSelector('#plot svg');
    await capture(page, 'tcs');
    await page.click('[data-act=go][data-id=commands]');
    await page.click('[data-act=yamcs]');
    await page.waitForSelector('#yamcs table', { timeout: 60000 });
    assert.match(await page.innerText('#yamcs'), /WARNING/);
    await capture(page, 'yamcs');
    const mct = await op.newPage();
    await mct.goto(base + '/mct6?grupo=TCS');
    await mct.waitForSelector('.c-plot canvas', { timeout: 22000 });
    await mct.getByText('Batería · sonda A', { exact: true }).first().waitFor({ state: 'visible' });
    const bounds = await mct.evaluate(() => window.openmct.time.getBounds());
    assert(bounds.start <= hot.last.utc && bounds.end >= hot.last.utc);
    await capture(mct, 'openmct');
    await mct.close();
    await page.click('[data-act=go][data-id=procedures]');
    await page.locator('[data-act=procedure][data-id="FL-02"]').first().click();
    await page.waitForSelector('form[data-form=procedure]');
    await act(op, 'incident', {
      domain: 'MISIÓN',
      text: 'Ascenso consistente en ambas termometrías.',
      ref: 'TCS_HOT',
    });
    await act(op, 'follow', {
      id: 'I001',
      status: 'DIAGNÓSTICO',
      text: 'Calefacción activa con demanda nula, contrastar con consumo.',
    });
    const procedure = (text) => act(op, 'procedure', { key: 'FL-02', status: 'PASO', text });
    await procedure('Contraste de sondas A y B y consumo EPS.');
    await procedure('Actuación inconsistente con la demanda.');
    await tc('TCS_ISOLATE', { heater: 'BAT' });
    await procedure('Se confirmó la apertura del circuito.');
    await act(op, 'follow', {
      id: 'I001',
      status: 'INTERVENCIÓN',
      text: 'Sección aislada tras comprobación del estado.',
      ref: 'C0001',
    });
    await tc('FDIR_ACK', { alarm: 'TCS_HOT' });
    await step(90);
    await procedure('Temperatura dentro de margen, aislamiento persistente.');
    await act(op, 'procedure', {
      key: 'FL-02',
      status: 'CERRADO',
      text: 'La tendencia descendente se confirmó en telemetría nueva.',
    });
    s = await tc('SYS_MODE', { mode: 'NOMINAL' }, true);
    assert.equal(s.last.values.OBC_MODE, 'NOMINAL');
    assert.equal(s.last.values.TCS_BAT_ISO, true);
    await act(op, 'follow', {
      id: 'I001',
      status: 'VERIFICACIÓN',
      text: 'Modo, aislamiento y temperatura verificados.',
      ref: 'C0003',
    });
    await act(op, 'follow', {
      id: 'I001',
      status: 'CERRADO',
      text: 'Servicio restablecido con limitación de calefacción.',
    });
    s = await read(op);
    assert.equal(s.incidents[0].status, 'CERRADO');
    const y = await read(op, '/api/ingenieria/yamcs');
    assert(y.alarms.some((a) => a.id === 'TCS_BAT_A' && a.level === 'WARNING'));
    assert(
      y.alarms.some((a) => a.id === 'TCS_BAT_A' && a.level === 'IN_LIMITS' && a.quality === 'GOOD')
    );
    evidence('B', {
      tm: s.last.seq,
      hot: hot.last.values.TCS_BAT_A,
      after: s.last.values.TCS_BAT_A,
      mode: s.last.values.OBC_MODE,
      isolated: s.last.values.TCS_BAT_ISO,
      procedure: s.procedures['FL-02'].status,
      limits: y.alarms.filter((a) => a.id === 'TCS_BAT_A'),
      mct: bounds,
      verified: s.commands.map((c) => c.sample_after),
    });
    assert(!JSON.stringify(s).includes('HEATER_STUCK'));
    const done = await act(teacher, 'finish', { reason: 'Se comprobó la recuperación con limitación.' });
    assert.equal(done.tasks[0].fault, 'HEATER_STUCK');
    await act(teacher, 'grade', {
      diagnosis: 4,
      decision: 4,
      verification: 4,
      text: 'Validación sintética con evidencia antes y después.',
    });
    evidence('H', {
      mode: s.mode,
      causeAbsentUntilClose: true,
      case: s.incidents[0].status,
      review: (await read(op)).grade.verification,
    });
    await act(teacher, 'exercise', {
      mode: 'guiado',
      goal: 'Sostener la operación con presupuesto energético reducido.',
    });
    await event('PANEL_DEGRADED');
    const p = await step(15);
    s = await tc('EPS_CHANNEL', { channel: 'AUX', enabled: false });
    assert(
      s.projection.load_w < p.projection.load_w && s.projection.dark_minutes > p.projection.dark_minutes
    );
    assert(s.alarms.EPS_ARRAY.active);
    evidence('C', {
      netBefore: p.last.values.EPS_NET,
      netAfter: s.last.values.EPS_NET,
      autonomy: [p.projection.dark_minutes, s.projection.dark_minutes],
      degraded: true,
    });
    await restart();
    await event('GS_COR', 45);
    await act(op, 'plan', {
      items: [
        { code: 'PAY_ACQUIRE', at: 5, args: { id: 'SUR1', priority: 2 } },
        { code: 'PAY_DOWNLINK', station: 'COR', at: 90, args: { id: 'SUR1' } },
      ],
    });
    for (const id of ['C0001', 'C0002']) await act(op, 'release', { id });
    s = await step(45);
    assert(s.now.sites[0].failed);
    await act(op, 'cancel', { id: 'C0002', reason: 'Estación no disponible.' });
    await act(op, 'station', {
      name: 'USH',
      operation: 'select',
      reason: 'Seleccionar la ventana siguiente.',
    });
    await act(op, 'plan', {
      items: [{ code: 'PAY_DOWNLINK', at: 5240, station: 'USH', args: { id: 'SUR1' } }],
    });
    await act(op, 'release', { id: 'C0003' });
    s = await step(5225);
    assert.equal(s.last.station, 'USH');
    assert.equal(s.products[0].status, 'DELIVERED');
    assert.equal(s.incidents.length, 0);
    evidence('G', {
      tm: s.last.seq,
      t: s.t,
      station: s.last.station,
      delivered: s.products[0].status,
      automaticIncidents: s.incidents.length,
    });
    await act(op, 'incident', {
      domain: 'TÉCNICO',
      text: 'Córdoba fuera de servicio. Entrega por estación alternativa.',
    });
    await act(op, 'handover', {
      text: 'Mantener Córdoba aislada y revisar disponibilidad en el turno siguiente.',
    });
    const r = await read(op, '/api/handover');
    assert(r.cases.length === 1 && r.restrictions.includes('COR indisponible'));
    evidence('I', {
      tm: r.sample,
      open: r.cases.length,
      restrictions: r.restrictions,
      products: r.products.length,
    });
    for (const k of [
      'overview',
      'planning',
      'stations',
      'health',
      'commands',
      'procedures',
      'security',
      'ground',
      'journal',
      'shift',
    ]) {
      await page.goto(base + '/#' + k);
      await page.reload();
      await page.waitForSelector('#main h1');
      assert.equal(await page.locator('#nav [aria-current=true]').getAttribute('data-id'), k);
      assert(
        await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
        'ancho ' + k
      );
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(base + '/#overview');
    await page.reload();
    await page.waitForSelector('#main .map');
    await capture(page, 'movil');
    assert(
      await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
      'ancho móvil'
    );
    await act(op, 'import', { case: 'D' }, 403);
    const { result: ground } = await read(analyst, '/api/ground');
    assert(
      ground?.validation && ['D', 'E', 'F'].every((k) => ground.cases[k]?.ok),
      'Antes de la aceptación, validar los tres casos de Tierra.'
    );
    for (const k of ['D', 'E', 'F']) {
      const accepted = await act(analyst, 'import', { case: k, run: ground.run_id });
      const ref = accepted.evidence.at(-1);
      assert.equal(ref.case.ok, true);
      assert.equal(ref.id, k + '-' + ground.run_id);
      evidence(k, { run: ground.run_id, verified: true });
    }
    await act(analyst, 'import', { case: 'E', run: ground.run_id }, 409);
    const linked = await act(analyst, 'incident', {
      domain: 'SEGURIDAD',
      text: 'Aula separada, contrastar baja y autorización.',
      ref: 'E-' + ground.run_id,
    });
    assert.equal(linked.incidents.at(-1).steps[0].ref, 'E-' + ground.run_id);
    await act(op, 'speed', { speed: 5 });
    await page.waitForTimeout(1450);
    await act(op, 'speed', { speed: 0 });
    assert((await read(op)).t > 5270);
    await act(teacher, 'finish', { reason: 'Cierre del turno de pruebas' });
    await act(teacher, 'grade', {
      diagnosis: 3,
      decision: 4,
      verification: 4,
      text: 'Cierre sintético tras validar relevo.',
    });
    await page.setViewportSize({ width: 1500, height: 970 });
    await page.reload();
    await page.waitForSelector('#main h1');
    await act(teacher, 'exercise', {
      mode: 'operativo',
      goal: 'Revisar continuidad y causalidad del archivo.',
    });
    await event('DUP', 5);
    await event('DELAY', 10);
    const packetTest = await step(25);
    const quality = await read(op, '/api/ingenieria/estado');
    assert.equal(packetTest.last.seq, 6);
    assert.equal(quality.duplicates, 1);
    assert.equal(quality.late, 1);
    assert.equal(quality.out_of_order, 1);
    assert.equal(quality.missing, 0);
    assert.deepEqual(errors, []);
    console.log('Integración validada en cinco perfiles separados.');
  } finally {
    await browser.close();
  }
}
run().catch((err) => {
  console.error(
    String(err.message).slice(0, 500),
    err.stack
      ?.split('\n')
      .filter((s) => s.includes('turno6.cjs'))
      .slice(-2)
  );
  process.exitCode = 1;
});
