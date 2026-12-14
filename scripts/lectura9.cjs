'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const output = process.argv[2];
const strict = process.argv[3] === 'validar';
const cover = process.argv[4] === 'inicio';
const hub = ['inicio', 'puestos', 'expediente', 'academia', 'manuales', 'revision'];
const meridiano = [
  'overview',
  'health',
  'planning',
  'stations',
  'commands',
  'procedures',
  'journal',
  'shift',
];
const profiles = [
  [1366, 768, 100, 'oscuro', 'normal'],
  [1366, 768, 200, 'claro', 'alto'],
  [768, 800, 200, 'turno', 'normal'],
  [390, 844, 200, 'oscuro', 'alto'],
  [320, 640, 100, 'claro', 'normal'],
  [1920, 1080, 125, 'turno', 'alto'],
];

function inspect() {
  const excess = document.documentElement.scrollWidth - innerWidth;
  const clipped = new Set(),
    small = new Set(),
    weak = new Set(),
    cut = new Set();
  const label = (e) =>
    e.localName +
    (e.id ? '#' + e.id : e.classList.length ? '.' + [...e.classList].join('.') : '') +
    (e.name ? '[' + e.name + ']' : '');
  const luminance = (s) => {
    const [r, g, b] = s
      .match(/\d+/g)
      .slice(0, 3)
      .map((x) => x / 255)
      .map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ctx = document.createElement('canvas').getContext('2d');
  let checked = 0,
    minText = 21,
    minField = 21,
    fields = 0;
  const active = document.querySelector('dialog[open]') || document.body;
  for (const el of active.querySelectorAll('*')) {
    if (
      !(el instanceof HTMLElement) ||
      !el.offsetWidth ||
      !el.offsetHeight ||
      el.matches('option,script,.sr9,.skip')
    )
      continue;
    const style = getComputedStyle(el);
    const target = el.matches('input:not([type=hidden]),textarea,select,summary,button,a');
    const direct = [...el.childNodes].some((n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
    if (!target && !direct) continue;
    if (
      el.clientWidth &&
      el.scrollWidth > el.clientWidth + 2 &&
      !['auto', 'scroll'].includes(style.overflowX) &&
      !el.matches('textarea,input,select')
    ) {
      clipped.add(label(el));
    }
    if (
      target &&
      !el.matches('a,[disabled],.interval') &&
      Math.min(el.offsetHeight, el.offsetWidth) < 24
    )
      small.add(label(el));
    if (el.matches('select') && el.selectedOptions.length) {
      ctx.font = style.font;
      const have = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - 17;
      if (
        ctx.measureText(el.selectedOptions[0].textContent).width > have + 2 &&
        (style.appearance !== 'base-select' ||
          el.scrollWidth > el.clientWidth + 2 ||
          el.clientHeight < 2 * parseFloat(style.lineHeight))
      )
        cut.add(label(el));
    }
    if (el.matches(':disabled') || (!direct && !el.matches('select,textarea,input:not([type=range])')))
      continue;
    let node = el;
    while (node && getComputedStyle(node).backgroundColor === 'rgba(0, 0, 0, 0)')
      node = node.parentElement;
    if (!node || !style.color.startsWith('rgb(')) continue;
    const bg = getComputedStyle(node).backgroundColor;
    if (!bg.startsWith('rgb(')) continue;
    const a = luminance(style.color),
      b = luminance(bg),
      contrast = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    checked++;
    minText = Math.min(minText, contrast);
    if (el.matches('select,textarea,input:not([type=range])')) {
      const edge = luminance(style.borderTopColor);
      minField = Math.min(minField, (Math.max(edge, b) + 0.05) / (Math.min(edge, b) + 0.05));
      fields++;
    }
    if (contrast < 4.5) weak.add(label(el) + ' ' + style.color + ' / ' + bg);
  }
  return {
    excess,
    clipped: [...clipped],
    small: [...small],
    weak: [...weak],
    cut: [...cut],
    checked,
    minText,
    minField,
    fields,
  };
}
async function auditCover(page, keys, rows) {
  const focusIs = (selector) =>
    page.evaluate((selector) => document.activeElement.matches(selector), selector);
  const press = async (selector) => {
    await page.focus(selector);
    await page.keyboard.press('Enter');
  };
  for (const [width, height, size, theme, contrast] of profiles) {
    const profile = [width, size, theme, contrast].join('-');
    await page.setViewportSize({ width, height });
    await press('[data-lectura]');
    await page.selectOption('dialog [name=size]', String(size));
    await page.selectOption('dialog [name=theme]', theme);
    await page.selectOption('dialog [name=contrast]', contrast);
    await page.keyboard.press('Escape');
    await page.waitForSelector('dialog', { state: 'detached' });
    keys['lectura-' + profile] = await focusIs('[data-lectura]');
    for (const name of [
      'inicio',
      'operaciones',
      'cyber',
      'practica',
      'biblioteca',
      'admin',
      'academia',
    ]) {
      const link = '[href="#' + name + '"]';
      await press('#menu a' + link);
      await page.waitForSelector('#menu a[aria-current]' + link);
      if (name === 'biblioteca')
        await page.waitForFunction(() => document.querySelector('#read')?.textContent.length > 120);
      if (await page.locator('#setup').count()) await press('#setup summary');
      await page.mouse.move(0, 0);
      await page.evaluate(() => document.fonts.ready);
      const row = { area: 'portada', name, profile, ...(await page.evaluate(inspect)) };
      rows.push(row);
      if (
        row.excess ||
        row.clipped.length ||
        row.weak.length ||
        row.small.length ||
        row.cut.length ||
        row.minField < 3
      )
        console.log(
          profile,
          name,
          row.excess,
          row.clipped.join(','),
          row.weak.join(','),
          row.small.join(','),
          row.cut.join(','),
          row.minField
        );
      if (width === 1366 && size === 100) {
        row.controls = 0;
        for (const role of [
          'link',
          'button',
          'checkbox',
          'radio',
          'textbox',
          'combobox',
          'spinbutton',
          'progressbar',
        ]) {
          const count = await page.getByRole(role).count();
          assert.equal(await page.getByRole(role, { name: /\S/ }).count(), count, name + ' ' + role);
          row.controls += count;
        }
      }
      if (await page.locator('#code').count()) {
        await page.locator('#code').evaluate((el) => el.scrollIntoView({ block: 'center' }));
      }
      await page.screenshot({ path: path.join(output, profile + '-' + name + '.png') });
    }
    await press('.rail a:nth-of-type(2)');
    await page.waitForSelector('.rail a:nth-of-type(2)[aria-current]');
    keys['modulo-' + profile] = await focusIs('#central');
    const lesson = page.url();
    await page.focus('#exam input:first-of-type');
    await page.keyboard.press('Space');
    await press('.saltar');
    keys['salto-' + profile] =
      (await focusIs('#central')) &&
      page.url() === lesson &&
      (await page.locator('#exam input:checked').count()) === 1;
  }
  console.log(
    'Controles con nombre',
    rows.reduce((n, x) => n + (x.controls || 0), 0)
  );
}
async function run() {
  const entry = fs.readFileSync(0, 'utf8'),
    org = new URL(entry).origin,
    origin = 'http://127.0.0.11:8768';
  assert(/^http:\/\/127\.0\.0\.17:\d+$/.test(org));
  const b = await chromium.launch();
  const rows = [],
    errors = [],
    keys = {};
  const write = () =>
    fs.writeFileSync(path.join(output, 'lectura.json'), JSON.stringify({ rows, keys, errors }, null, 2));
  try {
    const c = await b.newContext({
      locale: 'es-AR',
      reducedMotion: 'reduce',
      viewport: { width: 1366, height: 768 },
    });
    c.setDefaultTimeout(9000);
    c.on('page', (p) => p.on('pageerror', (e) => errors.push(e.name)));
    await c.route('**/*', (route) => {
      if ((cover ? [org] : [org, origin]).includes(new URL(route.request().url()).origin))
        return route.continue();
      errors.push('Origen no previsto');
      return route.abort();
    });
    const p = await c.newPage();
    await p.goto(entry);
    await p.waitForSelector('#menu [aria-current]');
    if (cover) {
      await auditCover(p, keys, rows);
    } else {
      await p.click('#menu a[href="#practica"]');
      await p.waitForSelector('#start:enabled');
      await p.selectOption('#code', 'NOM');
      await p.click('#start');
      await p.waitForSelector('#open:visible', { timeout: 30000 });
      const [page] = await Promise.all([c.waitForEvent('page'), p.click('#open')]);
      await page.waitForSelector('#enter');
      assert.equal(new URL(page.url()).origin, origin);
      const keyboard = page.keyboard;
      const press = async (selector, key = 'Enter') => {
        await page.focus(selector);
        await keyboard.press(key);
      };
      await page.goto(origin + '/meridiano#overview');
      await page.waitForSelector('#tendencia svg');
      await press('[data-act=step][data-id="60"]');
      await page.waitForFunction(
        () => document.querySelector('#elapsed9')?.textContent === 'T+00:01:00'
      );
      await page.goto(origin + '/');
      await page.waitForSelector('#enter');
      const isFocused = (q) => page.evaluate((q) => document.activeElement?.matches(q), q);
      const inView = () =>
        page.evaluate(() => {
          const el = document.activeElement;
          const b = el.getBoundingClientRect();
          return (
            el.matches(':focus-visible') &&
            el.contains(document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2))
          );
        });
      const tab = async (key, q) => {
        await keyboard.press(key);
        return (await isFocused(q)) && (await inView());
      };
      const modal = async (id) => {
        await press('[data-lectura]');
        await page.waitForSelector('dialog[open]');
        const focus = [(await isFocused('dialog [name=theme]')) && (await inView())];
        for (const selector of ['[name=size]', '[name=contrast]', 'button', '[name=theme]'])
          focus.push(await tab('Tab', 'dialog ' + selector));
        focus.push(await tab('Shift+Tab', 'dialog button'));
        await keyboard.press('Escape');
        await page.waitForSelector('dialog', { state: 'detached' });
        keys[id] = focus.every(Boolean) && (await isFocused('[data-lectura]')) && (await inView());
      };
      const check = async (area, name, profile) => {
        await page.mouse.move(0, 0);
        await page.evaluate(() => document.fonts.ready);
        const row = { area, name, profile, ...(await page.evaluate(inspect)) };
        rows.push(row);
        if (row.excess || row.clipped.length || row.weak.length || row.small.length || row.cut.length)
          console.log(
            profile,
            name,
            row.excess,
            row.clipped.join(','),
            row.weak.join(','),
            row.small.join(','),
            row.cut.join(',')
          );
        await page.screenshot({ path: path.join(output, profile + '-' + name + '.png') });
      };
      for (const [width, height, size, theme, contrast] of profiles) {
        await page.setViewportSize({ width, height });
        const profile = [width, size, theme, contrast].join('-');
        await press('[data-lectura]');
        await page.waitForSelector('dialog[open]');
        await page.selectOption('dialog [name=size]', String(size));
        await page.selectOption('dialog [name=theme]', theme);
        await page.selectOption('dialog [name=contrast]', contrast);
        await check('común', 'lectura', profile);
        await keyboard.press('Escape');
        await page.waitForSelector('dialog', { state: 'detached' });
        keys['retorno-' + profile] = await isFocused('[data-lectura]');
        await modal('hub-' + profile);
        for (const name of hub) {
          await press('nav a[href="#' + name + '"]');
          await page.waitForSelector('nav [aria-current][href="#' + name + '"]');
          await page.evaluate(() => window.scrollTo(0, 0));
          await check('hub', name, profile);
        }
        await page.goto(origin + '/meridiano#overview');
        await page.waitForSelector('#tendencia svg');
        await modal('meridiano-' + profile);
        assert.deepEqual(await page.evaluate(() => ({ ...document.documentElement.dataset })), {
          size: String(size),
          theme,
          contrast,
        });
        for (const name of meridiano) {
          if (name !== 'overview') await press('#nav button[data-id=' + name + ']');
          await page.waitForSelector('#nav [aria-current=true][data-id=' + name + ']');
          if (name === 'overview') {
            const rows = await page.locator('.event9 time').evaluateAll((times) =>
              times.map((time) => {
                const r = document.createRange();
                r.selectNodeContents(time);
                return r.getClientRects().length;
              })
            );
            assert(
              rows.length > 0 && rows.every((count) => count === 1),
              'La hora UTC se partió en ' + profile
            );
          }
          if (name === 'health') await page.waitForSelector('#plot svg');
          await check('puesto', name, profile);
          if (name === 'commands') {
            const command = page.locator('select[name=command]');
            await command.scrollIntoViewIfNeeded();
            await page.screenshot({ path: path.join(output, profile + '-catalogo.png') });
          }
        }
        await page.goto(origin + '/');
        await page.waitForSelector('#enter');
        write();
      }
      await page.setViewportSize({ width: 1366, height: 768 });
      await press('nav a[href="#expediente"]');
      await page.waitForSelector('form[data-do=record]');
      await page.fill('form[data-do=record] textarea', 'Borrador de contraste');
      await press('.skip');
      await page.waitForTimeout(80);
      keys.salto =
        (await page.locator('form[data-do=record]').isVisible()) &&
        (await isFocused('main')) &&
        (await page.inputValue('form[data-do=record] textarea')) === 'Borrador de contraste';
      await page.goto(origin + '/meridiano#overview');
      await page.waitForSelector('#tendencia svg');
      await page.focus('#nav button[data-id=overview]');
      keys.flechas =
        (await tab('End', '#nav button[data-id=shift]')) &&
        (await tab('Home', '#nav button[data-id=overview]')) &&
        (await tab('ArrowRight', '#nav button[data-id=health]')) &&
        (await tab('ArrowLeft', '#nav button[data-id=overview]'));
      await press('[data-bus=TCS]');
      await page.waitForSelector('#plot svg');
      keys.vector =
        (await isFocused('main')) &&
        (await page.locator('.tabs [data-id=TCS][aria-current=true]').isVisible());
      await press('.skip');
      keys.saltoMision = (await isFocused('#main')) && page.url().endsWith('#health');
      await press('#nav button[data-id=planning]');
      keys.navegar = await isFocused('#main,#nav [aria-current=true]');
      const step = '[data-act=step][data-id="5"]';
      await press(step);
      await page.waitForFunction(() =>
        document.querySelector('#elapsed9')?.textContent.endsWith('01:05')
      );
      keys.avanzar = await isFocused(step);
      await press('#nav button[data-id=commands]');
      await page.waitForSelector('select[name=command]');
      await page.focus('select[name=command]');
      const previous = await page.inputValue('select[name=command]');
      if (
        await page.evaluate(() => getComputedStyle(document.activeElement).appearance === 'base-select')
      ) {
        await keyboard.press('Space');
        await page.waitForSelector('select[name=command]:open');
      }
      await keyboard.press('ArrowDown');
      if (await isFocused('option')) await keyboard.press('Enter');
      keys.mando =
        (await isFocused('select[name=command]')) &&
        (await inView()) &&
        (await page.inputValue('select[name=command]')) !== previous;
      await page.screenshot({ path: path.join(output, 'mando.png') });
      await page.goto(origin + '/');
      await page.click('#leave');
      await page.waitForSelector('#leave[hidden]', { state: 'attached' });
      await page.close();
      p.once('dialog', (d) => d.accept());
      await p.click('#stop');
      await p.waitForSelector('#start:enabled', { timeout: 30000 });
    }
    await p.click('#exit');
    await p.waitForSelector('h1:has-text("Inicio cerrado")');
    console.log(
      rows.length,
      'vistas. Contraste calculado en',
      rows.reduce((n, x) => n + x.checked, 0),
      'elementos. Mínimo de texto',
      Math.min(...rows.map((r) => r.minText)),
      'Mínimo de borde sobre relleno en',
      rows.reduce((n, x) => n + x.fields, 0),
      'campos',
      Math.min(...rows.map((r) => r.minField)),
      'Teclado',
      keys
    );
    await c.close();
    assert.deepEqual(errors, []);
    if (strict) {
      assert(Object.values(keys).every(Boolean), 'Foco o teclado');
      assert(
        rows.every(
          (r) =>
            r.checked > 0 &&
            r.minField >= 3 &&
            r.excess <= 1 &&
            !r.clipped.length &&
            !r.weak.length &&
            !r.small.length &&
            !r.cut.length
        ),
        'Anomalías de lectura. Consultá lectura.json.'
      );
    }
  } finally {
    write();
    await b.close();
  }
}
run().catch((e) => {
  console.error(e.message.replace(/#entrada=\S+/g, '[omitido]').slice(-440));
  process.exitCode = 1;
});
