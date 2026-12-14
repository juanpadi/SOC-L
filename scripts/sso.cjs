'use strict';
// Sólo usuarios descartables creados por admin.test_user en la carpeta privada de G.
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

function otp(secret) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  const bits = Array.from(secret.replaceAll(' ', '').toUpperCase(), (ch) => {
    const digit = alphabet.indexOf(ch);
    if (digit === -1) throw Error('Formato de alta OTP desconocido.');
    return digit.toString(2).padStart(5, '0');
  }).join('');
  const key = Buffer.from(bits.match(/.{8}/g).map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
  const h = crypto.createHmac('sha1', key).update(counter).digest();
  return String((h.readUInt32BE(h[19] & 15) & 0x7fffffff) % 1000000).padStart(6, '0');
}

async function login(page, user, restored = false) {
  const idp = restored ? 'http://127.0.0.5:18082' : 'http://127.0.0.4:18082';
  if (!/^ensayo-[a-z0-9-]{1,20}$/.test(user)) throw Error('Se exige identidad de ensayo.');
  const filename = path.resolve(__dirname, '../.local/identidad', user + '.json');
  if (
    require('node:path').parse(filename).root.toLowerCase() !==
      require('node:path').parse(__dirname).root.toLowerCase() ||
    fs.realpathSync.native(filename) !== filename
  )
    throw Error('Ruta insegura.');
  const data = JSON.parse(fs.readFileSync(filename, 'utf8'));
  const check = () => {
    const u = new URL(page.url());
    if (u.origin !== idp || !u.pathname.startsWith('/realms/socl/'))
      throw Error('Origen ajeno al ensayo.');
  };
  await page.waitForSelector('#username');
  check();
  await page.fill('#username', user);
  await page.fill('#password', data.password);
  await page.click('#kc-login');
  await page.waitForSelector('#totp, #otp');
  check();
  const first = await page.locator('#totp').isVisible();
  if (first) {
    await page.click('#mode-manual');
    data.seed = await page.locator('#kc-totp-secret-key').innerText();
    data.last = -1;
    await page.fill('#userLabel', 'Validacion temporal SOCL');
    fs.writeFileSync(filename, JSON.stringify(data));
  }
  if (!data.seed) throw Error('Falta alta OTP de ensayo.');
  const wait = 30000 - (Date.now() % 30000);
  if (wait < 1400 || data.last === Math.floor(Date.now() / 30000)) {
    await new Promise((resolve) => setTimeout(resolve, wait + 200));
  }
  check();
  data.last = Math.floor(Date.now() / 30000);
  fs.writeFileSync(filename, JSON.stringify(data));
  await page.fill(first ? '#totp' : '#otp', otp(data.seed));
  await page.click(first ? '#saveTOTPBtn' : '#kc-login');
}

module.exports = { login };
