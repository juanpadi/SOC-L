'use strict';
// Cliente descartable de pruebas. Sólo tres direcciones de copias autorizadas.
const { chromium } = require('playwright');
const { login } = require('../../../scripts/sso.cjs');
const y = require('./ensayo.cjs');
const assert = require('node:assert/strict');
const puesto = 'http://127.0.0.10:8766';
const yamcs = 'http://127.0.0.9:18090';
const issuer = 'http://127.0.0.5:18082';
const names = process.argv.slice(2);
assert(names.length === 5 && names.every((n) => /^ensayo-6[a-z]+-[a-f0-9]{10}$/.test(n)));
const ctx = new Map();
const pages = new Map();
let browser;

async function enter(i, direct) {
  await ctx.get(i)?.close();
  const session = await browser.newContext({ serviceWorkers: 'block', locale: 'es-AR' });
  ctx.set(i, session);
  await session.route('**/*', (r) =>
    [puesto, yamcs, issuer].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort()
  );
  const page = await session.newPage();
  page.setDefaultTimeout(27000);
  await page.goto(direct ? yamcs : puesto + '/auth/login');
  await login(page, names[i], true);
  if (direct) {
    await page.waitForURL((url) => url.origin === yamcs);
    // Un intento directo sin pasar por el puesto no obtiene sesión autorizada.
    await page.waitForTimeout(2000);
    const result = await inspect(i);
    await page.close();
    return result;
  }
  await page.waitForURL((url) => url.origin === puesto && url.pathname === '/');
  const state = await read(i);
  assert(state.validation && state.centro.validation);
  await page.close();
  const official = await session.newPage();
  pages.set(i, official);
  const roles = await y.abrir(official);
  return { roles, access: await inspect(i) };
}

async function read(i) {
  const r = await ctx.get(i).request.get(puesto + '/api/state', { maxRedirects: 0 });
  assert.equal(r.status(), 200);
  return r.json();
}
async function probe(i, origin, path) {
  const r = await ctx.get(i).request.get(origin + path, { maxRedirects: 0 });
  const status = r.status();
  await r.dispose();
  return status;
}
async function inspect(i) {
  return {
    yamcs: await probe(i, yamcs, '/api/user'),
    archive: await probe(i, yamcs, '/api/archive/austral/packets?limit=1'),
    puesto: await probe(i, puesto, '/api/state'),
    mct: await probe(i, puesto, '/mct6'),
    after: await probe(i, yamcs, '/api/user'),
  };
}
async function action(i, body) {
  const s = await read(i);
  const res = await ctx.get(i).request.post(puesto + '/api/action', {
    data: { ...body, revision: s.revision },
    maxRedirects: 0,
    timeout: 60000,
    headers: { Origin: puesto, 'X-CSRF': s.csrf },
  });
  const status = res.status();
  await res.dispose();
  return { status };
}
async function command(i, code, args, renew) {
  assert(/^[A-Z_]+$/.test(code));
  const p = pages.get(i);
  if (renew && (await probe(i, yamcs, '/api/user')) === 401) await y.abrir(p);
  const r = await ctx
    .get(i)
    .request.post(yamcs + '/api/processors/austral/realtime/commands/Austral6/' + code, {
      data: { args },
      maxRedirects: 0,
      timeout: 12000,
    });
  const status = r.status();
  const result = status === 200 ? await r.json() : {};
  await r.dispose();
  return { status, queue: result.queue, command: result.commandName };
}
async function call({ op, user, code, args, renew, body }) {
  switch (op) {
    case 'login':
      return enter(user, false);
    case 'direct':
      return enter(user, true);
    case 'state':
      return inspect(user);
    case 'tc':
      return command(user, code, args, renew);
    case 'action':
      return action(user, body);
    case 'freeze':
      await pages.get(user).close();
      return { ok: true };
    default:
      throw Error('Función no admitida');
  }
}
async function main() {
  browser = await chromium.launch({ headless: true });
  try {
    const lines = require('node:readline').createInterface({ input: process.stdin });
    for await (const line of lines) {
      const input = JSON.parse(line);
      try {
        console.log(JSON.stringify(await call(input)));
      } catch (error) {
        // No se reenvían errores del navegador, contienen URI de retorno y parámetros de autenticación.
        const location = error.stack.split('\n').find((l) => l.includes('catalogo8.cjs'));
        console.log(JSON.stringify({ error: error.name, at: location?.match(/:\d+:\d+/)?.[0] || '' }));
        process.exitCode = 1;
        break;
      }
    }
  } finally {
    await browser.close();
  }
}
main().catch(() => {
  process.exitCode = 1;
});
