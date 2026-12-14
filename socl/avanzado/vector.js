/* Capa de lectura para ÑANDÚ-1. Los valores del puesto y el archivo se rotulan por separado. */
(() => {
  const unit = (p) => (p.unit === 'degC' ? '°C' : p.unit);
  const { icon } = Austral;
  const outline = () => {
    const series = [
      ['EPS', 'EPS_SOC', 13, 46, 177, 100],
      ['TCS', 'TCS_PACK', 13, 155, 198, 147],
      ['ADCS', 'ADCS_MODE', 13, 211, 192, 186],
      ['COMMS', 'COMMS_QUALITY', 363, 107, 250, 115],
      ['OBC', 'OBC_CPU', 363, 158, 259, 155],
      ['PAYLOAD', 'PAY_STATE', 363, 211, 246, 180],
    ];
    const wing = (x, y) =>
      `<g transform="translate(${x} ${y}) skewY(-14)"><rect y="0" width="139" height="65" fill="url(#solar)" stroke="#b5c8c9" stroke-width="1.2"/><path d="M0 2h139M0 63h139M0 32h139M46 0v65m2 0V0m44 0v65m2 0V0" stroke="#b6c7c9"/><path d="M4 4h130v57H4z" stroke="#6a8f9e" fill="none"/></g>`;
    const buses = series
      .map(([label, k, x, y, a, b]) => {
        const alert = Object.keys(S.alarms).some(
          (id) => S.alarms[id].active && id.startsWith((label === 'PAYLOAD' ? 'PAY' : label) + '_')
        );
        const onLeft = x === 13;
        return `<g class="callout" role="button" tabindex="0" aria-label="${label}, ${esc(C.parameters[k].label)} ${display(k)} ${esc(unit(C.parameters[k]))}. Ver subsistema" data-bus="${label}" transform="translate(${x},${y})"><title>${esc(C.parameters[k].label)} · ${display(k)} ${esc(unit(C.parameters[k]))}</title>
    <path d="M${onLeft ? 88 : 0} 0 H${onLeft ? 116 : -21} L${a - x} ${b - y}" fill="none" stroke="${alert ? '#ffa488' : '#98b8c4'}"/>
    <circle cx="${a - x}" cy="${b - y}" r="3" fill="${alert ? '#ffa488' : '#93dade'}"/>
    <path d="M0 -14H82L89 -7V14H0Z" stroke="#74949f" fill="#15242b"/>
    <path d="${alert ? 'M7 6L13 -6L19 6Z' : 'M8 -4h9v9H8Z'}" fill="${alert ? '#ff917d' : '#81cad2'}"/><text x="23" y="5" font-size="14" fill="#e1e9e8">${label}</text></g>`;
      })
      .join('');
    return `<svg class="vector9" viewBox="0 0 465 240" aria-label="ÑANDÚ-1 · Elegí un subsistema para abrir sus canales">
  <defs><pattern id="solar" width="11" height="8" patternUnits="userSpaceOnUse"><rect width="11" height="8" fill="#172f40" stroke="#4a758b" stroke-width=".55"/><path stroke="#34566b" d="M5 1v6"/></pattern>
  <pattern id="mesh" width="4" height="6" patternUnits="userSpaceOnUse"><path d="M0 6L4 0" stroke="#5b7479" stroke-width=".65"/></pattern></defs>
  <g fill="none" stroke="#adbec0" stroke-width="1.2"><path d="M145 120l175-45m-175 50L320 80m-162 38 10 8 10-12m109-29 12 8 11-12"/></g>
  ${wing(35, 111)}${wing(293, 52)}
  <g fill="#17262c" stroke="#c7d3d2" stroke-linejoin="round"><path d="M179 76l70-17 38 16v115l-69 18-39-17z"/><path fill="url(#mesh)" d="M221 96l62-16v105l-62 17z"/>
  <path d="M179 76l39 17 69-18M218 93v115M183 83l30 13v103l-30-13zM180 104l37 16 69-18m-106 62 37 16 68-17" fill="none"/>
  <path stroke-width="2" fill="none" d="M195 81l69-16m-30 1 37 13M182 91l7 3v87l-7-3zm43 5v103m53-115v103M188 72v-9m69 0V51m-6 1h12"/>
  <path d="M193 98l15 7v80l-15-7zM231 105l40-10v60l-40 10z" stroke="#79939b" fill="#203940"/>
  <path fill="url(#mesh)" stroke="#849ea6" d="M232 109l38-10v52l-38 10z"/>
  <path d="M236 174l29-8v17l-29 8zM193 79v-9l7-1 11 4v8l-7 2zM220 75v-9l18-5v8z"/>
  <path stroke="#adc5c8" d="M207 70l2-43 2 43M229 62l2-46 2 46m-3-23h3M188 90v95m92-95v95"/>
  <g stroke="#8fcbd0" fill="#12222e"><path d="M209 204v10q17 11 35 0v-12z"/><ellipse cx="226" cy="214" rx="17" ry="5"/><ellipse cx="226" cy="214" rx="10" ry="3"/></g>
  <path d="M192 95v86M241 179l19-5" stroke="#db9b45" stroke-width="2.2"/></g>
  ${buses}</svg>`;
  };
  const summary = (goal, statuses) => {
    const n = S.now,
      site = n.sites.find((x) => x.id === n.station),
      pass = S.contacts.find((x) => x.station === n.station && x.aos <= S.t && x.los >= S.t),
      next = S.contacts.find((x) => x.aos > S.t);
    const keys = ['EPS_SOC', 'TCS_PACK', 'OBC_CPU', 'COMMS_QUALITY', 'EPS_NET', 'PAY_CAPTURED'];
    const small = ['Batería', 'Carcasa', 'Proc. OBC', 'Enlace', 'Balance', 'Escenas'];
    const readings = ['TCS_BAT_A', 'TCS_BAT_B', 'TCS_CAM', 'EPS_SOC', 'ADCS_MODE'];
    const status = (k) => S.last.quality[k] || 'GOOD';
    const current = readings.map(
      (k) =>
        `<tr><td>${k}</td><td>${esc(C.parameters[k].label)}</td><td>${display(k)}</td><td>${esc(unit(C.parameters[k]))}</td><td class="${status(k) === 'GOOD' ? 'nom9' : 'critical'}">${esc(status(k))}</td></tr>`
    );
    const flags = Object.values(S.alarms).filter((x) => x.active);
    const signal = pass
      ? 'Tiempo restante de contacto'
      : next
        ? 'Hasta el próximo contacto'
        : 'Sin contacto previsto';
    const mode = `<div class="flight"><strong>${esc(V.OBC_MODE)}</strong><small>Modo recibido<br>TM ${S.last.seq}</small></div>`;
    const left = `<div class="row-top">${panel('Seguimiento orbital', map(true) + `<div class="geo9">${num(n.lat, 2)}° / ${num(n.lon, 2)}°　·　${n.sunlit ? 'Luz solar' : 'Eclipse'}　·　SGP4 ±50 min</div>`, '━ Pasada　┄ Prevista')}${panel('Ñandú-1 · Subsistemas', outline(), '')}</div>
   <div class="measures">${keys.map((k, i) => metric(small[i], display(k), unit(C.parameters[k]), status(k) !== 'GOOD' ? 'warn' : k === 'EPS_NET' ? (V[k] < 0 ? 'amber' : 'blue') : '')).join('')}</div>
   <div class="row-bottom">${panel('Evolución térmica  /  °C', '<div id="tendencia" aria-live="off">Consultando archivo…</div>', 'TCS')}${panel('Telemetría', table(['ID', 'Parámetro', 'Valor', 'Ud.', 'Calidad'], current), 'Puesto · #' + S.last.seq)}</div>`;
    const events = S.events
      .slice(-4)
      .reverse()
      .map(
        (e) =>
          `<div class="event9"><time>${utc(e.t)}</time><span class="${esc(e.severity)}">${esc(e.detail)}<small>${esc(e.kind)} · ${esc(e.ref || e.id)}</small></span></div>`
      )
      .join('');
    const right = `<div class="right9">${panel('Estado de misión', mode, flags.length ? '⚠ ' + flags.length + (flags.length === 1 ? ' activa' : ' activas') : '')}
   ${panel('Contacto actual', `<div class="ground9">${icon('operaciones')} ${site ? esc(site.name) + ' · ' + site.id : 'Sin estación'}</div>`)}
   ${panel(signal, `<strong class="timer9" data-end="${pass?.los ?? next?.aos ?? ''}">${pass ? dur(pass.los - S.t) : next ? dur(next.aos - S.t) : '—'}</strong>`, pass?.station || next?.station || '')}
   ${alarmTable()}${panel('Eventos de misión', (events || msg('Sin eventos.')) + button('go', 'Ver bitácora →', 'journal', 'tight'), 'UTC')}</div>`;
    return `<h1 class="sr9">Estado de misión</h1><div class="meridian"><div class="left9">${left}</div>${right}</div><div class="below9">${goal}${statuses}${panel('Ventanas de contacto', contacts(), 'Próximas 12 h · UTC')}</div>`;
  };
  function trend() {
    const el = $('#tendencia');
    if (!el) return;
    const snap = S;
    load('/api/history?keys=TCS_BAT_A,TCS_PACK')
      .then((d) => {
        if (!el.isConnected || snap.run !== d.run) return;
        const points = d.rows.filter((x) => x.seq <= snap.last.seq).slice(-120);
        if (!points.length) {
          el.textContent = 'Todavía no hay recepciones.';
          return;
        }
        const values = points
          .flatMap((r) =>
            ['TCS_BAT_A', 'TCS_PACK'].map((k) => (r.quality[k] === 'INVALID' ? NaN : r.values[k]))
          )
          .filter(Number.isFinite);
        if (!values.length) {
          el.textContent = 'Sin datos válidos en la ventana.';
          return;
        }
        const lower = Math.floor(Math.min(...values) - 1),
          upper = Math.ceil(Math.max(...values) + 1);
        const a = points[0].utc,
          b = points.at(-1).utc,
          xx = (p) => (a === b ? 264 : 50 + (415 * (p.utc - a)) / (b - a)),
          yy = (v) => 153 - (133 * (v - lower)) / (upper - lower);
        let body = Array.from(
          { length: 5 },
          (_, i) =>
            `<path d="M49 ${20 + i * 33.25}H466" stroke="var(--fine)"/><text x="39" y="${25 + i * 33.25}" text-anchor="end">${num(upper - (i * (upper - lower)) / 4, 1)}</text>`
        ).join('');
        if (upper > 42 && lower < 42)
          body += `<path d="M50 ${yy(42)}H465" stroke="var(--bad)" stroke-dasharray="4 3"/><text x="54" y="${yy(42) - 3}">42 · límite</text>`;
        for (const k of ['TCS_BAT_A', 'TCS_PACK']) {
          const color = k === 'TCS_PACK' ? 'var(--cyan)' : 'var(--amber)';
          let prev = null;
          for (const p of points) {
            const v = p.values[k];
            if (p.quality[k] === 'INVALID' || !Number.isFinite(v)) {
              prev = null;
              continue;
            }
            const x = xx(p),
              y = yy(v);
            if (prev && p.utc - prev.utc <= 5000)
              body += `<path d="M${xx(prev)} ${yy(prev.values[k])}L${x} ${y}" stroke="${color}" stroke-width="2.7"/>`;
            body += `<circle cx="${x}" cy="${y}" r="${points.length < 40 ? 3.8 : 1.6}" fill="${color}"><title>TM ${p.seq} · ${time(p.utc)} · ${k} · ${num(v, 2)} °C · ${esc(p.quality[k] || 'GOOD')}</title></circle>`;
            prev = p;
          }
        }
        el.innerHTML = `<svg viewBox="0 0 488 189" role="img" aria-label="Últimas ${points.length} muestras del archivo, en grados Celsius">${body}<text x="50" y="177">${time(a)}</text><text x="466" text-anchor="end" y="177">${a === b ? 'TM ' + points[0].seq : time(b)}</text></svg><div class="key9"><b>● Sonda A</b><span>● Carcasa</span>Archivo · ${points.length} TM</div>`;
      })
      .catch(() => {
        if (el.isConnected) el.textContent = 'No se pudo verificar el archivo.';
      });
  }
  function openBus(e) {
    const bus = e.target.closest('[data-bus]');
    if (!bus || (e.type === 'keydown' && !['Enter', ' '].includes(e.key))) return;
    e.preventDefault();
    sub = bus.dataset.bus;
    navigate('health');
  }
  document.addEventListener('click', openBus);
  document.addEventListener('keydown', openBus);
  window.Vector = { summary, trend, unit };
})();
