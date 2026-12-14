'use strict';

// Sólo el piloto descartable. El canal de Playwright entrega vídeo en vivo.
// FFmpeg recibe los cuadros por tubería y recorta antes del primer archivo.
const assert = require('node:assert/strict');
const { randomBytes } = require('node:crypto');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

module.exports = (dir) => {
  const name = randomBytes(16).toString('hex') + '.webm';
  const size = { width: 1600, height: 1156 };
  const fps = 15;
  const rows = [];
  let current,
    encoder,
    result,
    failure,
    frame,
    timer,
    since,
    start,
    ownerVisible = false,
    total = 0;
  function prepare() {
    encoder = spawn(
      'ffmpeg',
      [
        '-nostdin',
        '-hide_banner',
        '-loglevel',
        'error',
        '-n',
        '-f',
        'mjpeg',
        '-framerate',
        String(fps),
        '-i',
        'pipe:0',
        '-an',
        '-vf',
        // El primer recibo procede de stat. Se excluye también el propietario
        // técnico de la copia Linux en esa toma, antes de llegar al disco.
        "crop=1600:900:0:256,drawbox=x=1016:y=854:w=512:h=46:color=0x020b10:t=fill:enable='lt(t,12)',crop=1600:884:0:16,pad=1600:900:0:8:color=0x020b10",
        '-c:v',
        'libvpx',
        '-deadline',
        'realtime',
        '-cpu-used',
        '5',
        '-threads',
        '2',
        '-b:v',
        '2400k',
        '-crf',
        '10',
        '-pix_fmt',
        'yuv420p',
        name,
      ],
      { cwd: dir, stdio: ['pipe', 'ignore', 'inherit'], windowsHide: true }
    );
    result = new Promise((resolve) => encoder.once('close', resolve));
    const error = () => {
      failure = Error('Codificador de la guía no disponible.');
    };
    encoder.on('error', error);
    encoder.stdin.on('error', error);
  }
  // La fuente sólo envía cambios. Sostenemos el último cuadro al ritmo del reloj real.
  function tick() {
    if (!frame || failure) return;
    const due = start + 1 + Math.floor(((performance.now() - since) * fps) / 1000);
    if (ownerVisible && due > 12 * fps) {
      failure = Error('La consulta de metadatos superó la ventana de privacidad.');
      return;
    }
    if (due - total > 2 * fps || encoder.stdin.writableLength > 12 * 1024 * 1024) {
      failure = Error('Demora de codificación.');
      return;
    }
    while (total < due) {
      encoder.stdin.write(frame);
      total++;
    }
  }
  async function publicArea(p) {
    assert(['http://127.0.0.10:8766/#consola', 'http://127.0.0.10:8766/#expediente'].includes(p.url()));
    assert(
      await p.evaluate(() => {
        const safe = ['header', 'nav', '#notice'].every(
          (q) => document.querySelector(q).getBoundingClientRect().bottom <= 240
        );
        return (
          safe &&
          !!document.querySelector('main #terminal, main form[data-do=record]') &&
          !/ensayo-|https?:\/\/|127\.0\.0\.|\S+@\S+|contraseña/i.test(
            document.querySelector('main').innerText
          )
        );
      })
    );
    const unixFile = await p.locator('#receipt pre').allTextContents();
    const stat = unixFile.some((line) => line.includes('Uid:'));
    if (stat) assert(total < 12 * fps && (await p.evaluate(() => scrollY === 0)));
    if (failure) throw failure;
    return stat;
  }
  async function open(p) {
    assert(!current);
    await p.setViewportSize(size);
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(240);
    await publicArea(p);
    if (!encoder) prepare();
    current = p;
    start = total;
    frame = null;
    await p.screencast.start({
      size,
      fps,
      quality: 91,
      onFrame: async (event) => {
        if (current !== p) return;
        if (
          event.viewportWidth !== size.width ||
          event.viewportHeight !== size.height ||
          !p.url().match(/^http:\/\/127\.0\.0\.10:8766\/#(?:consola|expediente)$/)
        ) {
          failure = Error('Encuadre fuera de ámbito.');
          return;
        }
        // El flujo nunca se escribe sin encuadre. Si cambia la página o el
        // formulario, se descarta el cuadro y no se publica el capítulo.
        try {
          ownerVisible = await publicArea(p);
        } catch {
          failure = Error('La vista dejó de ser publicable.');
          return;
        }
        if (current !== p || failure) return;
        if (!frame) since = performance.now();
        frame = event.data;
        tick();
      },
    });
    for (let i = 0; i < 40 && !frame && !failure; i++) await p.waitForTimeout(50);
    if (failure) throw failure;
    assert(frame);
    timer = setInterval(tick, 1000 / fps);
  }
  async function close() {
    clearInterval(timer);
    const p = current;
    current = null;
    if (!p) return;
    tick();
    frame = null;
    await p.screencast.stop();
    await publicArea(p);
    await p.setViewportSize({ width: 1600, height: 1000 });
  }
  async function say(ms, message) {
    await publicArea(current);
    tick();
    rows.push({ at: Math.round((1000 * total) / fps), ms, message });
    console.log('Lección 04 · tramo', rows.length);
    await current.waitForTimeout(ms + 400);
    await publicArea(current);
  }
  async function input(p, q, text) {
    assert.equal(current, p);
    await p.locator(q).pressSequentially(text, { delay: 28 });
    await p.waitForTimeout(470);
  }
  async function finish() {
    await close();
    encoder.stdin.end();
    assert.equal(await result, 0);
    assert(!failure && rows.length === 16);
    fs.writeFileSync(path.join(dir, 'guion0.json'), JSON.stringify({ name, rows }), { flag: 'wx' });
  }
  function abort() {
    clearInterval(timer);
    current = null;
    if (encoder && encoder.exitCode === null) encoder.kill();
  }
  return { open, close, say, input, finish, abort, active: (p) => p === current };
};
