'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const brand = path.resolve(__dirname, '../socl/ui/brand');
const svg = fs.readFileSync(path.join(brand, 'austral.svg'));
const version = createHash('sha256').update(svg).digest('hex').slice(0, 12);

// Comprobar los enlaces ya resueltos, también en el comparador que usa rutas relativas.
module.exports = async function checkIcons(page, origin, keycloak = false) {
  const links = await page
    .locator('link[rel*="icon"]')
    .evaluateAll((tags) => tags.map((tag) => [tag.rel, tag.href]));
  assert.equal(links.length, 3);
  const prefix = keycloak ? new URL('.', links[0][1]).href : origin + '/socl/ui/brand/';
  const suffix = keycloak ? '' : '?v=' + version;
  assert.equal(new URL(prefix).origin, origin);
  if (keycloak) assert.match(prefix, /\/login\/socl-austral-[a-f0-9]{12}\/$/);
  assert.deepEqual(links, [
    ['icon', prefix + 'austral-32.png' + suffix],
    ['icon', prefix + 'austral.svg' + suffix],
    ['apple-touch-icon', prefix + 'austral-180.png' + suffix],
  ]);
  for (const [, url] of links) {
    const file = path.basename(new URL(url).pathname);
    const response = await page.request.get(url, { maxRedirects: 0 });
    assert.equal(response.status(), 200, file);
    assert.deepEqual(await response.body(), fs.readFileSync(path.join(brand, file)), file);
  }
  if (keycloak) {
    const image = await page
      .locator('#kc-header-wrapper')
      .evaluate((el) => getComputedStyle(el, '::before').backgroundImage);
    assert.ok(image.includes(links[1][1]));
  }
};
