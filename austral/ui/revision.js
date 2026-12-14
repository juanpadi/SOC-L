'use strict';
const choices = [
  {
    id: 'a',
    name: 'Meridiano',
    detail: 'Seguimiento de pases',
    mision:
      'El planisferio reúne las tres estaciones y la traza completa. El margen de contacto queda junto a las lecturas.',
    historial:
      'La curva ocupa todo el ancho disponible junto a los extremos. Las pestañas mantienen a mano el resto de la misión.',
    acceso:
      'Las tres estaciones aparecen en el planisferio, con sus coordenadas al pie. El operador ingresa a la derecha.',
  },
  {
    id: 'b',
    name: 'Folio',
    detail: 'Relevo de turno',
    mision:
      'El parte sobre marfil destaca la estación, el tiempo restante y cuatro lecturas. El globo muestra un hemisferio.',
    historial:
      'La última lectura y los extremos se leen primero. La curva y las muestras se alinean como un parte impreso.',
    acceso:
      'La firma en tinta encabeza el formulario. El globo y las coordenadas ocupan la segunda columna.',
  },
  {
    id: 'c',
    name: 'Vector',
    detail: 'Diagnóstico de la nave',
    mision:
      'El esquema de ÑANDÚ-1 conecta cada lectura con su subsistema. El mapa cede espacio al diagrama de enlace.',
    historial:
      'Los ocho canales forman una columna de selección. La señal elegida queda entre el índice y sus extremos.',
    acceso:
      'El plano de la nave identifica la misión antes de ingresar. Las especificaciones acompañan al dibujo.',
  },
];
const moments = {
  mision: 'TM 0094   /   15:03:00 UTC   /   Nominal',
  historial: 'Temperatura   /   94 tramas   /   15:00–15:03 UTC',
  acceso: 'Consola local   /   Sin sesión iniciada',
};
const names = { mision: 'Misión', historial: 'Historial de telemetría', acceso: 'Acceso a la consola' };
const q = (s) => document.querySelector(s);
const modal = q('#zoom'),
  box = q('#imageBox');
const disk = location.protocol === 'file:';
const host = disk ? 'http://127.0.0.1:8787' : location.origin;
let active = 0,
  view = 'mision';
const source = (i) => `capturas/${choices[i].id}-${view}.png`;
const label = (i) => `${choices[i].id.toUpperCase()} · ${choices[i].name} / ${names[view]}`;
q('#start').textContent = disk
  ? 'Ejecutá Austral.cmd en la carpeta de SOCL antes de abrir un prototipo. Los enlaces usan el puerto local 8787.'
  : 'El servidor de Austral está activo. Elegí un prototipo para entrar.';
q('#choices').innerHTML = choices
  .map(
    ({ id, name, detail }, i) => `<article>
 <div class="head"><span class="letter">${id.toUpperCase()}</span><h2>${name}</h2><span class="task">${detail}</span></div>
 <button class="sheet" data-i="${i}" aria-haspopup="dialog"><img width="1600" height="1000" alt=""></button>
 <p></p><a class="open">Abrir prototipo ${id.toUpperCase()} <span aria-hidden="true">↗</span></a>
</article>`
  )
  .join('');
function update() {
  document
    .querySelectorAll('button[data-view]')
    .forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === view)));
  q('#moment').textContent = moments[view];
  document.querySelectorAll('article').forEach((el, i) => {
    el.querySelector('p').textContent = choices[i][view];
    el.querySelector('img').src = source(i);
    el.querySelector('img').alt = label(i);
    el.querySelector('.sheet').setAttribute('aria-label', 'Ampliar ' + label(i));
    el.querySelector('a').href =
      host + '/' + choices[i].id + (view === 'historial' ? '#historial/temp' : '');
  });
  if (modal.open) show(0);
}
function show(step) {
  active = (active + step + choices.length) % choices.length;
  q('#caption').textContent = label(active);
  q('#large').alt = label(active) + '. ' + choices[active][view];
  q('#large').src = source(active);
}
document.querySelectorAll('[data-view]').forEach(
  (b) =>
    (b.onclick = () => {
      view = b.dataset.view;
      update();
    })
);
document.querySelectorAll('.sheet').forEach(
  (b) =>
    (b.onclick = () => {
      active = Number(b.dataset.i);
      show(0);
      modal.showModal();
      box.scrollTo(0, 0);
    })
);
q('#scale').onclick = () => {
  const full = box.classList.toggle('full');
  q('#scale').textContent = full ? 'Ajustar' : 'Ver al 100 %';
  box.scrollTo(0, 0);
};
q('#prev').onclick = () => show(-1);
q('#next').onclick = () => show(1);
q('#close').onclick = () => modal.close();
modal.onkeydown = (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  if (e.target === box && box.classList.contains('full')) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    show(e.key === 'ArrowLeft' ? -1 : 1);
  }
};
update();
