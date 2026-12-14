'use strict';
const crypto = require('node:crypto');
const { chromium } = require('playwright');
const readline = require('node:readline');
const origin = process.argv[2] === 'profesional' ? 'http://127.0.0.12' : 'http://127.0.0.6';
const idp = origin + ':18086';
const account = idp + '/realms/aula/account/';
const admin = idp + '/admin/aula/console/';
const send = (x) => console.log(JSON.stringify(x));
let step = 'inicio';
function otp(secret) {
  const bits = Array.from(secret.replaceAll(' ', '').toUpperCase(), (v) =>
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(v).toString(2).padStart(5, '0')
  ).join('');
  const k = Buffer.from(bits.match(/.{8}/g).map((x) => parseInt(x, 2)));
  const c = Buffer.alloc(8);
  c.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
  const hash = crypto.createHmac('sha1', k).update(c).digest();
  return String((hash.readUInt32BE(hash[19] & 15) & 0x7fffffff) % 1000000).padStart(6, '0');
}
async function login(page, url, user, password) {
  await page.goto(url);
  await page.waitForSelector('#username');
  if (!page.url().startsWith(idp + '/realms/aula/')) throw Error();
  await page.fill('#username', user);
  await page.fill('#password', password);
  await page.click('#kc-login');
  await page.waitForSelector('#totp');
  await page.click('#mode-manual');
  const secret = await page.locator('#kc-totp-secret-key').innerText();
  const left = 30000 - (Date.now() % 30000);
  if (left < 2200) await page.waitForTimeout(left + 200);
  await page.fill('#userLabel', 'Aula SOCL');
  await page.fill('#totp', otp(secret));
  await page.click('#saveTOTPBtn');
  if (url === origin + ':18087/entrar') {
    await page.waitForURL((u) => u.origin === origin + ':18087' && u.pathname === '/retorno');
    await page.getByText('Sesión de ingeniería confirmada.', { exact: false }).waitFor();
  } else await page.waitForURL((u) => u.origin === idp && u.pathname === new URL(url).pathname);
}
async function state(page) {
  const html = await page
    .locator('body')
    .innerText()
    .catch(() => '');
  const words = [
    'Sign out',
    'Sign out all',
    'Sessions',
    'Enabled',
    'Disabled',
    'Users',
    'Not found',
    'Unauthorized',
    'Forbidden',
    'access',
    'roles',
    'Something went wrong',
    'Reset password',
  ];
  send({
    step,
    words: words.filter((w) => html.includes(w)),
    parts: await page.locator('[data-testid]').evaluateAll((nodes) =>
      nodes
        .map((n) => n.dataset.testid)
        .filter((s) => s.match(/enable|sign.out|session|disable/))
        .slice(-6)
    ),
  });
}
(async () => {
  const lines = readline.createInterface({ input: process.stdin })[Symbol.asyncIterator]();
  const d = JSON.parse((await lines.next()).value);
  const browser = await chromium.launch({ headless: true, args: ['--disable-background-networking'] });
  const make = async () => {
    const p = await browser.newPage({ locale: 'en-US', serviceWorkers: 'block' });
    await p.route('**/*', (r) =>
      [idp, origin + ':18087'].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort()
    );
    p.setDefaultTimeout(16000);
    return p;
  };
  const page = await make(),
    target = await make(),
    engineer = await make();
  try {
    if (d.onlyTarget && origin === 'http://127.0.0.12') {
      step = 'inicio de práctica';
      await login(target, account, 'prueba-estacion', d.op);
      send({ target: true });
      return;
    }
    step = 'ingenieria';
    await login(engineer, origin + ':18087/entrar', 'prueba-ingenieria', d.epwd);
    send({ engineer: true });
    if (d.waitEngineering && (await lines.next()).value !== 'continue') throw Error();
    if (d.engineeringOnly) {
      return;
    }
    step = 'operador';
    await login(target, account, 'prueba-estacion', d.op);
    let denied = false;
    target.on('response', (r) => {
      if (r.url().startsWith(idp + '/admin/realms/aula') && r.status() === 403) denied = true;
    });
    await target.goto(admin);
    await target.waitForTimeout(1900);
    const forbidden = await target
      .getByText(/permission|privilege|access denied|forbidden/i)
      .first()
      .isVisible();
    send({ denied, forbidden });
    if (!denied && !forbidden) throw Error();
    send({ auth: true });
    if ((await lines.next()).value !== 'go') throw Error();
    step = 'administrador';
    await login(page, admin + '#/aula/users/' + d.user + '/sessions', d.name, d.password);
    await page.getByTestId('user-sessions-tab').click();
    step = 'revocar';
    const done = async (method, suffix) => {
      const response = page.waitForResponse(
        (r) =>
          r.url() === idp + '/admin/realms/aula/users/' + d.user + suffix &&
          r.request().method() === method
      );
      await page.getByTestId('confirm').click();
      const r = await response;
      send({ step, code: r.status() });
      if (!r.ok()) throw Error();
    };
    await page.getByRole('button', { name: /log out all|logout all|sign out all/i }).click();
    await done('POST', '/logout');
    await page.waitForTimeout(650);
    step = 'deshabilitar';
    await page.getByText('Enabled', { exact: true }).first().click();
    await done('PUT', '');
    step = 'verificar';
    await page.getByText('Disabled', { exact: true }).first().waitFor();
    if (d.evidence) {
      if (
        require('node:path').parse(d.evidence).root.toLowerCase() !==
          require('node:path').parse(__dirname).root.toLowerCase() ||
        !/^[a-z]:\\.*\\\.local\\etapa6\\tierra\\[0-9a-f]{32}\\consola\.png$/i.test(d.evidence)
      )
        throw Error();
      await page.screenshot({ path: d.evidence });
    }
    await target.goto(account);
    await target.waitForSelector('#username');
    send({ ended: true });
  } catch (e) {
    send({ step, error: e.name });
    await state(step === 'operador' ? target : page);
    process.exitCode = 1;
  } finally {
    await browser.close();
    process.stdin.destroy();
  }
})();
