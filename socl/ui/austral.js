/* Geometrías de trazo común. Todos los símbolos se acompañan de nombre visible. */
(() => {
  const paths = {
    inicio: 'M2 11 12 2l10 9 M5 9v12h5v-7h4v7h5V9',
    academia: 'M12 6C9 4 5 3 2 4v15q5-1 10 2 5-3 10-2V4q-5-1-10 2v15',
    operaciones: 'M3 6a10 10 0 0 0 15 14ZM10 14l7-7m-1-3q4 0 4 4m-4-7q7 0 7 7M9 17l-4 5h9l-1-3',
    cyber: 'M2 4h20v16H2z M6 9l3 3-3 3m6 0h5',
    practica: 'm2 7 10-5 10 5-10 5zm0 5 10 5 10-5M2 17l10 5 10-5',
    biblioteca: 'M3 4h4v16H3zm7 0h3v16h-3zm5 1 4-1 3 15-4 1z M3 8h4m3 8h3',
    admin:
      'M9 4l1-2h4l1 2 3 2 2-.2 2 4-2 2v2l2 2-2 3-3-1-2 2-1 2h-4l-1-2-2-2-3 1-2-3 2-2v-2l-2-2 2-4 2 .2z M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
    overview: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    health: 'M8 8h8v8H8zM2 9h4v6H2zm16 0h4v6h-4zM9 5q3 4 6 0m-3 12v4',
    planning: 'M3 5h18v16H3z M3 10h18M7 3v4m10-4v4m-10 7h2m3 0h2m3 0h1M7 17h2',
    stations: 'M10 21l2-11 2 11M8 17h8M7 6q-4 4 0 8m10-8q4 4 0 8M4 3q-7 7 0 14M20 3q7 7 0 14',
    commands: 'M7 20V4L3 8m4-4 4 4M17 4v16l-4-4m4 4 4-4',
    procedures: 'M4 2h11l5 5v15H4z M14 2v6h6M8 12h8m-8 5h8',
    journal: 'M5 4h14v18H5zM9 2h6v4H9zM8 11h8m-8 5h8',
    shift: 'M12 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M2 21v-2q0-5 6-5t6 5v2m1-17q6 3 1 8m1 3q5 0 5 6',
    security: 'M12 2 3 6v6q0 6 9 10 9-4 9-10V6zM9 12l2 2 4-5',
    arrow: 'M2 12h19m-7-7 7 7-7 7',
    light: 'M12 2a10 10 0 1 0 .01 0M12 2v20M15 5v14m3-12v10',
    tick: 'm3 12 6 6L21 5',
  };
  const icon = (k) =>
    `<svg aria-hidden="true" viewBox="0 0 24 24" class="austral-icon"><path d="${paths[k] || paths.overview}"/></svg>`;
  const options = {
    theme: { oscuro: 'Grafito industrial', turno: 'Guardia nocturna', claro: 'Luz diurna' },
    size: { 100: '100 %', 112: '112 %', 125: '125 %', 150: '150 %', 200: '200 %' },
    contrast: { normal: 'Estándar', alto: 'Alto' },
  };
  const root = document.documentElement;
  function apply(prefs) {
    for (const [k, opts] of Object.entries(options)) {
      const v = prefs?.[k];
      root.dataset[k] = Object.hasOwn(opts, v) ? v : Object.keys(opts)[0];
    }
  }
  try {
    apply(JSON.parse(localStorage.getItem('austral9')));
  } catch {
    apply();
  }
  function configure() {
    const d = document.createElement('dialog');
    d.className = 'reading';
    d.setAttribute('aria-labelledby', 'display-title');
    d.innerHTML =
      '<h2 id="display-title">Preferencias de lectura</h2>' +
      Object.keys(options)
        .map(
          (k, i) =>
            `<label>${['Iluminación', 'Tamaño de texto', 'Contraste'][i]}<select name="${k}">${Object.entries(
              options[k]
            )
              .map(
                ([v, n]) =>
                  `<option value="${v}" ${root.dataset[k] === v ? 'selected' : ''}>${n}</option>`
              )
              .join('')}</select></label>`
        )
        .join('') +
      '<button type="button">Listo</button>';
    d.onchange = () => {
      const data = Object.fromEntries(
        [...d.querySelectorAll('select')].map((el) => [el.name, el.value])
      );
      apply(data);
      try {
        localStorage.setItem('austral9', JSON.stringify(data));
      } catch {}
      window.dispatchEvent(new CustomEvent('lectura', { detail: data }));
    };
    d.querySelector('button').onclick = () => d.close();
    // En Chromium, Tab al final de un diálogo nativo puede ir a la barra del navegador.
    d.addEventListener('keydown', (e) => {
      if (e.key !== 'Tab') return;
      const first = d.querySelector('select');
      const last = d.querySelector('button');
      if (e.target === (e.shiftKey ? first : last)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
      }
    });
    document.body.append(d);
    d.onclose = () => d.remove();
    d.showModal();
  }
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-lectura]')) configure();
  });
  window.Austral = { icon, apply, configure };
})();
