'use strict';
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const rl = require('node:readline');
const crypto = require('node:crypto');

const campus = 'http://127.0.0.23:8768';
const issuer = 'http://127.0.0.24:18082';
const send = (data) => console.log(JSON.stringify(data));
const emit = (stage) => {
  step = stage;
  send({ etapa: stage });
};
const endpoint = '/api/permisos';
const input = rl.createInterface({ input: process.stdin })[Symbol.asyncIterator]();
let step = 'inicio';
const seeds = new Map();
const counters = new Map();
let errors = 0;

function otp(secret) {
  const bits = Array.from(secret.replaceAll(' ', '').toUpperCase(), (v) =>
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(v).toString(2).padStart(5, '0')
  ).join('');
  const key = Buffer.from(bits.match(/.{8}/g).map((x) => parseInt(x, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
  const h = crypto.createHmac('sha1', key).update(counter).digest();
  return String((h.readUInt32BE(h[19] & 15) & 0x7fffffff) % 1000000).padStart(6, '0');
}

async function open(browser) {
  const p = await browser.newPage({
    locale: 'es-AR',
    viewport: { width: 1392, height: 1035 },
    serviceWorkers: 'block',
  });
  await p.route('**/*', (r) =>
    [campus, issuer].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort()
  );
  p.on('pageerror', () => errors++);
  p.setDefaultTimeout(17000);
  return p;
}

async function login(p, user, password, recent = false) {
  await p.goto(campus + '/auth/login' + (recent ? '?mfa=1' : ''));
  await p.locator('#password').waitFor();
  assert.equal(new URL(p.url()).origin, issuer);
  const field = p.locator('#username');
  if ((await field.isVisible()) && (await field.isEditable())) await field.fill(user);
  await p.fill('#password', password);
  await p.click('#kc-login');
  await p.waitForSelector('#totp,#otp');
  assert.equal(new URL(p.url()).origin, issuer);
  if (!seeds.has(user)) {
    await p.click('#mode-manual');
    seeds.set(user, await p.locator('#kc-totp-secret-key').innerText());
    await p.fill('#userLabel', 'Identidad temporal');
  }
  const first = await p.locator('#totp').isVisible();
  const left = 30000 - (Date.now() % 30000);
  if (left < 1800 || counters.get(user) === Math.floor(Date.now() / 30000))
    await p.waitForTimeout(left + 200);
  counters.set(user, Math.floor(Date.now() / 30000));
  await p.fill(first ? '#totp' : '#otp', otp(seeds.get(user)));
  await p.click(first ? '#saveTOTPBtn' : '#kc-login');
  await p.waitForURL(campus + '/');
}
async function api(p, body, path = '') {
  return await p.evaluate(
    async ({ body, path }) => {
      const res = await fetch(
        '/api/permisos' + path,
        body
          ? {
              method: 'POST',
              headers: { 'Content-Type': 'application/json', 'X-CSRF': body.csrf },
              body: JSON.stringify(body),
            }
          : {}
      );
      return [res.status, await res.json().catch(() => ({}))];
    },
    { body, path }
  );
}
async function view(p) {
  await p.goto(campus + endpoint + '/vista');
  await p.locator('#membership').waitFor();
  const [status, data] = await api(p);
  assert.equal(status, 200);
  return data;
}
async function checkWidth(p) {
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
}
async function confirm(p, trigger, path = '') {
  const response = p.waitForResponse(
    (r) => r.url() === campus + endpoint + path && r.request().method() === 'POST',
    { timeout: 80000 }
  );
  await trigger.click();
  await p.locator('#confirm button[value=ok]').click();
  const r = await response;
  assert.equal(r.status(), 200);
  await p.locator('#result').waitFor();
  return (await r.json()).result;
}
async function shot(p, name, mask) {
  await p.evaluate(() => document.fonts.ready);
  assert(
    await p.evaluate(() =>
      Array.from(document.images).every((img) => img.complete && img.naturalWidth > 0)
    )
  );
  await p.screenshot({
    path: '.local/tmp/identidad-' + name + '.png',
    fullPage: false,
    mask: mask.map((s) => p.locator(s)),
    maskColor: '#415159',
  });
}
async function enterprise(p) {
  emit('abrir dominio');
  await p.goto(campus + endpoint + '/directorio');
  await confirm(p, p.locator('#power button'), '/directorio');
  await p.locator('#ops').waitFor({ timeout: 220000 });
  await p.evaluate(() => window.scrollTo(0, 0));
  await checkWidth(p);
  await shot(p, 'directorio', ['#scope', '#receipt', '#values']);
  emit('suspender y reactivar cuenta ficticia');
  const process = (text) =>
    confirm(p, p.getByRole('button', { name: text, exact: true }), '/directorio');
  const auth = await process('Iniciar sesión de prueba');
  assert(auth.resultado.autorizado);
  const disabled = await process('Deshabilitar');
  assert(!disabled.resultado.habilitado);
  assert(!disabled.after.muestra.lectura);
  const revoked = await process('Revocar sesiones');
  assert.equal(revoked.resultado.activo, false);
  const enabled = await process('Habilitar');
  assert(enabled.resultado.habilitado);
  const closed = await process('Descartar entorno');
  assert.equal(closed.estado, 'cerrado');
}
// La vista de directorio refresca la sonda después de cada operación.
// Esperar el recibo y el refresco evita adelantar la intervención siguiente.
async function operation(p, label, write = false) {
  const trigger = p.getByRole('button', { name: label, exact: true });
  const posted = p.waitForResponse(
    (r) => r.url() === campus + endpoint + '/directorio' && r.request().method() === 'POST',
    { timeout: 80000 }
  );
  const refresh = p.waitForResponse(
    (r) => r.url() === campus + endpoint && r.request().method() === 'GET',
    { timeout: 85000 }
  );
  await trigger.click();
  if (write) await p.click('#confirm button[value=ok]');
  const response = await posted;
  assert.equal(response.status(), 200);
  const data = await response.json();
  await p.locator('#result').waitFor();
  await p.waitForFunction(
    ([label, clock]) => document.getElementById('receipt').innerText.startsWith(label + ' · ' + clock),
    [label, new Date(data.at).toISOString().replace('T', ' ').replace('Z', ' UTC')]
  );
  await (await refresh).finished();
  return data.result;
}

async function exercise(p, teacher, code) {
  emit(code + ' · preparar dominio');
  const start = Date.now();
  await p.click('nav a[href$="/directorio"]');
  await p.locator('#power button').waitFor();
  assert.match(await p.innerText('#health'), /sin iniciar/);
  assert.equal((await operation(p, 'Preparar dominio', true)).estado, 'preparando');
  await p.locator('#ops').waitFor({ timeout: 230000 });
  const ready = Date.now();
  let count = 0;
  async function act(label, write = false) {
    emit(code + ' · ' + label);
    const x = await operation(p, label, write);
    assert.equal(x.after.estado, 'activo');
    assert.equal(x.after.emitido, null);
    count++;
    return x;
  }
  const read = async (label) => (await act(label)).resultado;
  const change = async (label) => (await act(label, true)).resultado;
  const login = async (expected) => {
    const result = await change('Iniciar sesión de prueba');
    assert.equal(result.autorizado, expected);
    return result.http;
  };
  const access = async (expected) => {
    const value = await read('Consultar parte');
    assert.equal(value.lectura, expected);
    const shown = p.locator('#values dt').filter({ hasText: /^Lectura del parte$/ });
    assert.equal(await shown.count(), 3);
    const decisions = await shown.evaluateAll((nodes) =>
      nodes.map((n) => n.nextElementSibling.innerText)
    );
    assert.equal(decisions.filter((v) => v === (expected ? 'Sí' : 'No')).length >= 2, true);
    assert.equal((await p.innerText('#values')).includes('Consulta autorizada'), expected);
    return value;
  };
  const initial = await act('Estado');
  assert(
    initial.after.muestra.ldaps &&
      initial.resultado.activo &&
      initial.resultado.habilitado &&
      initial.resultado.miembro
  );
  assert.equal(initial.after.muestra.lectura, false);
  assert.equal((await read('Comprobar sesión')).activo, false);
  const first = await read('Auditoría');
  await login(true);
  assert((await access(true)).pertenece_al_grupo);
  emit(code + ' · lectura separada y denegación administrativa');
  await teacher.click('nav a[href$="/directorio"]');
  await teacher.locator('#ops').waitFor();
  assert.equal(await teacher.getByRole('button', { name: 'Deshabilitar' }).count(), 0);
  assert.equal((await operation(teacher, 'Consultar parte')).resultado.lectura, true);
  const [ok, scope] = await api(teacher);
  assert.equal(ok, 200);
  assert.equal(
    (
      await api(teacher, { csrf: scope.csrf, run: scope.run, operation: 'deshabilitar' }, '/directorio')
    )[0],
    403
  );
  let finding, remedy;
  if (code === 'IAM-01') {
    const loss = await change('Retirar del grupo');
    assert.equal(loss.grupo_samba, false);
    assert.equal(loss.grupo_keycloak, false);
    assert.equal((await read('Estado')).miembro, false);
    const residual = await access(false);
    assert(residual.token_activo && residual.habilitado && residual.pertenece_al_grupo === false);
    const restored = await change('Asignar');
    assert(restored.grupo_samba && restored.grupo_keycloak);
    finding =
      'Samba y Keycloak dejaron de incluir al usuario en el grupo. El token seguía activo pero se perdió la lectura del parte.';
    remedy =
      'Se repuso la pertenencia en ambas fuentes. Se verificó la lectura sin una segunda autenticación.';
  } else if (code === 'IAM-02') {
    assert.equal((await change('Deshabilitar')).habilitado, false);
    const prior = await access(false);
    const denied = await login(false);
    assert.equal(prior.habilitado, false);
    assert.equal((await change('Revocar sesiones')).activo, false);
    assert.equal((await read('Comprobar sesión')).activo, false);
    assert.equal((await change('Habilitar')).habilitado, true);
    await login(true);
    finding =
      'Cuenta inhabilitada y parte denegado. Token previo ' +
      (prior.token_activo ? 'activo' : 'inactivo') +
      '. El formulario devolvió HTTP ' +
      denied +
      ' sin autorizar otro ingreso.';
    remedy =
      'Se revocaron las sesiones y se comprobó inactividad antes de habilitar. Un ingreso nuevo recuperó el parte.';
  } else {
    const lost = await act('Interrumpir el directorio', true);
    assert.equal(lost.resultado.servicio, false);
    assert.equal(lost.after.muestra.ldaps, false);
    assert.equal((await access(false)).pertenece_al_grupo, null);
    const denied = await login(false);
    const rescue = await act('Comprobar rescate local', true);
    assert(
      rescue.resultado.rescate_local && !rescue.after.muestra.lectura && !rescue.after.muestra.ldaps
    );
    const up = await act('Recuperar el servicio', true);
    assert(up.resultado.servicio && up.after.muestra.ldaps);
    await login(true);
    await access(true);
    assert.equal((await change('Deshabilitar')).habilitado, false);
    await access(false);
    const restored = await act('Restaurar copia inicial', true);
    assert(restored.resultado.servicio && restored.after.muestra.ldaps);
    assert.equal((await read('Estado')).habilitado, true);
    await login(true);
    finding =
      'Sin LDAPS el parte quedó inaccesible y el ingreso respondió HTTP ' +
      denied +
      ' sin autorización. El rescate local siguió disponible sin devolver el privilegio.';
    remedy =
      'Se reinició el controlador y se verificó la lectura. En prueba separada se deshabilitó la cuenta y la copia inicial recuperó el estado y el acceso.';
  }
  const end = await access(true);
  assert(end.token_activo && end.habilitado && end.pertenece_al_grupo);
  assert.equal((await change('Revocar sesiones')).activo, false);
  await access(false);
  const totals = await read('Auditoría');
  assert(
    totals.autenticaciones_samba > 0 && totals.inicios > first.inicios && totals.cambios > first.cambios
  );
  if (code !== 'IAM-01') assert(totals.fallidos > first.fallidos);
  emit(code + ' · descartar');
  const closed = await operation(p, 'Descartar entorno', true);
  assert.equal(closed.estado, 'cerrado');
  await p.locator('#ops').waitFor({ state: 'hidden' });
  assert.match(await p.innerText('#health'), /cerrado/);
  const deltas = {
    ingresos: totals.inicios - first.inicios,
    fallidos: totals.fallidos - first.fallidos,
  };
  return {
    count,
    ready_ms: ready - start,
    duration_ms: Date.now() - start,
    ...deltas,
    notes: [
      [
        'Estado inicial',
        'LDAPS verificado. Cuenta habilitada y en el grupo. Sin sesión inicial. El primer ingreso permitió consultar el parte.',
      ],
      ['Evidencia', finding],
      [
        'Recuperación',
        remedy +
          ' Auditoría de Keycloak desde el inicio de esta prueba: ' +
          deltas.ingresos +
          ' ingresos y ' +
          deltas.fallidos +
          ' fallos. Sesión revocada y dominio descartado.',
      ],
    ],
  };
}

async function handover(p, teacher, code, notes, session) {
  emit(code + ' · expediente y cierre');
  await p.click('nav a[href="/"]');
  await p.click('nav a[href="#expediente"]');
  const record = p.locator('form[data-do=record]');
  await record.waitFor();
  assert.equal(await p.locator('#records article').count(), 0);
  const texts = [];
  for (const [field, body] of notes) {
    const text = code + ' · ' + body;
    await record.locator('[name=field]').selectOption(field);
    await record.locator('[name=owner]').selectOption('security');
    await record.locator('textarea').fill(text);
    await record.locator('button').click();
    await p.locator('#records').getByText(text, { exact: true }).waitFor();
    texts.push(text);
  }
  await p.click('nav a[href="#revision"]');
  const summary =
    code +
    ' · Acceso comprobado y luego retirado. Conservar la verificación de la cuenta y el grupo antes de autorizar una lectura.';
  await p.fill('form[data-do=deliver] textarea', summary);
  p.once('dialog', (dialog) => dialog.accept());
  await p.click('form[data-do=deliver] button');
  await p.getByText('Secuencia del ejercicio', { exact: true }).waitFor();
  assert.equal(await p.locator('form[data-do=rubric]').count(), 0);
  emit(code + ' · evaluación con identidad independiente');
  await teacher.click('nav a[href="/"]');
  await teacher.click('nav a[href="#revision"]');
  const rubric = teacher.locator('form[data-do=rubric]');
  await rubric.waitFor();
  assert.equal(await rubric.locator('select').count(), 12);
  assert((await teacher.innerText('main')).includes(texts[1]));
  const scores = [3, 4, 3, 4, 2, 3, 3, 3, 4, 4, 3, 2];
  for (const [i, value] of scores.entries())
    await rubric.locator('[name=m' + i + ']').selectOption(String(value));
  const feedback =
    code +
    ' · Evaluación sintética del circuito. Revisar el alcance de la revocación y los límites del control de lectura.';
  await rubric.locator('textarea').fill(feedback);
  await rubric.locator('button').click();
  await teacher.getByText('Revisión docente registrada', { exact: true }).waitFor();
  await p.reload();
  await p.getByText(feedback, { exact: true }).waitFor();
  const downloaded = p.waitForEvent('download');
  await p.click('a[href="/api/handover"]');
  const stream = await (await downloaded).createReadStream();
  const chunks = [];
  for await (const chunk of stream) chunks.push(chunk);
  const report = JSON.parse(Buffer.concat(chunks));
  assert.equal(report.run, session.run);
  assert.equal(report.by, session.participant);
  assert.equal(report.next, summary);
  assert.deepEqual(
    report.records.map((x) => x.text),
    texts
  );
  assert(report.records.every((row) => row.run === session.run && row.by === session.participant));
  assert.notEqual(report.review.by, report.by);
  assert.deepEqual(report.review.marks, scores);
  assert.equal(report.review.feedback, feedback);
  const [denied] = await api(
    p,
    { csrf: session.csrf, operation: 'iniciar', run: session.run },
    '/directorio'
  );
  assert.equal(denied, 409);
}
async function threeCases(p, teacher, users) {
  const start = Date.now(),
    books = new Set();
  for (const index of [1, 2, 3]) {
    const code = 'IAM-0' + index;
    if (index > 1) assert.equal(JSON.parse((await input.next()).value).index, index);
    emit(code + ' · acceso federado');
    for (const [page, user] of [
      [p, 'ensayo-seg'],
      [teacher, 'ensayo-ops'],
    ]) {
      if (index === 1) await login(page, user, users[user]);
      else if (page === p && Date.now() - start > 150000) await login(page, user, users[user], true);
      else {
        await page.goto(campus + '/auth/login');
        await page.waitForURL(campus + '/');
        assert.equal(await page.locator('#password').count(), 0);
      }
      await page.locator('#enter').waitFor();
      await view(page);
    }
    const [ok, session] = await api(p);
    assert.equal(ok, 200);
    assert(session.admin && session.recent && !books.has(session.run));
    books.add(session.run);
    const { notes, ...stats } = await exercise(p, teacher, code);
    await handover(p, teacher, code, notes, session);
    for (const page of [p, teacher]) {
      if (index === 3) {
        await page.click('#leave');
        await page.getByText('Sesión cerrada.', { exact: true }).waitFor();
        assert.equal((await api(page))[0], 401);
      }
      await page.goto('about:blank');
    }
    assert.equal(errors, 0);
    send({ fin: index, code, ...stats, cerrado: true, firma: 12, expediente: 3, errores: errors });
  }
}
(async () => {
  const browser = await chromium.launch({ headless: true, args: ['--disable-background-networking'] });
  try {
    const student = await open(browser),
      manager = await open(browser);
    const { users, iam } = JSON.parse((await input.next()).value);
    if (iam) return await threeCases(manager, student, users);
    const user = 'ensayo-ops',
      admin = 'ensayo-seg';
    emit('primer ingreso y alta OTP');
    await login(student, user, users[user]);
    const original = await view(student);
    assert(original.recent && !original.admin);
    const [denied] = await api(student, {
      ...original,
      operation: 'suspender',
      target: original.participant,
    });
    assert.equal(denied, 403);
    emit('administración independiente');
    await login(manager, admin, users[admin]);
    const manager1 = await view(manager);
    assert(manager1.recent && manager1.admin);
    for (const operation of ['alta', 'recuperación']) {
      emit('autorización local de ' + operation);
      await manager.click('#refresh');
      await manager.waitForFunction(
        (op) => document.getElementById('description').textContent.includes(op),
        operation
      );
      await confirm(manager, manager.locator('#approve'), '/autorizar');
      send({ pedido: operation });
      assert(JSON.parse((await input.next()).value).confirmed);
    }
    await student.waitForTimeout(13200);
    assert.equal((await api(student))[0], 200);
    send({ fin: 1, alta: 2, denegado: denied });
    const next = JSON.parse((await input.next()).value);
    emit('segunda práctica con SSO');
    for (const p of [student, manager]) {
      await p.goto(campus + '/auth/login');
      await p.waitForURL(campus + '/');
      assert.equal(await p.locator('#password').count(), 0);
    }
    const now = await view(student);
    assert.notEqual(now.run, original.run);
    assert.equal(now.participant, original.participant);
    const authorized = await view(manager);
    assert.equal(
      (
        await api(manager, {
          ...authorized,
          operation: 'suspender',
          run: original.run,
          target: now.participant,
        })
      )[0],
      403
    );
    emit('selección gráfica');
    await manager.fill('#Target', now.participant);
    await manager.click('#consult');
    await manager.locator('#roles').waitFor();
    await manager.evaluate(() => window.scrollTo(0, 0));
    await shot(manager, 'permisos', [
      '#scope',
      '#receipt',
      '#values',
      '#Target',
      '#detail',
      '#participant',
    ]);
    for (const width of [1280, 768, 390]) {
      await manager.setViewportSize({ width, height: 800 });
      await checkWidth(manager);
    }
    await manager.setViewportSize({ width: 1392, height: 1040 });
    await manager.locator('input[value=controller]').uncheck();
    await manager.locator('input[value=ground]').check();
    const grant = await confirm(manager, manager.locator('#assignRoles'));
    assert.deepEqual(grant.after.roles, ['ground']);
    assert.equal((await api(student))[0], 401);
    emit('revocación y reingreso con segundo factor');
    await student.goto(campus + '/auth/login');
    await student.waitForURL(campus + '/?error=permiso');
    await student.waitForTimeout(1100);
    await login(student, user, users[user], true);
    const actual = await view(student);
    assert.deepEqual(actual.roles, ['Ingeniería terrestre']);
    assert.equal(actual.access['Emisión de mandos'], 'Sin autorización');
    assert.equal((await confirm(manager, manager.locator('#withdraw'))).revoked >= 1, true);
    assert.equal((await api(student))[0], 401);
    if (next.domain) await enterprise(manager);
    const [logout] = await api(manager, { csrf: authorized.csrf }, '/../logout');
    assert.equal(logout, 200);
    assert.equal((await api(manager))[0], 401);
    assert.equal(errors, 0);
    send({ fin: 2, SSO: 2, denegado: 403, retirada: 401, logout, errores: errors });
  } catch (e) {
    send({ error: e.name, step, line: (e.stack.match(/validar_identidad9.cjs:(\d+):/) || [])[1] });
    process.exitCode = 1;
  } finally {
    await browser.close();
    process.stdin.destroy();
  }
})();
