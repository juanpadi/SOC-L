'use strict';
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const input = require('node:readline').createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const read = async () => JSON.parse((await input.next()).value);
const send = (data) => console.log(JSON.stringify(data));
const endpoints = [
  ['zabbix', 'http://127.0.0.31:18083', '/zabbix.php?action=latest.view'],
  ['wazuh', 'http://127.0.0.32:18444', '/app/discover'],
];

async function trial(browser) {
  const { active, idle } = await read();
  const pages = await Promise.all(
    endpoints.map(async ([key, origin, path]) => {
      const url = new URL(active[key]);
      const rest = new URL(idle[key]);
      assert.equal(url.origin, origin);
      assert.equal(rest.origin, origin);
      const page = await browser.newPage({ serviceWorkers: 'block', locale: 'es-ES' });
      const spare = await browser.newContext({ serviceWorkers: 'block' });
      await page.route('**/*', (r) =>
        new URL(r.request().url()).origin === origin ? r.continue() : r.abort()
      );
      const issue = await spare.request.post(origin + '/_acceso', {
        data: rest.hash.slice(1),
        headers: { Origin: origin },
      });
      assert.equal(issue.status(), 200);
      const inactive = (await spare.cookies())[0].value;
      const open = async (link) => {
        assert.equal(new URL(link).origin, origin);
        await page.goto(link);
        await page.waitForURL(
          (loc) =>
            loc.pathname === path.split('?')[0] ||
            (key === 'wazuh' && loc.pathname === '/app/data-explorer/discover/')
        );
        if (key === 'zabbix') await page.goto(origin + path);
        else {
          await page.waitForFunction(() => document.body.innerText.includes('Discover'));
          const target = new URL(page.url());
          const state = new URLSearchParams(target.hash.split('?')[1]);
          state.set('_g', '(time:(from:now-1h,to:now))');
          target.hash = '/?' + state.toString();
          await page.goto(target.href);
          await page.reload();
        }
        return check();
      };
      const check = async () => {
        const pattern = key === 'zabbix' ? /Datos más recientes|Últimos datos/i : /presentacion\.txt/;
        await page.waitForFunction(
          (test) => new RegExp(test, 'i').test(document.body.innerText),
          pattern.source,
          { timeout: 45000 }
        );
        const html = await page.locator('body').innerText();
        return pattern.test(html) && (key === 'zabbix' || html.includes('550'));
      };
      assert(await open(url.href));
      return { open, key, check, page, origin, path, url: page.url(), spare, inactive };
    })
  );
  const start = performance.now();
  const elapsed = () => Math.floor((performance.now() - start) / 1000);
  for (const time of [0, 235, 470, 705, 925]) {
    if (time)
      await new Promise((resolve) => setTimeout(resolve, Math.max(0, (time - elapsed()) * 1000)));
    const checks = await Promise.all(
      pages.map(async (entry) => {
        if (time) await entry.page.reload({ waitUntil: 'domcontentloaded' });
        return entry.check();
      })
    );
    const out = { seconds: elapsed(), both: checks.every(Boolean) };
    if (time > 900)
      out.idle = await Promise.all(
        pages.map(async (entry) => {
          const response = await entry.spare.request.get(entry.origin + entry.path, {
            headers: { Cookie: 'socl8=' + entry.inactive },
            maxRedirects: 0,
          });
          assert((await response.text()).includes('Sesión vencida'));
          return response.status();
        })
      );
    send(out);
  }
  assert.equal(await read(), 'revocar');
  send({
    revoked: await Promise.all(
      pages.map(async (entry) =>
        (await entry.page.request.get(entry.origin + entry.path, { maxRedirects: 0 })).status()
      )
    ),
  });
  const fresh = await read();
  send({ reauth: await Promise.all(pages.map((entry) => entry.open(fresh[entry.key]))) });
}

(async () => {
  const browser = await chromium.launch({ headless: true, args: ['--disable-background-networking'] });
  try {
    await trial(browser);
  } finally {
    await browser.close();
    input.return();
    process.stdin.destroy();
  }
})().catch((e) => {
  send({ error: e.name });
  process.stdin.destroy();
  process.exitCode = 1;
});
