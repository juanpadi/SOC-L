const fs = require('node:fs');
const { createHash } = require('node:crypto');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { token, port } = JSON.parse(fs.readFileSync(0, 'utf8'));
const origin = 'http://127.0.0.1:' + port;

async function exercise() {
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width: 1600, height: 1000 },
      extraHTTPHeaders: { 'X-Ensayo': token },
    });
    await context.route('**/*', (route) =>
      new URL(route.request().url()).origin === origin ? route.continue() : route.abort()
    );
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (err) => errors.push(err.message));
    page.on('console', (message) => {
      if (message.type() === 'error') errors.push(message.text());
    });
    const started = performance.now();
    const source = await context.request.get(origin + '/api/ingenieria/yamcs', { timeout: 65000 });
    const elapsed_ms = Math.round(performance.now() - started);
    assert.equal(source.status(), 200);
    const {
      engine,
      packets,
      parameters,
      packet_bytes,
      compared,
      alarms,
      limits,
      last,
      commands,
      links,
      java,
      heap_after_bytes,
      sha256,
      xtce_sha256,
    } = await source.json();
    const thermal = alarms.filter((a) => a.id === 'TCS_BAT_A');
    assert.deepEqual(
      thermal.map((a) => a.level),
      ['WARNING', 'IN_LIMITS']
    );
    assert.equal(commands, 0);
    assert.equal(links, 0);
    assert.equal(limits.TCS_BAT_A, 'IN_LIMITS');
    assert(last.TCS_BAT_ISO && !last.TCS_BAT_ON && !last.FDIR_TCS_HOT);
    assert.equal(compared, packets * parameters);
    for (const [resource, want] of [
      ['xtce', xtce_sha256],
      ['binario', sha256],
    ]) {
      const response = await context.request.get(origin + '/api/ingenieria/' + resource);
      assert.equal(response.status(), 200);
      const data = await response.body();
      assert.equal(createHash('sha256').update(data).digest('hex'), want);
      if (resource === 'binario') assert.equal(data.length, packet_bytes * packets);
    }
    const evidence = {
      engine,
      packets,
      parameters,
      packet_bytes,
      compared,
      commands,
      links,
      java,
      heap_after_bytes,
      sha256,
      xtce_sha256,
      thermal,
      elapsed_ms,
    };
    const views = {};
    for (const group of ['TCS', 'ACT', 'EPS', 'registro', 'ADCS', 'OBC', 'COMMS', 'PAYLOAD', 'FDIR']) {
      await page.goto(origin + '/mct6?grupo=' + group);
      await page.waitForFunction(
        () => document.querySelector('#openmct-app') && window.openmct?.time?.getBounds(),
        null,
        { timeout: 12000 }
      );
      if (group !== 'registro') await page.waitForSelector('canvas', { timeout: 10000 });
      if (group === 'TCS') {
        await page.getByText('Batería · sonda A', { exact: true }).first().waitFor({ state: 'visible' });
        const box = await page.locator('.c-plot canvas').first().boundingBox();
        await page.mouse.move(box.x + box.width * 0.41, box.y + box.height * 0.5);
      }
      const details = await page.evaluate(async (group) => {
        const mct = window.openmct;
        const find = (key) => mct.objects.get({ namespace: 'austral', key });
        const obj = await find(group);
        const { start, end } = mct.time.getBounds();
        const bounds = { start, end };
        const fields = obj.composition || [obj.identifier];
        const series = {};
        for (const { key } of fields) {
          const channel = await find(key);
          const samples = await mct.telemetry.request(channel, { start, end });
          const peak = samples.reduce((a, b) => (b[key] > a[key] ? b : a), samples[0]);
          series[key] = {
            count: samples.length,
            first: samples[0]?.utc,
            last: samples.at(-1)?.utc,
            latest: samples.at(-1)?.[key],
            max: peak?.[key],
            at: peak?.[key] === undefined ? undefined : peak.seq,
            first_alarm: key === 'TCS_BAT_A' ? samples.find((s) => s[key] > 42)?.seq : undefined,
          };
        }
        return { type: obj.type, bounds, series, canvas: document.querySelectorAll('canvas').length };
      }, group);
      views[group] = details;
      for (const s of Object.values(details.series)) assert.equal(s.count, packets);
      if (group === 'TCS') {
        await page.waitForFunction(
          (peak) => document.body.innerText.includes(String(peak)),
          details.series.TCS_BAT_A.max
        );
      } else if (group === 'registro') {
        await page.waitForFunction(
          () =>
            document.body.innerText.includes('Recepción SIM') &&
            document.body.innerText.includes('Generación')
        );
      }
    }
    assert.equal(views.TCS.series.TCS_BAT_A.first_alarm, thermal[0].seq);
    assert.equal(views.TCS.series.TCS_BAT_A.latest, last.TCS_BAT_A);
    assert.equal(views.ACT.series.TCS_BAT_CMD.max, 0);
    assert.equal(views.ACT.series.TCS_BAT_ON.max, 1);
    assert.equal(views.ACT.series.EPS_W_BAT.latest, 0);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ ...evidence, views }));
  } finally {
    await browser.close();
  }
}

exercise().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
