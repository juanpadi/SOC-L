'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function run() {
  const { entry, dest } = JSON.parse(fs.readFileSync(0, 'utf8'));
  const { origin, hostname } = new URL(entry);
  assert.equal(hostname, '127.0.0.23');
  assert.equal(fs.realpathSync.native(dest), dest);
  assert.match(path.relative(process.cwd(), dest), /^\.local\\etapa8\\academia-[a-f0-9]{12}$/);
  const browser = await chromium.launch({ headless: true, args: ['--disable-background-networking'] });
  try {
    const context = await browser.newContext({
      viewport: { width: 1560, height: 950 },
      locale: 'es-AR',
      acceptDownloads: false,
    });
    await context.route('**/*', (r) =>
      new URL(r.request().url()).origin === origin ? r.continue() : r.abort()
    );
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    await page.goto(entry);
    await page.locator('#enter').waitFor();
    const lessons = await page.evaluate(() => window.ACADEMY.es);
    assert.equal(lessons.length, 20);
    for (const lesson of lessons) {
      await page.goto(origin + '/#academia/' + lesson.id);
      await page.getByRole('heading', { name: lesson.title, exact: true }).waitFor();
      await page.locator('article img').evaluate((img) => img.decode());
      const field = page.locator('#exam select');
      await field.selectOption(String((lesson.answer + 1) % lesson.options.length));
      await page.locator('#exam button').click();
      assert.match(await page.locator('#answer').innerText(), /intentarlo/);
      await field.selectOption(String(lesson.answer));
      await page.locator('#exam button').click();
      assert.equal(await page.locator('#answer').innerText(), 'Correcto. ' + lesson.feedback);
      await page.setViewportSize({ width: 390, height: 840 });
      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      assert(width <= 391, 'Desborde móvil de la lección ' + lesson.id);
      await page.setViewportSize({ width: 1560, height: 950 });
    }
    console.log('Veinte módulos con imagen y dos respuestas comprobadas por módulo.');
    async function screenshot(name) {
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: path.join(dest, name + '.png'), animations: 'disabled' });
    }
    await page.goto(origin + '/#expediente');
    await page.locator('[data-do="record"]').waitFor();
    await screenshot('expediente');
    await page.goto(origin + '/mct6?grupo=GENERAL');
    await page.waitForSelector('.c-plot canvas');
    await page.waitForTimeout(1000);
    await screenshot('mct');
    await page.goto(origin + '/meridiano#overview');
    for (const [area, name] of Object.entries({
      overview: 'mision',
      health: 'nave',
      planning: 'plan',
      commands: 'mando',
      shift: 'relevo',
    })) {
      const button = page.locator('#nav button[data-id="' + area + '"]');
      await button.click();
      await page.locator('#nav button[data-id="' + area + '"][aria-current="true"]').waitFor();
      await page.waitForTimeout(450);
      await screenshot(name);
    }
  } finally {
    await browser.close();
  }
}

run().catch((e) => {
  console.error(
    'No se completó la captura.',
    e.name,
    e.message.split('\n')[0].split('#')[0].slice(0, 100)
  );
  process.exitCode = 1;
});
