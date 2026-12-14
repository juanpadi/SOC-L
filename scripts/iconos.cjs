'use strict';

// Uso desde la raíz del proyecto: node scripts/iconos.cjs [--check]
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const root = path.resolve(__dirname, '..');
const brand = path.join(root, 'socl/ui/brand');
const local = path.join(root, '.local');
process.env.PLAYWRIGHT_BROWSERS_PATH ??= path.join(local, 'browsers');
process.env.TEMP = process.env.TMP = process.env.TMPDIR = path.join(local, 'tmp');
fs.mkdirSync(process.env.TEMP, { recursive: true });
const { chromium } = require('playwright');

// ICO admite una imagen PNG con transparencia por cada entrada del directorio.
function ico(png, sizes) {
  const header = Buffer.alloc(6 + 16 * sizes.length);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(sizes.length, 4);
  let offset = header.length;
  sizes.forEach((size, index) => {
    const pos = 6 + index * 16;
    header[pos] = header[pos + 1] = size;
    header.writeUInt16LE(1, pos + 4);
    header.writeUInt16LE(32, pos + 6);
    header.writeUInt32LE(png[size].length, pos + 8);
    header.writeUInt32LE(offset, pos + 12);
    offset += png[size].length;
  });
  return Buffer.concat([header, ...sizes.map((size) => png[size])]);
}

async function render({ svg, sizes }) {
  const doc = new DOMParser().parseFromString(svg, 'image/svg+xml');
  const { width, height } = doc.documentElement.viewBox.baseVal;
  const image = new Image();
  image.src = 'data:image/svg+xml,' + encodeURIComponent(svg);
  await image.decode();
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const result = {};
  for (const size of sizes) {
    canvas.width = canvas.height = size;
    const scale = size / Math.max(width, height);
    const w = width * scale;
    const h = height * scale;
    ctx.drawImage(image, (size - w) / 2, (size - h) / 2, w, h);
    result[size] = canvas.toDataURL('image/png').split(',')[1];
  }
  return result;
}

async function main() {
  const check = process.argv[2] === '--check';
  if (process.argv.length !== (check ? 3 : 2)) throw Error('Uso: node scripts/iconos.cjs [--check]');
  function publish(file, data) {
    if (fs.existsSync(file) && fs.readFileSync(file).equals(data)) return;
    if (check)
      throw Error(path.relative(root, file) + ' requiere regeneración con node scripts/iconos.cjs');
    fs.writeFileSync(file, data);
  }
  const svg = fs.readFileSync(path.join(brand, 'austral.svg'), 'utf8');
  const sizes = [16, 32, 48];
  const browser = await chromium.launch({ args: ['--disable-gpu'] });
  try {
    const page = await browser.newPage();
    const png = await page.evaluate(render, { svg, sizes: [...sizes, 180] });
    for (const size of Object.keys(png)) png[size] = Buffer.from(png[size], 'base64');
    const files = {
      'austral.ico': ico(png, sizes),
      'austral-32.png': png[32],
      'austral-180.png': png[180],
    };
    for (const [name, data] of Object.entries(files)) publish(path.join(brand, name), data);
  } finally {
    await browser.close();
  }

  // La galería también funciona desde disco. Todos los HTML llevan la misma versión del original.
  const version = createHash('sha256').update(svg).digest('hex').slice(0, 12);
  const pages = [
    'socl/ui/index.html',
    'socl/ui/mct.html',
    'austral/index.html',
    'austral/revision.html',
  ];
  for (const name of pages) {
    const file = path.join(root, name);
    const html = fs.readFileSync(file, 'utf8');
    const icons = /\/socl\/ui\/brand\/austral(?:\.svg|-(?:32|180)\.png)(?:\?v=[a-f0-9]+)?/g;
    const updated = html.replace(icons, (url) => url.split('?')[0] + '?v=' + version);
    publish(file, Buffer.from(updated));
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
