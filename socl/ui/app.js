'use strict';
const $ = (s) => document.querySelector(s);
const html = (sel, value) => {
  $(sel).innerHTML = value;
};
const icon = symbol;
const escapeText = (s) =>
  String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const pad = (n) => String(n).padStart(2, '0');
const number = (n, d = 2) => n.toFixed(d).replace('.', ',');
const time = (ms) => new Date(ms).toISOString().slice(11, 19);
const date = (ms) => new Date(ms).toISOString().slice(0, 10).split('-').reverse().join('/');
const duration = (s) => [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map(pad).join(':');
const stamp = (t) => S.epoch + t * 1000;
const bySite = (id) => S.geo.stations.find((g) => g.id === id);
const active = (w) => w.aos <= S.t && S.t < w.los;
const fields = {
  battery: ['Batería', '%', 'battery-charging', 2],
  temp: ['Temperatura', '°C', 'thermometer', 2],
  solar: ['Generación solar', 'W', 'sun', 1],
  load: ['Consumo', 'W', 'zap', 1],
  voltage: ['Tensión del bus', 'V', 'battery', 3],
  el: ['Elevación', '°', 'radio-tower', 2],
  range_km: ['Distancia oblicua', 'km', 'move-diagonal', 1],
  alt_km: ['Altitud', 'km', 'orbit', 2],
};
// Nombre completo, símbolo de la pestaña y rótulo compacto.
const pages = {
  mision: ['Misión', 'layout-dashboard', 'Misión'],
  salud: ['Salud de la nave', 'activity', 'Salud'],
  terreno: ['Segmento terreno', 'radio-tower', 'Estaciones'],
  orbita: ['Dinámica orbital', 'orbit', 'Órbita'],
  enlace: ['Comunicaciones', 'radio', 'Enlace'],
  eventos: ['Eventos y alarmas', 'bell', 'Eventos'],
  seguridad: ['Ciberseguridad', 'shield-check', 'Seguridad'],
  historial: ['Historial de telemetría', 'chart-no-axes-combined', 'Historial'],
};
const actions = {
  HEATER_FAULT: [
    'Simular falla',
    'El calefactor quedará trabado. La protección de ÑANDÚ-1 activará el modo seguro y abrirá la alarma THM-01.',
  ],
  SAFE: [
    'Activar modo seguro',
    'Se desconectará la carga útil del simulador y se abrirá una alarma operacional.',
  ],
  NOMINAL: [
    'Volver a nominal',
    'Se habilitará la carga útil. La alarma se cerrará cuando llegue la confirmación por telemetría.',
  ],
  ISOLATE: [
    'Aislar calefactor',
    'Se desconectará el circuito simulado del calefactor. La nave seguirá en modo seguro.',
  ],
  NEXT_PASS: [
    'Próximo pase',
    'El reloj avanzará hasta la siguiente adquisición de señal y quedará en pausa. Se integrará el estado durante el trayecto.',
  ],
};
let S,
  page = 'mision',
  parameter = 'battery',
  period = 'all',
  pending,
  toastTimer;
let task = false,
  loading = false,
  queued = false,
  connected = false,
  loggedOut = false;
let world,
  historyRows = [],
  historyTruncated,
  eventRows = [],
  listPage = 0;
const worldReady = fetch('/asset/world.json')
  .then((r) => r.json())
  .then((data) => {
    world = topojson.feature(data, data.objects.countries).features;
  });
const operator = () => S && S.user.role === 'operador';
function control(code, text, style = '', disabled = false, title = '') {
  return `<button class="${style}" data-command="${code}" ${disabled || !operator() || S.fault ? 'disabled' : ''}
      ${title ? `title="${title}" aria-label="${title}"` : ''}>${text}</button>`;
}
function navLink(id, i) {
  const [title, shape, label] = pages[id];
  return `<a class="nav" href="#${id}" title="${title}" aria-label="${title}">${layout.navIcons ? icon(shape) : ''}<span class="num">${pad(i + 1)}</span><span>${label}</span>${id === 'eventos' ? '<strong id="count"></strong>' : ''}</a>`;
}
function pill(text, style = '') {
  return `<span class="pill ${style}"><i class="dot"></i>${text}</span>`;
}
function head(title, name, more = '') {
  return `<div class="ph"><h2>${icon(name)}${title}</h2>${more}</div>`;
}
function row(label, value) {
  return `<div class="pair"><span>${label}</span><span class="mono">${value}</span></div>`;
}
function table(cols, rows, cl = '') {
  return `<div class="scroll ${cl}"><table><thead><tr>${cols.map((c) => `<th scope="col">${c}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
}
function stat(label, n, unit = '') {
  return `<div><span class="data-label">${label}</span><div class="value">${n} <small>${unit}</small></div></div>`;
}
function notify(message, error = false) {
  const n = $('#notice');
  n.textContent = message;
  n.hidden = false;
  n.classList.toggle('bad', error);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (n.hidden = true), 4000);
}
const pendingReads = new Set();
let ending = false;
async function api(path, payload) {
  if (ending && path !== 'logout') throw new Error('Cierre de sesión en curso.');
  if (payload) return requestApi(path, payload);
  const read = requestApi(path);
  pendingReads.add(read);
  try {
    return await read;
  } finally {
    pendingReads.delete(read);
  }
}
async function requestApi(path, payload) {
  const opt = { signal: AbortSignal.timeout(15000) };
  if (payload)
    Object.assign(opt, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF': S?.user.csrf || '' },
      body: JSON.stringify(payload),
    });
  const r = await fetch('/api/' + path, opt);
  if (!r.ok && path === 'login') {
    if (r.status === 401) throw new Error('Usuario o contraseña incorrectos.');
    if (r.status === 429) throw new Error('Demasiados intentos. Reintentá en un minuto.');
    throw new Error('No se pudo iniciar sesión. Intentá de nuevo.');
  }
  const obj = await r.json();
  if (r.status === 401) {
    signout();
    throw new Error(obj.error);
  }
  if (!r.ok) throw new Error(obj.error || 'Solicitud rechazada.');
  return obj;
}
const ssoMessages = new Map([
  ['error', 'No se pudo completar el ingreso con Keycloak. Volvé a intentarlo.'],
  ['unavailable', 'Keycloak no está disponible. Volvé a intentarlo en unos minutos.'],
  ['denied', 'Acceso denegado. Revisá tus permisos para este escenario.'],
]);
async function showLoginContext() {
  // Las tres propuestas del comparador sólo admiten la cuenta temporal local.
  const keycloak = $('#keycloakLogin');
  if (!keycloak) {
    $('#username').focus({ preventScroll: true });
    return;
  }
  const message = ssoMessages.get(new URLSearchParams(location.search).get('sso'));
  $('#ssoMessage').textContent = message || '';
  $('#ssoMessage').hidden = !message;
  if (message) history.replaceState(null, '', location.pathname + location.hash);
  const emergency = $('#emergency');
  emergency.open = keycloak.hidden;
  (keycloak.hidden ? $('#username') : keycloak).focus({ preventScroll: true });
  let scenario = 'No disponible';
  let sso = false;
  try {
    const response = await fetch('/api/context', {
      credentials: 'omit',
      cache: 'no-store',
      signal: AbortSignal.timeout(4000),
    });
    if (!response.ok) throw new Error();
    const data = await response.json();
    if (typeof data.scenario === 'string' && data.scenario.trim() && typeof data.sso === 'boolean') {
      scenario = data.scenario;
      sso = data.sso;
    }
  } catch {
    // Una falla del contexto público no debe impedir el ingreso local.
  }
  if (!loggedOut) return;
  $('#loginScenario').textContent = scenario;
  $('#loginHelp').textContent = sso
    ? 'Usá tu cuenta de Keycloak para acceder a los escenarios habilitados de SOC-L.'
    : 'Usá una cuenta local de este escenario.';
  const changeFocus = keycloak.hidden === sso;
  keycloak.hidden = !sso;
  $('#emergency summary').hidden = !sso;
  $('#login button').classList.toggle('primary', !sso);
  emergency.open = !sso;
  if (changeFocus) (sso ? keycloak : $('#username')).focus({ preventScroll: true });
  requestAnimationFrame(drawPlates);
}
function signout() {
  loggedOut = true;
  connected = false;
  S = null;
  historyRows = [];
  eventRows = [];
  $('#entry').hidden = false;
  $('#shell').hidden = true;
  $('#confirm').close();
  $('#login').reset();
  showLoginContext();
  html('#content', '');
  html('#authError', '');
  $('#notice').hidden = true;
  $('#attention').textContent = '';
  document.title = 'Acceso · ' + layout.title;
  requestAnimationFrame(drawPlates);
}
async function refresh(full = false) {
  if (loggedOut || ending) return;
  if (loading) {
    queued ||= full;
    return;
  }
  loading = true;
  try {
    const next = await api('state');
    if (loggedOut) return;
    const changed =
      full ||
      !S ||
      !connected ||
      (page === 'seguridad' && Math.floor(next.health.uptime / 5) !== Math.floor(S.health.uptime / 5)) ||
      next.t !== S.t ||
      next.rev !== S.rev ||
      next.counts.events !== S.counts.events ||
      next.fault !== S.fault;
    S = next;
    connected = true;
    if (!changed) return;
    const entering = $('#shell').hidden;
    $('#entry').hidden = true;
    $('#shell').hidden = false;
    if (entering) positionTab();
    showHeader();
    if (page === 'historial' || page === 'eventos' || page === 'seguridad') await loadRows();
    render();
  } catch (e) {
    connected = false;
    if (S) {
      $('#warning').textContent = 'Consola sin actualización. Acciones bloqueadas. ' + e.message;
      document.querySelectorAll('[data-command]').forEach((btn) => (btn.disabled = true));
      announceCondition();
    } else if (!loggedOut) {
      signout();
      $('#authError').textContent = e.message;
    }
  } finally {
    loading = false;
    if (queued) {
      queued = false;
      await refresh(true);
    }
  }
}
async function command(code, rev) {
  if (task || !connected) {
    notify('Esperá a que se restablezca la sesión.', true);
    return;
  }
  task = true;
  try {
    await api('action', { code, rev });
    if ((actions[code] && code !== 'HEATER_FAULT') || ['ACK', 'VERIFY'].includes(code))
      notify(
        { ACK: 'Alarma reconocida', VERIFY: 'Integridad verificada', NEXT_PASS: 'Pase adquirido' }[
          code
        ] || 'Telecomando ejecutado. Revisá la bitácora de verificación.'
      );
  } catch (e) {
    notify(e.message, true);
  } finally {
    task = false;
    await refresh(true);
  }
}
function propose(code) {
  if (!connected || task || !S) return;
  if (actions[code]) {
    pending = [code, S.rev];
    $('#confirmTitle').textContent = actions[code][0];
    $('#explain').textContent = actions[code][1];
    $('#confirm').returnValue = '';
    $('#confirm').showModal();
  } else command(code, S.rev);
}
function announceCondition() {
  const summary = [
    $('#warning').textContent.replace(/hace \d+:\d+:\d+\./, 'previamente.'),
    $('#alarm h2')?.textContent,
    $('#alarm p')?.textContent,
  ]
    .filter(Boolean)
    .join(' ');
  // No repetir la cuenta de segundos en la región de alerta.
  if (summary !== $('#attention').textContent) $('#attention').textContent = summary;
}
function showHeader() {
  const previous = document.activeElement;
  const scope = previous?.closest('#controls,#actions,#exercise,#alarm');

  const g = S.geo,
    tm = S.tm,
    a = S.alarm,
    rate = S.rate,
    site = bySite(g.link);
  html('#who', `${escapeText(S.user.name)}<small>${S.user.role}</small>`);
  html('#station', `${icon('radio')} ${site?.id || 'Sin enlace'}`);
  $('#station').title = site ? 'Estación en enlace · ' + site.name : 'Sin enlace';
  $('#rateText').textContent = rate ? rate + '×' : 'Pausa';
  html('#time', `<small>${date(S.now)}</small> ${time(S.now)} UTC`);
  html(
    '#controls',
    [
      ['PAUSE', 0, icon('pause'), 'Pausar'],
      ['RUN', 1, icon('play') + ' 1×', 'Tiempo real simulado'],
      ['X10', 10, '10×', 'Avanzar 10×'],
      ['X60', 60, '60×', 'Avanzar 60×'],
    ]
      .map(([code, n, label, title]) => control(code, label, n === rate ? 'active' : '', false, title))
      .join('')
  );
  html(
    '#actions',
    control('STEP60', icon('step-forward') + ' +60 s', '', '', 'Avanzar un minuto y pausar') +
      control('NEXT_PASS', icon('skip-forward') + ' Próximo pase')
  );
  html('#mode', pill((site ? '' : 'TM · ') + tm.mode, tm.mode === 'SAFE' ? 'bad' : site ? '' : 'warn'));
  html(
    '#exercise',
    operator()
      ? control(
          'HEATER_FAULT',
          icon('flask-conical') + ' Simular falla',
          '',
          !!a || !site,
          site ? 'Simular falla del calefactor' : 'Se necesita contacto para el ejercicio'
        )
      : '<small>Sesión de solo lectura</small>'
  );
  html('#count', a ? '1' : '');
  $('#count').parentElement.setAttribute(
    'aria-label',
    a ? 'Eventos y alarmas · 1 activa' : 'Eventos y alarmas'
  );
  $('#context').textContent =
    `Escenario ${S.scenario} / ${S.segment ? 'Segmento modular' : 'Simulador local'} · Sin radiofrecuencia`;
  html('#fresh', `TM ${String(tm.seq).padStart(4, '0')} <span>Edad ${S.t - tm.t} s</span>`);
  $('#fresh').title = `Última trama · ${date(tm.utc)} ${time(tm.utc)} UTC`;
  $('#controls')
    .querySelectorAll('button')
    .forEach((b) => b.setAttribute('aria-pressed', b.classList.contains('active')));
  $('#warning').textContent = [
    S.fault,
    S.health.free_bytes < 2 ** 30
      ? 'Queda menos de 1 GiB libre en la unidad del proyecto. Pausá el ejercicio.'
      : '',
    !site
      ? `Sin contacto. Última telemetría recibida en ${bySite(tm.station).name} hace ${duration(S.t - tm.t)}. Los telecomandos están bloqueados.`
      : '',
  ]
    .filter(Boolean)
    .join(' ');
  if (a) {
    const hot = tm.temp > 38 || tm.battery < 35;
    const [cmd, label, msg] = !a.ack
      ? ['ACK', 'Reconocer alarma', 'Registrá la recepción de la alarma antes de intervenir.']
      : !site
        ? ['NEXT_PASS', 'Próximo pase', 'Esperá la adquisición de señal para enviar el telecomando.']
        : tm.heater
          ? ['ISOLATE', 'Aislar calefactor', 'El calefactor consume 38 W. Aislalo antes del retorno.']
          : hot
            ? [
                'STEP60',
                'Avanzar 60 s',
                'Esperá una temperatura ≤38 °C y batería ≥35 %. Revisá la siguiente lectura.',
              ]
            : [
                'NOMINAL',
                'Volver a nominal',
                'Condiciones de retorno cumplidas. Confirmá el modo mediante telemetría.',
              ];
    html(
      '#alarm',
      `<div class="alarm-box"><div><h2>${icon('triangle-alert')} ${escapeText(a.cause)}</h2>
      <p>${a.ack ? `Reconocida por ${escapeText(a.ack)}. ` : ''}${msg}</p>
      <p class="mono">${number(tm.temp)} °C &nbsp; ${tm.load} W &nbsp; ${number(tm.battery)} %</p></div>${control(cmd, label, 'primary')}</div>`
    );
  } else html('#alarm', '');
  if (scope && previous.dataset.command) {
    const replacement = scope.querySelector(`[data-command="${previous.dataset.command}"]:enabled`);
    (replacement || $('#alarm button:enabled') || $('#main')).focus({ preventScroll: true });
  }
  announceCondition();
}
function navigation() {
  $('#notice').hidden = true;
  const [id, key] = location.hash.slice(1).split('/');
  page = Object.hasOwn(pages, id) ? id : 'mision';
  parameter = Object.hasOwn(fields, key) ? key : 'battery';
  listPage = 0;
  $('#nav')
    .querySelectorAll('a')
    .forEach((a) => {
      if (a.hash === '#' + page) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
  positionTab();
  window.scrollTo(0, 0);
}
function positionTab() {
  const nav = $('#nav'),
    current = nav.querySelector('[aria-current]');
  if (current && nav.scrollWidth > nav.clientWidth) {
    nav.scrollLeft = current.offsetLeft - nav.offsetLeft - (nav.clientWidth - current.offsetWidth) / 2;
  }
}
const severity = (e) => (e.severity === 'critical' ? 'bad' : e.severity === 'warn' ? 'warn' : '');
function detail(title, ico, values, foot = '') {
  return `<section class="panel detail">${head(title, ico)}<div class="list">${values.map((x) => row(...x)).join('')}</div>${foot}</section>`;
}
function sectionTitle() {
  const context = {
    salud: `TM ${S.tm.seq} · ${time(S.tm.utc)} UTC · ${S.tm.station}`,
    terreno: `${S.geo.stations.length} estaciones · Máscara 10°`,
    orbita: `T+${duration(S.t)} · ${S.geo.sunlit ? 'Iluminado' : 'Eclipse'}`,
    enlace: `${bySite(S.geo.link)?.name || 'Sin contacto'} · ${S.geo.link ? 'Enlace activo' : 'En espera'}`,
    eventos: `${S.alarm ? '1 alarma activa' : 'Sin alarmas activas'}`,
    seguridad: `${escapeText(S.user.name)} · ${S.user.role}`,
  };
  return `<div class="ancillary"><h1>${pages[page][0]}</h1><span>${context[page]}</span></div>`;
}
function spacecraft() {
  const m = S.tm,
    net = m.solar - m.load;
  return `<div class="grid health">
    <div class="channel-bank">${telemetry(['battery', 'voltage', 'solar', 'load', 'temp'])}
    <a class="channel-history" href="#historial">Historial de telemetría ${icon('arrow-right')}</a></div>
    <div class="station-data">
    ${detail('Subsistemas', 'cpu', [
      ['Modo confirmado', m.mode],
      ['Carga útil', m.mode === 'SAFE' ? 'Desconectada' : 'Activa'],
      ['Calefactor', m.heater ? '<span class="bad">Trabado</span>' : 'Sin consumo'],
      ['Balance en última TM', (net >= 0 ? '+' : '') + net + ' W'],
      ['Capacidad nominal', '96 Wh'],
      ['Iluminación en TM', m.sunlit ? 'Sol' : 'Eclipse'],
    ])}
    ${detail('Última recepción', 'radio', [
      ['Estación', bySite(m.station).name],
      ['UTC', date(m.utc) + ' ' + time(m.utc)],
      ['Edad', S.t - m.t + ' s'],
    ])}
    </div>
    <section class="panel span">${head('Protecciones de la nave', 'shield-check')}
      <div class="safeguards">
       <div><h3>Entrada en modo seguro</h3><p>Calefactor trabado, temperatura ≥ 45 °C o batería ≤ 25 %. La carga útil se desconecta.</p></div>
       <div><h3>Retorno a nominal</h3><p>Alarma reconocida, calefactor sin consumo, temperatura ≤ 38 °C y batería ≥ 35 %.</p></div>
       ${control('SAFE', icon('shield') + ' Activar modo seguro', '', !!S.alarm || !S.geo.link)}
      </div></section></div>`;
}
function ground() {
  const rows = S.geo.stations.map(
    (
      x
    ) => `<tr class="${S.geo.link === x.id ? 'live' : ''}"><td><b>${x.id}</b> ${x.name}</td><td>${number(x.lat, 1)}° / ${number(x.lon, 1)}°</td>
    <td>${number(x.el)}°</td><td>${number(x.az)}°</td><td>${number(x.range_km, 1)} km</td>
    <td>${S.geo.link === x.id ? pill('ENLACE') : x.visible ? 'Visible' : 'Bajo máscara'}</td></tr>`
  );
  return `<div class="grid terrain"><section class="panel span">${head('Estaciones simuladas', 'radio-tower')}
    ${table(['Estación', 'Latitud / longitud', 'Elevación', 'Azimut', 'Distancia', 'Estado'], rows)}
    <div class="bar">Se elige la estación visible con mayor elevación. Todos los ángulos son geométricos.</div>
    </section>${schedule(8)}</div>`;
}
function flight() {
  return `<div class="grid flight">${mapView()}${detail(
    'Modelo orbital',
    'orbit',
    [
      ['Propagador', 'SGP4 · WGS72'],
      ['Geodesia', 'WGS84'],
      ['Inclinación inicial', '97,6°'],
      ['Excentricidad', '0,0005'],
      ['Movimiento medio', '15,05 rev/día'],
      ['Período medio', '95,68 min'],
      ['Tiempo transcurrido', duration(S.t)],
    ],
    '<div class="bar">Traza de ±50 min · Efeméride solar DE421</div>'
  )}
    ${schedule(8)}</div>`;
}
function communications() {
  const m = S.tm,
    g = S.geo,
    site = bySite(g.link),
    { left } = passData();
  return `<div class="grid equal comms">${detail('Enlace geométrico', 'radio', [
    ['Estación seleccionada', site?.name || 'Sin contacto'],
    ['Elevación', site ? number(site.el) + '°' : '—'],
    ['Azimut', site ? number(site.az) + '°' : '—'],
    ['Distancia oblicua', site ? number(site.range_km) + ' km' : '—'],
    [site ? 'Fin del pase en' : 'Próximo pase en', left],
  ])}
    ${detail('Recepción de telemetría', 'database', [
      ['Paquetes archivados', S.counts.tm],
      ['Última estación', bySite(m.station).name],
      ['Última trama', time(m.utc) + ' UTC'],
      ['Antigüedad', S.t - m.t + ' s'],
      ['Destino de mando', 'ÑANDÚ-1 · SIM'],
    ])}
    <section class="panel span tc">${head('Telecomandos', 'send', `<small>${!operator() ? 'Solo lectura' : !site ? 'Sin contacto' : 'ÑANDÚ-1 · SIM'}</small>`)}
      <div class="content"><p>Catálogo cerrado. El simulador verifica cada ejecución mediante una lectura de estado. Las acciones del reloj y los ejercicios se registran por separado.</p>
      <div class="line">${control('SAFE', 'Activar modo seguro', '', !site || !!S.alarm)}
      ${control('ISOLATE', 'Aislar calefactor', '', !site || !m.heater || !S.alarm?.ack)}
      ${control('NOMINAL', 'Volver a nominal', '', !site || !S.alarm?.ack || m.heater || m.temp > 38 || m.battery < 35)}</div></div></section>
      ${logTable(
        S.events.filter((e) => e.kind.startsWith('TC ') || e.kind === 'RECHAZO'),
        'Actividad de mando',
        '<a href="#eventos">Últimos 60 eventos ' + icon('arrow-up-right') + '</a>'
      )}</div>`;
}
function logTable(rows, title, extra = '') {
  return `<section class="panel span logs">${head(title, 'list-checks', extra || `<small>${rows.length} registros</small>`)}
  ${
    rows.length
      ? table(
          ['N.º', 'UTC misión', 'UTC real', 'Evento', 'Actor', 'Detalle'],
          rows.map(
            (e) => `<tr><td>${e.seq}</td>
      <td>${date(e.utc)} ${time(e.utc)}</td><td>${date(Date.parse(e.real))} ${time(Date.parse(e.real))}</td>
      <td class="category ${severity(e)}">${escapeText(e.kind)}</td><td>${escapeText(e.actor)}</td><td class="detail">${escapeText(e.detail)}</td></tr>`
          ),
          'archive'
        )
      : '<p class="content">Sin registros en el intervalo consultado.</p>'
  }</section>`;
}
let integrations = {};
function integrationPanel() {
  const data = integrations;
  const note =
    data.error ||
    (data.missed
      ? `${data.missed} eventos omitidos`
      : `Puente · ${time(data.observed_at)} UTC · corte ${data.sample}`);
  const links = [
    ['mct', 'NASA Open MCT', 'Ingeniería', '/mct', 'TM', S.counts.tm],
    ['yamcs', 'Yamcs', 'Archivo de misión', 'http://127.0.0.2:18090/', 'TM', S.counts.tm],
    ['wazuh', 'Wazuh', 'Defensa', 'https://localhost:18443/', 'EV', S.counts.events],
    [
      'zabbix',
      'Zabbix',
      'Supervisión',
      S.user.name.startsWith('sso/')
        ? 'http://127.0.0.3:18081/index_sso.php'
        : 'http://127.0.0.3:18081/',
      'Corte',
      data.sample,
    ],
  ];
  const lines = links.map(([key, label, purpose, url, unit, total]) => {
    const info = data[key] || {};
    const mct = key === 'mct',
      security = key === 'wazuh';
    const recent = info.received_at && Date.now() - info.received_at < 30000;
    const active = info.available && (mct ? recent : info.connected);
    const mode = !info.available
      ? data[key]
        ? 'No disponible'
        : 'Sin informe'
      : active
        ? 'Conectado'
        : mct
          ? 'En espera'
          : 'Sin conexión';
    const seq = security ? info.input_seq : info.last_seq;
    const sync =
      info.error ||
      (!info.available
        ? '—'
        : seq == null
          ? mct
            ? 'Abrir para consultar'
            : 'Sin recepción'
          : `${unit} ${seq} / ${total ?? '—'}`);
    const when = info.received_at ? time(info.received_at) : '—';
    const tool = `<span>${label}${icon('arrow-up-right')}</span>`;
    return `<div class="it-row">
      <div><a href="${url}" target="_blank" rel="noopener noreferrer">${tool}</a>
        <small>${purpose}</small></div>
      <span class="it-state ${active ? 'linked' : ''}">${mode}</span>
      <span class="it-when">${when}<small>${security ? 'Alerta indexada' : mct ? 'Consulta en sesión' : 'Recepción'}</small></span>
      <span class="it-sync">${escapeText(sync)}${seq != null && total != null && seq < total - (key === 'zabbix' ? 3 : 0) && !info.error ? '<small>En espera de datos</small>' : ''}</span>
    </div>`;
  });
  return `<section class="panel span integrations" id="integraciones">
    ${head('Estado de integraciones', 'server', `<small>${escapeText(note)}</small>`)}
    <div class="it-row it-label" aria-hidden="true"><span>Herramienta</span><span>Conexión</span><span>Última actividad · UTC real</span><span>Sincronización</span></div>
    ${lines.join('')}</section>`;
}
function security() {
  const records = eventRows.filter((e) =>
    [
      'CUENTA',
      'ACCESO',
      'SALIDA',
      'ACCESO FALLIDO',
      'RECHAZO',
      'INTEGRIDAD',
      'REINICIO',
      'SEGMENTO',
      'FALLO IPC',
    ].includes(e.kind)
  );
  const errors = records.filter((e) => e.severity === 'warn').length,
    t = Date.parse(S.verified);
  return `<div class="grid equal security">\n    ${integrationPanel()}
    ${detail(
      'Integridad del archivo',
      'fingerprint-pattern',
      [
        ['Última comprobación', date(t) + ' ' + time(t) + ' UTC'],
        ['Telemetría', S.counts.tm + ' tramas'],
        ['Bitácora', S.counts.events + ' entradas'],
        ['Algoritmo', 'HMAC-SHA256'],
      ],
      `<div class="verify">${control('VERIFY', icon('shield-check') + ' Verificar archivo')}</div>`
    )}
    ${detail('Acceso local', 'lock-keyhole', [
      ['Sesión', escapeText(S.user.name) + ' · ' + S.user.role],
      ['Autenticación', 'Argon2id'],
      ['Interfaz HTTP', '127.0.0.1'],
      ['Rechazos recientes', errors],
      ['Escenario', escapeText(S.scenario)],
    ])}
    <section class="panel span">${head('Infraestructura local', 'server')}
      <div class="stats">${stat('Servicio del reloj', S.health.clock_alive ? 'Activo' : 'Detenido')}
      ${stat('Tiempo de actividad', duration(S.health.uptime))}${stat('Archivo SQLite', number(S.health.db_bytes / 1048576), 'MiB')}
      ${stat('Espacio libre en la unidad del proyecto', number(S.health.free_bytes / 1073741824, 1), 'GiB')}</div></section>
    ${
      S.segment
        ? `<section class="panel span" id="segment">${head('Segmento modular', 'server', '<small>Ejecución ' + escapeText(S.segment.run_id.slice(0, 8)) + '</small>')}
      <div class="stats">
      ${stat('Control de misión', S.fault ? 'Bloqueado' : 'Activo')}
      ${stat('Proceso ÑANDÚ-1', S.segment.alive.nandu ? 'Activo' : 'Detenido')}
      ${stat('Proceso de enlace', S.segment.alive.enlace ? 'Activo' : 'Detenido')}
      ${stat('Paso de ejecución', S.segment.step)}</div></section>`
        : ''
    }
    ${logTable(records, 'Accesos e integridad · últimos 2.000 eventos')}</div>`;
}
async function loadRows() {
  if (page === 'historial') {
    const query = period === 'all' ? '' : '?start=' + Math.max(0, S.now - Number(period) * 60000);
    const result = await api('history' + query);
    historyRows = result.rows;
    historyTruncated = result.truncated;
    if (listPage * 50 >= historyRows.length) listPage = 0;
  } else {
    eventRows = (await api('events')).rows;
    if (page === 'seguridad') {
      integrations = await api('integrations').catch(() => ({ error: 'Diagnóstico no disponible' }));
    }
  }
}
function options(arr, key) {
  return arr
    .map(
      ([value, label]) =>
        `<option value="${value}" ${String(value) === key ? 'selected' : ''}>${label}</option>`
    )
    .join('');
}
function historyView() {
  const rows = historyRows
    .slice()
    .reverse()
    .slice(listPage * 50, listPage * 50 + 50);
  const selector = `<div class="controls content">
        <label>Parámetro <select id="parameter">${options(
          Object.entries(fields).map(([k, v]) => [k, v[0]]),
          parameter
        )}</select></label>
        <label>Intervalo <select id="period">${options(
          [
            ['all', 'Hasta 20.000 tramas'],
            [5, 'Últimos 5 min'],
            [60, 'Última hora'],
            [1440, 'Últimas 24 h'],
          ],
          period
        )}</select></label>
        <a class="btn" href="/mct" target="_blank" rel="noopener">Open MCT ${icon('arrow-up-right')}</a>
      </div>`;
  const pageButtons = `<div class="group">
      <button id="prev" class="icon" aria-label="Anterior" ${listPage ? '' : 'disabled'}>${icon('chevron-left')}</button>${listPage + 1}
      <button id="next" class="icon" aria-label="Siguiente" ${historyRows.length <= (listPage + 1) * 50 ? 'disabled' : ''}>${icon('chevron-right')}</button></div>`;
  const data = table(
    [
      'N.º',
      'UTC de misión',
      'Sitio',
      'Modo',
      'Bat. %',
      'Bus V',
      'Temp. °C',
      'Solar W',
      'Uso W',
      'Elev. °',
      'Dist. km',
      'Alt. km',
    ],
    rows.map(
      (m) => `<tr><td>${m.seq}</td>
        <td>${date(m.utc)} ${time(m.utc)}</td><td>${m.station}</td><td>${m.mode}</td>
        ${['battery', 'voltage', 'temp', 'solar', 'load', 'el', 'range_km', 'alt_km'].map((k) => `<td>${number(m[k], fields[k][3])}</td>`).join('')}</tr>`
    ),
    'archive'
  );
  return archiveScreen(selector, pageButtons, data);
}
function fitTables() {
  document.querySelectorAll('#content .scroll').forEach((el, i) => {
    el.id = 'table-' + page + '-' + i;
    el.tabIndex = el.scrollWidth > el.clientWidth || el.scrollHeight > el.clientHeight ? 0 : -1;
    el.setAttribute('role', 'region');
    el.setAttribute(
      'aria-label',
      el.closest('section')?.querySelector('h2')?.textContent || pages[page][0]
    );
  });
}
function render() {
  if (!S) return;
  const generator = {
    mision: layout.mission,
    salud: spacecraft,
    terreno: ground,
    orbita: flight,
    enlace: communications,
    seguridad: security,
    historial: historyView,
    eventos: () => logTable(eventRows, 'Bitácora de misión · hasta 2.000 eventos'),
  };
  document.title = pages[page][0] + ' · ' + layout.title;
  const target = $('#content');
  const same = target.dataset.view === page;
  const focus = target.contains(document.activeElement) ? document.activeElement : null;
  const scrolls = same
    ? Array.from(target.querySelectorAll('.scroll'), (e) => [e.scrollLeft, e.scrollTop])
    : [];
  const heading = page === 'mision' || page === 'historial' ? '' : sectionTitle();
  target.dataset.view = page;
  // Mantener los selectores nativos si el intervalo se está explorando con el reloj en marcha.
  const filters = same && page === 'historial' ? target.querySelector('.controls') : null;
  const stable = filters && target.dataset.channel === parameter && $('#period').value === period;
  target.dataset.channel = parameter;
  if (stable) {
    const next = document.createElement('template');
    next.innerHTML = generator[page]();
    target.querySelector('.archive-data').replaceWith(next.content.querySelector('.archive-data'));
  } else target.innerHTML = heading + generator[page]();
  fitTables();
  target.querySelectorAll('.scroll').forEach((e, i) => {
    if (scrolls[i]) e.scrollTo(...scrolls[i]);
  });
  if (focus && !focus.isConnected) {
    const replacement = focus.id
      ? document.getElementById(focus.id)
      : focus.dataset.command
        ? target.querySelector(`button[data-command="${focus.dataset.command}"]`)
        : Array.from(target.querySelectorAll('a')).find((a) => a.href === focus.href);
    if (replacement?.disabled && focus.closest('.group')) {
      target.querySelector('.group button:enabled')?.focus({ preventScroll: true });
    } else replacement?.focus({ preventScroll: true });
  }
  drawPlates();
}
function canvas(c) {
  const w = c.clientWidth,
    h = c.clientHeight,
    d = Math.max(2, devicePixelRatio);
  c.width = w * d;
  c.height = h * d;
  const ctx = c.getContext('2d');
  ctx.scale(d, d);
  return [ctx, w, h];
}
document.addEventListener('DOMContentLoaded', () => {
  if ($('#network')) {
    html(
      '#network',
      network
        .map(
          ([id, lon, lat], i) =>
            `<div><b>${id}</b> ${['Córdoba', 'Ushuaia', 'Canarias'][i]}<span>${number(Math.abs(lat), 1)}° ${lat < 0 ? 'S' : 'N'} &nbsp; ${number(Math.abs(lon), 1)}° O</span></div>`
        )
        .join('')
    );
  }
  engrave();
  html('#nav', Object.keys(pages).map(navLink).join(''));
  $('.skip').onclick = (e) => {
    e.preventDefault();
    $('#main').focus();
  };
  $('#login').onsubmit = async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      await api('login', { name: form.elements.name.value.trim(), password: form.password.value });
      form.password.value = '';
      loggedOut = false;
      await refresh(true);
    } catch (e) {
      $('#authError').textContent = e.message;
    }
  };
  $('#logout').onclick = async () => {
    if (ending) return;
    ending = true;
    try {
      // No invalidar la sesión a mitad de una lectura periódica del archivo.
      await Promise.allSettled([...pendingReads]);
      const result = await api('logout', {});
      signout();
      if (result.central === false) {
        $('#ssoMessage').textContent =
          'Se cerró SOC-L. No se pudo confirmar el cierre en Keycloak. Revisá las otras aplicaciones.';
        $('#ssoMessage').hidden = false;
      }
    } catch (e) {
      notify(e.message, true);
    } finally {
      ending = false;
    }
  };
  document.addEventListener('click', (e) => {
    const el = e.target;
    const btn = el.closest('[data-command]');
    if (btn) propose(btn.dataset.command);
    if (el.closest('#prev,#next')) {
      listPage += el.closest('#prev') ? -1 : 1;
      render();
      $('.archive').scrollTop = 0;
    }
  });
  document.addEventListener('change', async (e) => {
    if (e.target.id === 'parameter') location.hash = 'historial/' + e.target.value;
    if (e.target.id === 'period') {
      period = e.target.value;
      listPage = 0;
      await refresh(true);
    }
  });
  $('#confirm').onclose = () => {
    if ($('#confirm').returnValue === 'apply' && pending) command(...pending);
    pending = null;
  };
  window.addEventListener('hashchange', () => {
    navigation();
    refresh(true);
  });
  window.addEventListener('resize', () => {
    drawPlates();
    positionTab();
    fitTables();
  });
  navigation();
  refresh(true);
  Promise.all([worldReady, document.fonts.ready])
    .then(drawPlates)
    .catch((e) => notify('Falta la cartografía local.', true));
  setInterval(() => {
    if (S && !task && !document.hidden) refresh();
  }, 1100);
});
