'use strict';
const assert = require('node:assert/strict');
module.exports = async (p, shot, fit) => {
  await p.setViewportSize({ width: 1536, height: 900 });
  const hub = p.url();
  await p.goto(new URL('/meridiano#overview', hub).href);
  await p.waitForSelector('#tendencia svg');
  const action = (kind, n) => p.click('[data-act=' + kind + '][data-id="' + n + '"]');
  const state = () =>
    p.evaluate(async () => {
      const x = await (await fetch('/api/state')).json();
      return [x.t, x.speed, x.last.seq];
    });
  const waitSpeed = async (n) => p.waitForSelector('[data-act=speed].current[data-id="' + n + '"]');
  for (let i = 0; i < 2; i++) {
    await action('step', 60);
    await p.waitForFunction(
      (i) => document.querySelector('#clockbar')?.textContent.includes(i ? '00:02:00' : '00:01:00'),
      i
    );
    await p.waitForSelector('#tendencia svg');
  }
  await p.mouse.move(0, 0);
  await shot('meridiano', p);
  await p.locator('[data-bus=TCS]').click();
  await p.waitForSelector('#plot svg');
  await shot('nave', p);
  await p.click('#nav button[data-id=overview]');
  await p.waitForSelector('#tendencia svg');
  const before = await state();
  await action('speed', 1);
  await waitSpeed(1);
  const logs = await p.evaluate(async () => {
    const a = [],
      start = performance.now();
    while (performance.now() - start < 6700) {
      const v = document.querySelector('#elapsed9').textContent;
      if (v !== a.at(-1)) a.push(v);
      await new Promise((r) => setTimeout(r, 90));
    }
    return a;
  });
  console.log('1×', logs.join(' '));
  assert(logs.length >= 6);
  await action('speed', 0);
  await waitSpeed(0);
  const paused = await state();
  assert.equal(paused[0] - before[0], 5);
  assert.equal(paused[2] - before[2], 1);
  await p.waitForTimeout(1250);
  assert.deepEqual(await state(), paused);
  await action('speed', 5);
  await waitSpeed(5);
  await p.waitForTimeout(2400);
  await action('speed', 0);
  await waitSpeed(0);
  const fast = await state();
  assert(fast[0] >= paused[0] + 5);
  assert.equal((fast[0] - paused[0]) % 5, 0);
  console.log('Pasos, velocidad y TM', before, paused, fast);
  for (const width of [1280, 390, 768, 1920]) {
    await p.setViewportSize({ width, height: width === 390 ? 844 : 900 });
    for (const b of [
      'overview',
      'health',
      'planning',
      'stations',
      'commands',
      'procedures',
      'journal',
      'shift',
    ]) {
      await p.click('#nav button[data-id=' + b + ']');
      await p.waitForTimeout(100);
      await fit(p);
      if (width === 1920 && ['planning', 'commands', 'shift'].includes(b)) await shot(b, p);
      if (width === 390 && b === 'overview') await shot('misionmovil', p);
    }
  }
  await p.setViewportSize({ width: 1536, height: 900 });
  await p.goto(new URL('/mct6?grupo=TCS', hub).href);
  await p.waitForSelector('.c-plot canvas', { timeout: 27000 });
  await shot('mct', p);
  await p.click('#leer9');
  await p.selectOption('#muestra9', '1');
  await p.selectOption('#grupo9', 'Cruce');
  assert.match(await p.innerText('#lecturas9 tbody'), /TCS_BAT_A/);
  assert.match(await p.innerText('#lecturas9 tbody'), /°C/);
  assert.match(await p.innerText('#lecturas9 tbody'), /EPS_W_BAT/);
  await shot('correlacion', p);
  await p.keyboard.press('Escape');
  await p.goto(hub);
  await p.waitForSelector('#leave:visible');
};
