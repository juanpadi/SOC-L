'use strict';
const $ = (q) => document.querySelector(q);
const esc = (x) =>
  String(x ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]
  );
const num = (x, n = 1) =>
  typeof x === 'number'
    ? x.toLocaleString('es-AR', { maximumFractionDigits: n, minimumFractionDigits: n })
    : x === true
      ? 'SÍ'
      : x === false
        ? 'NO'
        : esc(x ?? '—');
const iso = (x) => new Date(x).toISOString();
const time = (x) => iso(x).slice(11, 19);
const utc = (t) => time(S.epoch + t * 1000);
const dur = (x) =>
  (x < 0 ? '−' : '') +
  [Math.floor(Math.abs(x) / 3600), Math.floor((Math.abs(x) % 3600) / 60), Math.abs(x) % 60]
    .map((v) => String(v).padStart(2, '0'))
    .join(':');
const ids = ['COR', 'USH', 'CAN'];
const modes = {
  apertura: 'Apertura',
  overview: 'Misión',
  health: 'Nave',
  planning: 'Planificación',
  stations: 'Estaciones',
  commands: 'TM / TC',
  procedures: 'Procedimientos',
  ground: 'Tierra',
  security: 'Seguridad',
  journal: 'Bitácora',
  shift: 'Relevo',
  instructor: 'Instructor',
};
const palette = ['#e99640', '#96badb', '#e5e6df', '#bdad8d'];
const core = {
  Resumen: ['EPS_SOC', 'TCS_PACK', 'OBC_CPU', 'ADCS_ERROR', 'COMMS_QUALITY', 'PAY_CAPTURED'],
  EPS: ['EPS_SOLAR', 'EPS_LOAD', 'EPS_NET', 'EPS_WH', 'EPS_SOC', 'EPS_CURRENT'],
  TCS: ['TCS_BAT_A', 'TCS_BAT_B', 'TCS_CAM', 'TCS_OBC', 'TCS_PDU', 'TCS_TX'],
  ADCS: ['ADCS_ROLL', 'ADCS_PITCH', 'ADCS_YAW', 'ADCS_ERROR', 'ADCS_MODE', 'ADCS_TRACK'],
  OBC: ['OBC_CPU', 'OBC_RAM', 'OBC_FREE', 'OBC_RESETS', 'OBC_UPTIME', 'OBC_MODE'],
  COMMS: ['COMMS_QUALITY', 'COMMS_SENT', 'COMMS_MISSED', 'COMMS_BUFFER', 'COMMS_TX', 'COMMS_RX'],
  PAYLOAD: ['PAY_STATE', 'PAY_REMAIN_S', 'PAY_CAPTURED', 'PAY_DELIVERED', 'PAY_PENDING', 'PAY_PRIORITY'],
  FDIR: ['FDIR_ACTIVE', 'FDIR_UNACK', 'FDIR_EVENTS', 'FDIR_MASK'],
};
let S,
  C,
  V,
  land = '',
  area = 'overview',
  sub = 'Resumen',
  code = 'SYS_QUERY',
  proc = 'FL-01',
  detail = '',
  zoom = 43200,
  draftAt = null,
  reading = null,
  busy = false,
  pending = false,
  deferred = null,
  plotKeys = [],
  planKind = 'PAY_ACQUIRE';
const permit = (x) => S.permissions.includes(x);
const button = (act, label, id = '', style = '', disabled = false) =>
  `<button type="button" data-act="${act}" data-id="${esc(id)}" class="${style}" ${disabled ? 'disabled' : ''}>${label}</button>`;
const opt = (items, chosen) =>
  Object.entries(items)
    .map(
      ([key, value]) =>
        `<option value="${esc(key)}" ${key === chosen ? 'selected' : ''}>${esc(value)}</option>`
    )
    .join('');
const opts = (items, selected) => opt(Object.fromEntries(items.map((x) => [x, x])), selected);
const msg = (text) => `<div class="empty">${esc(text)}</div>`;
const panel = (title, body, subtitle = '') =>
  `<section><h2>${esc(title)}<span>${esc(subtitle)}</span></h2>${body}</section>`;
const pad = (x) => `<div class="padded">${x}</div>`;
const stack = (...arr) => `<div class="stack">${arr.join('')}</div>`;
const grid = (left, right, cls = '') => `<div class="grid ${cls}">${left}${right}</div>`;
const line = (...arr) => `<div class="line">${arr.join('')}</div>`;
const title = (t, r = '') => `<div class="title"><h1>${esc(t)}</h1>${r}</div>`;
const row = (key, val) =>
  `<div class="row"><span class="muted">${esc(key)}</span><span class="mono">${val}</span></div>`;
const table = (cols, rows, empty = 'Sin registros en este turno') =>
  rows.length
    ? `<div class="scroll" tabindex="0" role="region" aria-label="${esc(cols.join(' · '))}"><table><thead><tr>${cols.map((x) => '<th>' + esc(x) + '</th>').join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`
    : msg(empty);
const metric = (name, val, unit = '', style = '') =>
  `<div class="metric"><span class="cap">${esc(name)}</span><span class="number ${style}">${val} <span class="unit">${esc(unit)}</span></span></div>`;
const split = (...arr) => `<div class="split">${arr.join('')}</div>`;
const display = (k) => num(V[k], C.parameters[k]?.kind === 'int' ? 0 : 2);
const fields = (keys) =>
  split(
    ...keys.map((k) =>
      metric(C.parameters[k].label, display(k), C.parameters[k].unit, S.last.quality[k] ? 'warn' : '')
    )
  );
const select = (label, name, x) => `<label>${esc(label)}<select name="${name}">${x}</select></label>`;
const input = (label, key, value = '', extra = '') =>
  `<label>${esc(label)}<input name="${key}" value="${esc(value)}" required ${extra}></label>`;
const note = (label) =>
  `<label>${esc(label)}<textarea name="text" minlength="4" maxlength="420" required></textarea></label>`;
const form = (act, body, label) =>
  permit(act)
    ? `<form data-form="${act}"><fieldset>${body}<div class="line"><button type="submit" class="primary">${label}</button></div></fieldset></form>`
    : '';
const link = (path, label) =>
  `<a href="${esc(path)}" target="_blank" rel="noopener noreferrer">${esc(label)} ↗</a>`;
const tabs = (name, labels, current) =>
  `<div class="tabs">${labels.map((k) => `<button type="button" data-act="${name}" data-id="${k}" aria-current="${k === current}">${k}</button>`).join('')}</div>`;
async function load(url, init) {
  const r = await fetch(url, init);
  if (r.status === 401) {
    $('#desk').hidden = true;
    $('#login').hidden = false;
    throw Error('Ingresá con Keycloak para iniciar o renovar tu sesión.');
  }
  const data = await r.json().catch(() => ({ error: 'Respuesta incompleta.' }));
  if (!r.ok) throw Error(data.error || 'Consulta no disponible.');
  return data;
}
function announce(message) {
  const bar = $('#notice');
  bar.hidden = !message;
  bar.innerHTML = message ? button('dismiss', 'Cerrar') + esc(message) : '';
  if (message) bar.scrollIntoView({ block: 'nearest' });
}
const xy = ([lon, lat]) => [Number((450 + lon * 2.5).toFixed(1)), Number((225 - lat * 2.5).toFixed(1))];
function path(points) {
  let last;
  return points
    .map((p) => {
      const x = xy(p);
      const start = last === undefined || Math.abs(last - x[0]) > 450;
      last = x[0];
      return (start ? 'M' : 'L') + x.join(',');
    })
    .join('');
}
async function atlas() {
  const topology = await load('/asset/world.json');
  const geo = topojson.feature(topology, topology.objects.countries);
  const rings = geo.features.flatMap((f) =>
    f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates
  );
  land = rings
    .map((poly) => path(poly[0].filter((p, i) => i % 3 === 0 || i === poly[0].length - 1)))
    .join('');
}
function map(view) {
  const stations = view
    ? S.now.sites
    : [
        { id: 'COR', lat: -31.4, lon: -64.2 },
        { id: 'USH', lat: -54.8, lon: -68.3 },
        { id: 'CAN', lat: 28.3, lon: -16.5 },
      ];
  const gridLines = Array.from(
    { length: 13 },
    (_, i) =>
      `<path d="M${75 * i} 0v450 M0 ${75 * i}h900" stroke="#394853" stroke-width=".8"/>${i > 0 && i < 12 ? `<text x="${i * 75 + 4}" y="17" font-size="12" fill="#b5bfc7">${i * 30 - 180}°</text>` : ''}`
  ).join('');
  let track = '';
  if (view) {
    const [x, y] = xy([S.now.lon, S.now.lat]);
    const base = S.track.length / 2;
    track = `<path d="${path(S.track.slice(0, Math.floor(base) + 1))}" fill="none" stroke="#9ebbd6" stroke-width="2"/><path d="${path(S.track.slice(Math.floor(base)))}" fill="none" stroke="#e99640" stroke-width="2.3" stroke-dasharray="6 4"/><g transform="translate(${x} ${y})" stroke="#e99640" fill="#171b20" stroke-width="2"><circle r="9"/><path d="M-14 0h9m10 0h9M0-14v9M0 5v9"/></g>`;
  }
  return `<div class="map"><svg viewBox="0 0 900 450" role="img" aria-label="Planisferio, estaciones y traza calculada"><path d="${land}" fill="#354754" stroke="#657582" stroke-width=".6" fill-rule="evenodd"/>${gridLines}<path d="M0 225h900" stroke="#9db3c4" stroke-dasharray="4 6" opacity=".65"/>${track}${stations
    .map((p) => {
      const [x, y] = xy([p.lon, p.lat]);
      return `<g transform="translate(${x} ${y})"><rect x="-5" y="-5" width="10" height="10" stroke="#e99640" stroke-width="2" fill="${view && S.now.station === p.id ? '#e99640' : '#171b20'}"/><rect x="10" y="-12" width="41" height="23" fill="#171b20"/><text fill="#ffad5e" x="15" y="5" font-size="15">${p.id}</text></g>`;
    })
    .join('')}</svg></div>`;
}
function chart(lines, series, labels) {
  if (lines.length < 2)
    return msg('Se necesitan dos muestras recibidas. Avanzá el reloj de misión para comparar.');
  const vals = series.flatMap((k) => lines.map((x) => Number(x[k]))).filter(Number.isFinite);
  if (!vals.length) return msg('Canales sin datos comparables.');
  const min = Math.min(...vals),
    max = Math.max(...vals),
    d = Math.max((max - min) * 0.1, 0.1),
    lo = series[0] === 'soc' ? 0 : min - d,
    hi = series[0] === 'soc' ? 100 : max + d;
  const start = lines[0].x,
    end = lines.at(-1).x;
  const xy2 = (a, k) => [
    62 + (520 * (a.x - start)) / Math.max(1, end - start),
    145 - (120 * (Number(a[k]) - lo)) / (hi - lo),
  ];
  return (
    `<svg class="plot" viewBox="0 0 604 180" role="img" aria-label="Comparativa en tiempo de generación">${[0, 1, 2, 3].map((i) => `<path d="M62 ${25 + 40 * i}h520" stroke="#46515a"/><text x="53" text-anchor="end" y="${29 + 40 * i}" fill="#b5bfc7" font-size="12">${num(hi - (i * (hi - lo)) / 3)}</text>`).join('')}${series[0] === 'soc' ? '<path d="M62 115h520" stroke="#e5e6df" stroke-dasharray="4 4"/><text x="570" y="112" text-anchor="end" font-size="11" fill="#e5e6df">Reserva 25 %</text>' : ''}${series.map((k, i) => `<path d="${lines.map((a, j) => (Number.isFinite(Number(a[k])) ? (!j || !Number.isFinite(Number(lines[j - 1][k])) || (a.x - lines[j - 1].x > 5 && !a.curve) ? 'M' : 'L') + xy2(a, k).join(',') : '')).join('')}" stroke="${palette[i]}" stroke-width="2" fill="none"/>`).join('')}<text x="62" y="168" fill="#b5bfc7" font-size="12">${utc(start)}</text><text x="582" y="168" fill="#b5bfc7" font-size="12" text-anchor="end">${utc(end)} UTC</text></svg>` +
    line(
      ...series.map(
        (k, i) =>
          `<span class="mono"><span aria-hidden="true" class="sample-line" style="color:${palette[i]}">━</span> ${esc(labels?.[i] || k)}</span>`
      )
    )
  );
}
function alarmTable() {
  const items = Object.entries(S.alarms).filter(([, a]) => a.active || !a.ack);
  return panel(
    'Condiciones observadas',
    items.length
      ? items
          .map(
            ([id, a]) =>
              `<div class="alert ${a.active ? a.severity : ''}"><div class="line"><strong>${esc(id)}</strong><small>${a.active ? 'Activa' : 'Despejada'} · ${a.ack ? 'Reconocida' : 'Sin reconocer'}</small></div>${esc(a.detail)}</div>`
          )
          .join('')
      : msg('Sin alarmas pendientes en la última trama.'),
    items.length + (items.length === 1 ? ' pendiente' : ' pendientes')
  );
}
function log(limit) {
  return S.events.length
    ? S.events
        .slice(-limit)
        .reverse()
        .map(
          (e) =>
            `<div class="logs"><time>${utc(e.t)}</time><span class="cap ${e.severity}">${esc(e.kind)}</span><span>${esc(e.detail)}</span><small title="${esc(e.actor)} · ${iso(e.wall)}">${esc(e.ref || e.id)}</small></div>`
        )
        .join('')
    : msg('Sin eventos.');
}
function contacts() {
  return table(
    ['Sitio', 'AOS', 'LOS', 'Duración', 'Máx.', ''],
    S.contacts.map(
      (p) =>
        `<tr class="${p.aos <= S.t ? 'selected' : ''}"><td class="amber">${p.station}</td><td>${utc(p.aos)}</td><td>${utc(p.los)}</td><td>${dur(p.duration)}</td><td>${num(p.max_el)}°</td><td>${button('window', 'Planificar', p.aos)}</td></tr>`
    )
  );
}
// La apertura se alimenta de sondas del centro. Sus horas civiles son independientes del reloj orbital.
const tools7 = {
  zabbix: 'http://127.0.0.3:18081/zabbix.php?action=latest.view',
  wazuh: 'https://localhost:18443/app/login',
  keycloak: 'http://127.0.0.4:18082/realms/socl/account/',
  terminal: 'http://127.0.0.6:18087/entrar',
  admin: 'http://127.0.0.6:18086/admin/aula/console/',
  escuela: 'http://127.0.0.1:8765/',
};
function yamcsUrl(bounds, page = 'telemetry/parameter-lists') {
  const origin =
    S.course && !S.validation
      ? 'http://127.0.0.16:18090'
      : S.validation || S.centro.validation
        ? 'http://127.0.0.9:18090'
        : 'http://127.0.0.8:18090';
  const address = new URL('/' + page, origin);
  address.searchParams.set('c', 'austral__realtime');
  if (bounds) {
    address.searchParams.set('interval', 'CUSTOM');
    address.searchParams.set('customStart', iso(bounds.start));
    address.searchParams.set('customStop', iso(bounds.end + 1));
  }
  return address.href;
}
function live(state) {
  const services = state.centro.services || {};
  const ground = state.centro.ground || {};
  const age = (stamp) =>
    Number.isFinite(stamp) && stamp > 0 ? Math.max(0, Math.floor((state.wall - stamp) / 1000)) : null;
  const labels = {
    receiver: 'Recepción Linux',
    yamcs: 'Yamcs',
    zabbix: 'Zabbix',
    wazuh: 'Wazuh',
    keycloak: 'Keycloak',
  };
  return Object.entries(labels).map(([key, name]) => {
    const item = services[key] || {};
    const seconds =
      key === 'zabbix' && ground.zabbix?.valid && Number.isFinite(ground.zabbix.age_s)
        ? ground.zabbix.age_s
        : age(item.received_at || (['zabbix', 'wazuh'].includes(key) ? ground.sonda : null));
    const los = key === 'receiver' && item.available && state.previous === 'los';
    const missingStation = key === 'receiver' && item.available && state.previous === 'unassigned';
    if (key === 'receiver' && item.archived)
      return {
        key,
        name,
        tone: 'warn',
        label: 'Lista · TM de archivo',
        seconds,
        seq: item.last_seq,
        failed: false,
      };
    const failed =
      item.available === false ||
      (item.connected === false && !los && !missingStation && key !== 'yamcs');
    const known = item.available === true || item.connected === true;
    const problem = key === 'zabbix' && ground.zabbix?.problem;
    const lag =
      key === 'yamcs' &&
      (item.connected === false ||
        (Number.isInteger(item.last_seq) && item.last_seq !== state.last.seq));
    const label =
      !known && !failed
        ? 'Sin confirmar'
        : failed
          ? item.available === false
            ? 'Sin servicio'
            : 'Sin enlace'
          : los
            ? 'LOS previsto'
            : missingStation
              ? 'Sin estación'
              : problem
                ? 'Problema activo'
                : lag
                  ? state.centro.backlog
                    ? state.centro.backlog + ' pendientes'
                    : 'Desfasado'
                  : key === 'keycloak'
                    ? 'Sesión verificada'
                    : 'Disponible';
    const tone = failed || problem ? 'critical' : !known || missingStation || lag ? 'warn' : 'blue';
    return { key, name, tone, label, seconds, seq: item.last_seq, failed };
  });
}
function chain(state) {
  return table(
    ['Servicio', 'Estado', 'Edad civil', 'Última TM'],
    live(state).map(
      ({ key, name, tone, label, seconds, seq }) =>
        `<tr data-service="${key}"><td class="text">${name}</td><td class="${tone}"><span class="signal7"></span>${label}</td><td>${seconds === null ? '—' : seconds + ' s'}</td><td>${Number.isInteger(seq) ? seq : '—'}</td></tr>`
    )
  );
}
function stateRibbon(state) {
  const stale = state.projection.age > 15;
  const messages = live(state)
    .filter((s) => s.tone !== 'blue')
    .map((x) => x.name + ' · ' + x.label);
  if (state.previous === 'unexpected') messages.unshift('Falta TM en contacto');
  if (stale)
    messages.unshift(
      'Última TM · ' +
        state.projection.age +
        ' s de misión' +
        (state.previous === 'los' ? ' · LOS previsto' : '')
    );
  if (S.revision !== state.revision)
    messages.unshift('Vista anterior · revisá los datos antes de confirmar');
  const banner = $('#pulse7');
  banner.hidden = !messages.length;
  banner.className =
    state.previous === 'unexpected' || live(state).some((x) => x.tone === 'critical')
      ? 'critical'
      : 'warn';
  banner.textContent = messages.join('   /   ');
}
function services7(state) {
  if (!state.centro || !S?.centro) return;
  stateRibbon(state);
  if ($('#cadena')) $('#cadena').innerHTML = chain(state);
  if ($('#ground7')) $('#ground7').innerHTML = observations(state, area === 'security');
  if ($('#sync7')) $('#sync7').textContent = 'Consulta UTC · ' + time(state.wall);
  if ($('#archive7')) {
    const rec = live(state).find((x) => x.key === 'yamcs');
    $('#archive7').innerHTML =
      `<span class="${rec.tone}">${rec.label}</span> · TM ${Number.isInteger(rec.seq) ? rec.seq : '—'}`;
  }
  if ($('#ledger7')) {
    const rec = state.centro.yamcs || {};
    const delivered = state.centro.delivery || {};
    const number = (n) => (Number.isInteger(n) ? num(n, 0) : '—');
    $('#ledger7').innerHTML =
      row(
        'Paquetes en Yamcs / por distribuir',
        number(rec.packets) + ' / ' + number(state.centro.backlog)
      ) +
      row('TC nativos pendientes', number(rec.tc_pending)) +
      row('Tardías / repetidas', number(delivered.late) + ' / ' + number(delivered.duplicates)) +
      row('Sin entrega / descartadas', number(delivered.lost) + ' / ' + number(delivered.corrupted));
  }
}
function launcher(name, label, detail, url = tools7[name]) {
  if (S.course && !['yamcs', 'mct'].includes(name)) {
    return name === 'zabbix'
      ? '<a class="dispatch7" href="/#puestos"><strong>Herramientas de la práctica</strong><span>Consultar disponibilidad y acceder con tu perfil</span></a>'
      : '';
  }

  return `<a class="dispatch7" data-tool="${name}" href="${esc(url)}" target="_blank" rel="noopener noreferrer"><strong>${label}</strong><span>${detail}</span><i aria-hidden="true">↗</i></a>`;
}
function scenarioSelect() {
  if (!S.centro?.scenarios?.length) return '';
  const catalog = Object.fromEntries(S.centro.scenarios.map((x) => [x.id, x.label]));
  return (
    select('Escenario', 'scenario', opt(catalog, S.centro.scenario)) +
    '<p class="muted" id="scenario-info"></p>'
  );
}
function aperture() {
  const c = S.centro;
  const scenario = c.scenarios?.find((x) => x.id === c.scenario);
  const contact = S.contacts.find((p) => p.station === S.now.station && p.aos <= S.t);
  const upcoming = S.contacts.find(
    (p) => p.aos > S.t && S.now.sites.some((x) => x.id === p.station && x.available)
  );
  const active = S.incidents.filter((i) => i.status !== 'CERRADO').length;
  const manual = c.interactive;
  const mode = S.mode === 'guiado' ? 'Práctica guiada' : 'Entrenamiento operativo';
  return (
    title(
      'Apertura de turno',
      line(
        `<span class="mono muted">${esc(S.run)} · ${iso(S.epoch + S.t * 1000).slice(0, 10)} UTC</span>`,
        button('go', 'Entrar en Misión', 'overview', 'primary')
      )
    ) +
    grid(
      stack(
        panel(
          'ÑANDÚ-1 · ' + (S.closed ? 'Cerrado' : mode),
          pad(
            `<h3>${esc(scenario?.label || 'Observación terrestre')}</h3><p class="objective7">${esc(S.goal)}</p>` +
              line(
                button('go', 'Planificación', 'planning'),
                button('go', 'Procedimientos', 'procedures'),
                button('go', 'Relevo', 'shift'),
                permit('exercise') ? button('go', 'Escenarios', 'instructor') : ''
              )
          ) +
            split(
              metric('Contacto', S.now.station || '—'),
              metric(
                contact ? 'LOS en' : upcoming ? 'AOS · ' + upcoming.station + ' en' : 'Próximo pase',
                contact ? dur(contact.los - S.t) : upcoming ? dur(upcoming.aos - S.t) : '—'
              ),
              metric('Última TM', S.last.seq),
              metric('Casos abiertos', active, '', active ? 'amber' : '')
            ),
          S.validation ? 'Validación aislada' : 'Simulación local'
        ),
        panel(
          'Servicios del turno',
          '<div id="cadena"></div>' +
            pad(
              '<small>Edad civil desde la última entrega o sonda. En pausa o fuera de cobertura, la edad de la entrega crece. Un guion indica que el dato no está disponible.</small>' +
                line(
                  button('go', 'Transporte y Zabbix', 'ground', 'tight'),
                  button('go', 'Eventos de seguridad', 'security', 'tight'),
                  '<small id="sync7" class="mono"></small>'
                )
            ),
          'Sondas independientes'
        ),
        panel(
          'Continuidad',
          S.handover
            ? pad(
                `<p class="mono">${iso(S.handover.wall)} · TM ${S.handover.sample}</p><p>${esc(S.handover.next)}</p>`
              )
            : msg('Todavía no se generó un parte para este ciclo.'),
          'Último relevo'
        )
      ),
      stack(
        panel(
          'Puestos y herramientas',
          `<div id="enlaces7">
        ${launcher('yamcs', 'Yamcs', 'Archivo y mando del ciclo', yamcsUrl())}
        ${launcher('mct', 'NASA Open MCT', 'Estado general y series', '/mct6?grupo=GENERAL')}
        ${launcher('zabbix', 'Zabbix', 'Infraestructura permanente')}
        ${launcher('wazuh', 'Wazuh', 'Seguridad del centro permanente')}
        ${launcher('keycloak', 'Keycloak', 'Mi cuenta y segundo factor')}
        ${launcher('terminal', 'Terminal de ingeniería', manual ? 'Ingreso de aula cuando lo pida la terminal' : 'Requiere una sesión interactiva')}
        ${launcher('escuela', 'Escuela SOC-L', 'Consola clásica · archivo independiente')}
        </div>` +
            pad(
              `<small>${manual ? 'El ingreso de ingeniería autentica la terminal local ya iniciada.' : 'Para habilitar la terminal, coordiná una sesión de aula con Ingeniería terrestre.'} La escuela conserva la misión inicial. Sus órdenes y tramas pertenecen a otro archivo.</small>`
            ),
          'Consolas oficiales'
        ),
        panel(
          'Ingeniería de misión',
          pad(
            line(
              link('/mct6?grupo=DINAMICA', 'Dinámica orbital'),
              link('/mct6?grupo=PLAN', 'Plan de vuelo'),
              button('go', 'Comparar intervalo', 'commands', 'tight')
            )
          ),
          'Open MCT · UTC'
        ),
        panel(
          'Recepciones',
          row('Generación SIM', iso(S.last.utc)) +
            row('Recepción SIM', iso(S.last.received)) +
            row('Registro civil', iso(S.last.wall)),
          'UTC'
        )
      ),
      'equal'
    )
  );
}
function observations(state, cyber) {
  const ground = state.centro.ground || {};
  const z = ground.zabbix || {},
    w = ground.wazuh || {},
    kc = ground.identidad || {};
  const stamp = Number.isFinite(ground.sonda) ? iso(ground.sonda) : '—';
  const stateOf = (x, positive = 'Disponible', negative = 'No disponible') =>
    x === true
      ? `<span class="blue">${positive}</span>`
      : x === false
        ? `<span class="warn">${negative}</span>`
        : '—';
  const count = (n) => (Number.isFinite(n) ? num(n, 0) : '—');
  const scope =
    row('Ámbito', ground.validacion ? 'Validación aislada' : 'Laboratorio local') +
    row('Sonda UTC', stamp);
  if (!ground.activo && !ground.sonda) return msg('Sin observaciones actuales del entorno aislado.');
  if (cyber) {
    const alarms = (w.alerts || [])
      .slice(-18)
      .reverse()
      .map(
        (x) =>
          `<tr><td>${esc(x.timestamp || x.at || '—')}</td><td>${esc(x.rule ?? '—')}</td><td>${esc(x.level ?? '—')}</td><td class="text">${esc(x.description || x.action || x.path || 'Evento del aula')}</td></tr>`
      );
    return stack(
      panel(
        'Wazuh · entorno aislado',
        scope +
          row('Agente', stateOf(w.agente, 'Conectado', 'Desconectado')) +
          table(['Hora', 'Regla', 'Nivel', 'Hecho'], alarms, 'Sin eventos en el corte observado.'),
        'Últimos 18 eventos'
      ),
      panel(
        'Keycloak · cuenta de aula',
        state.centro.interactive
          ? row('Sesiones', count(kc.sessions)) +
              row('Cuenta', stateOf(kc.enabled, 'Habilitada', 'Inhabilitada')) +
              row('Cierre auditado', stateOf(kc.logout_audit, 'Sí', 'No')) +
              row('Cambio auditado', stateOf(kc.update_audit, 'Sí', 'No'))
          : msg('El turno se inició sin administración de identidades de aula.'),
        'Identidad temporal'
      )
    );
  }
  const metrics = Object.entries(z.metricas || {})
    .filter(([, v]) => typeof v === 'boolean' || Number.isFinite(v))
    .map(([k, v]) => row(k, num(v, Number.isInteger(v) ? 0 : 2)))
    .join('');
  return stack(
    panel(
      'Recepción Linux',
      scope +
        row('Enlace interno', stateOf(ground.enlace)) +
        row('Proceso', stateOf(ground.proceso, 'En ejecución', 'Detenido')) +
        row('Servicio HTTP', stateOf(ground.servicio)) +
        row('Recibidas / perdidas', count(ground.recibidos) + ' / ' + count(ground.perdidos)) +
        row('Última entrega civil', Number.isFinite(ground.ultimo) ? iso(ground.ultimo) : '—'),
      'Red aislada'
    ),
    panel(
      'Zabbix · ' + (typeof z.dashboard === 'string' ? z.dashboard : 'Servicio'),
      row(
        'Última muestra',
        z.valid ? count(z.value) + ' · ' + count(z.age_s) + ' s' : 'Sin lectura válida'
      ) +
        row(
          'Problema',
          z.valid && typeof z.problem === 'boolean' ? stateOf(!z.problem, 'Sin problema', 'Activo') : '—'
        ) +
        row('Duración de sonda', Number.isFinite(z.duration_ms) ? num(z.duration_ms, 2) + ' ms' : '—') +
        metrics,
      'Sonda HTTP'
    )
  );
}
function gc7(cyber) {
  const active = S.centro.interactive;
  const access = S.course
    ? launcher('zabbix', 'Puestos', 'Práctica')
    : cyber
      ? launcher('wazuh', 'Wazuh', 'Centro permanente') +
        (active
          ? launcher('admin', 'Keycloak', 'Consola oficial del aula') +
            launcher(
              'cuenta',
              'Portal de ejercicio',
              'Cuenta temporal de aula',
              'http://127.0.0.6:18086/realms/aula/account/'
            )
          : '')
      : launcher('zabbix', 'Zabbix', 'Centro permanente') +
        launcher('yamcs', 'Yamcs', 'Instancia del turno', yamcsUrl());
  return (
    title(
      cyber ? 'Operaciones de seguridad' : 'Infraestructura terrestre',
      button('go', 'Apertura', 'apertura')
    ) +
    grid(
      '<div id="ground7"></div>',
      stack(
        panel(
          'Consolas oficiales',
          access +
            pad(
              '<small>Los datos de la red aislada se consultan en este puesto. Las consolas del centro permanente tienen su propio historial.</small>'
            )
        ),
        panel(
          'Terminal de ingeniería',
          pad(
            stack(
              `<p>${active ? 'Usá el enlace cuando la terminal solicite identidad.' : 'Coordiná una apertura interactiva del aula con el responsable del centro.'}</p>`,
              active
                ? link(tools7.terminal, 'Ingreso a la terminal local')
                : '<small>El modo interactivo se elige al iniciar el centro. No abras otro proceso sobre el mismo turno.</small>',
              line(
                ...(cyber ? ['SEC-01', 'SEC-02'] : ['GS-01', 'FL-05']).map((k) =>
                  button('procedure', k, k, 'tight')
                ),
                button('go', 'Bitácora', 'journal', 'tight')
              )
            )
          ),
          active ? 'Sesión interactiva' : 'Consulta'
        ),
        panel('Impacto en misión', '<div id="cadena"></div>')
      ),
      'equal'
    )
  );
}
function guidance() {
  const actions = [
    [
      S.previous === 'unexpected' || S.now.sites.some((s) => s.failed),
      'FL-05',
      'Compará visibilidad, recepción y disponibilidad de la estación. Una predicción de pase no garantiza una trama.',
    ],
    [
      V.FDIR_TCS_HOT || V.FDIR_TCS_DISAGREE || V.FDIR_PAY_HOT,
      'FL-02',
      'Contrastá dos sondas con la potencia y la demanda de calefacción en el mismo intervalo de Open MCT.',
    ],
    [
      V.FDIR_EPS_LOW || V.FDIR_EPS_ARRAY || V.FDIR_EPS_TRIP,
      'FL-03',
      'Compará la generación de las alas, el consumo y la proyección hasta el final del eclipse.',
    ],
    [
      V.OBC_MODE === 'SAFE',
      'FL-04',
      'Buscá condiciones activas, confirmá la estabilidad y coordiná con Dirección antes de cualquier retorno.',
    ],
    [V.FDIR_ACTIVE, 'FL-06', 'Revisá los procesos, la memoria disponible y el estado de seguimiento.'],
    [
      true,
      'FL-01',
      'Reservá una escena en un tramo iluminado y una descarga en un pase viable. Liberá ambas órdenes y verificá la entrega.',
    ],
  ];
  const [, key, hint] = actions.find((a) => a[0]);
  return pad(
    stack(
      '<p>' + hint + '</p>',
      line(
        button('procedure', 'Ver guía ' + key, key, 'tight'),
        button('go', 'Examinar canales', 'health', 'tight')
      )
    )
  );
}
function overview() {
  const n = S.now,
    p = S.contacts.find((x) => x.station === n.station && x.aos <= S.t),
    next = S.contacts.find((x) => x.aos > S.t);
  const mapPanel = panel(
    'Cobertura · cálculo de tierra',
    map(true) +
      `<div class="map-info mono"><span>LAT ${num(n.lat, 3)}°</span><span>LON ${num(n.lon, 3)}°</span><span class="blue">━ Pasado</span><span class="amber">┅ Predicción</span><span class="push">${n.sunlit ? 'Iluminación solar' : 'Eclipse'}</span></div>`,
    'SGP4 · ±50 min'
  );
  const statuses = panel(
    'Seguimiento',
    table(
      ['Estación', 'Azimut', 'Elevación', 'Estado'],
      n.sites.map(
        (x) =>
          `<tr><td>${x.name}</td><td>${num(x.az)}°</td><td>${num(x.el)}°</td><td class="${x.id === n.station ? 'amber' : ''}">${x.failed ? 'Falla' : x.maintenance ? 'Mant.' : x.id === n.station ? 'Asignada' : x.visible ? 'Visible' : 'LOS'}</td></tr>`
      )
    ),
    S.selection
  );
  const kpi = split(
    metric('Modo de nave', esc(V.OBC_MODE)),
    metric('Carga', display('EPS_SOC'), '%'),
    metric('Batería A', display('TCS_BAT_A'), '°C', V.FDIR_TCS_HOT ? 'critical' : ''),
    metric('Balance', display('EPS_NET'), 'W', V.EPS_NET < 0 ? 'amber' : ''),
    metric('Disponible', display('OBC_FREE'), 'MiB'),
    metric('Entregas', display('PAY_DELIVERED'))
  );
  const goal = panel(
    'Objetivo de turno',
    pad(`<p>${esc(S.goal)}</p>`) + (S.mode === 'guiado' && !S.closed ? guidance() : ''),
    S.closed ? 'Cerrado' : S.mode
  );
  if (window.Vector) return Vector.summary(goal, statuses);
  return (
    title(
      'Estado de misión',
      line(
        `<span class="mono">${p ? 'LOS ' + p.station + ' en ' + dur(p.los - S.t) : next ? 'AOS ' + next.station + ' en ' + dur(next.aos - S.t) : 'Sin pase previsto'}</span>`,
        button('go', 'Planificar', 'planning')
      )
    ) +
    grid(
      stack(mapPanel, panel('Ventanas de contacto', contacts(), 'Próximas 12 h · UTC')),
      stack(kpi, goal, alarmTable(), statuses, panel('Últimos eventos', log(5), 'UTC de misión'))
    )
  );
}

function diagram() {
  const buses = {
    Resumen: ['EPS_SOC', 'OBC_MODE', 'COMMS_DOWN', 'ADCS_TRACK', 'TCS_PACK', 'PAY_STATE'],
    EPS: ['EPS_PANEL_A', 'EPS_PANEL_B', 'EPS_WH', 'EPS_W_PAY', 'EPS_W_AUX', 'EPS_W_COMMS'],
    TCS: ['TCS_BAT_A', 'TCS_BAT_B', 'TCS_SENSOR', 'TCS_BAT_CMD', 'TCS_BAT_ON', 'TCS_BAT_ISO'],
    ADCS: ['ADCS_GYRO_OK', 'ADCS_STAR_VALID', 'ADCS_MODE', 'ADCS_ERROR', 'ADCS_WHEEL', 'ADCS_TRACK'],
    OBC: ['OBC_CPU', 'OBC_RAM', 'OBC_STATE', 'OBC_TM_PROC', 'OBC_PAY_PROC', 'OBC_FREE'],
    COMMS: ['COMMS_RX', 'COMMS_TX', 'COMMS_QUALITY', 'COMMS_UP', 'COMMS_DOWN', 'COMMS_BUFFER'],
    PAYLOAD: ['ADCS_TRACK', 'EPS_PAY_ON', 'PAY_READY', 'PAY_STATE', 'PAY_ONBOARD', 'PAY_DELIVERED'],
    FDIR: ['FDIR_MASK', 'FDIR_UNACK', 'FDIR_ACTIVE', 'FDIR_EVENTS', 'OBC_MODE', 'FDIR_ACK_MASK'],
  };
  return `<svg class="diagram" viewBox="0 0 600 200" role="img" aria-label="Dependencias funcionales de ${sub}"><path fill="none" d="M98 68v26h404V68M300 68v57M98 125V94m404 31V94" stroke="#648db5" stroke-width="2"/>${buses[sub].map((k, i) => `<g transform="translate(${(i % 3) * 202 + 9} ${i < 3 ? 10 : 125})"><rect width="178" height="58" fill="#20262d" stroke="${V[k] === false ? '#95704c' : '#526371'}"/><text x="89" y="21" font-size="12" text-anchor="middle" fill="#b5bfc7">${k}</text><text x="89" y="44" fill="#e5e6df" font-size="16" text-anchor="middle">${display(k)} ${esc(C.parameters[k].unit)}</text></g>`).join('')}</svg>`;
}
function products() {
  return panel(
    'Productos de observación',
    table(
      ['ID', 'Prioridad', 'MiB', 'Estado', 'Origen', 'Producto'],
      S.products.map(
        (p) =>
          `<tr><td>${esc(p.id)}</td><td>${p.priority}</td><td>${num(p.sent, 0)} / ${p.size}</td><td>${p.status}</td><td>${num(p.lat)}°, ${num(p.lon)}°</td><td>${p.status === 'DELIVERED' ? link('/api/product/' + p.id, 'PNG') : 'A bordo'}</td></tr>`
      ),
      'Aún no hay productos observados.'
    ) +
      S.products
        .filter((p) => p.status === 'DELIVERED')
        .map((p) =>
          pad(
            line(
              `<img src="/api/product/${p.id}" width="96" alt="Escena sintética ${esc(p.id)}"><span class="mono" style="overflow-wrap:anywhere;flex:1">${p.id} · SHA-256<br>${esc(p.digest)}</span>`
            )
          )
        )
        .join('')
  );
}
function health() {
  const keys =
    sub === 'Resumen'
      ? Object.keys(C.parameters)
      : Object.keys(C.parameters).filter((k) => C.parameters[k].subsystem === sub);
  const lists = {
    Resumen: ['EPS_SOLAR', 'EPS_LOAD'],
    EPS: ['EPS_SOLAR', 'EPS_LOAD', 'EPS_NET'],
    TCS: ['TCS_BAT_A', 'TCS_BAT_B', 'TCS_CAM'],
    OBC: ['OBC_CPU'],
    ADCS: ['ADCS_ERROR'],
    COMMS: ['COMMS_QUALITY'],
    PAYLOAD: ['PAY_CAPTURED', 'PAY_DELIVERED'],
    FDIR: ['FDIR_ACTIVE', 'FDIR_UNACK'],
  };
  plotKeys = lists[sub];
  const rows = keys.map((k) => {
    const p = C.parameters[k];
    return `<tr><td>${button('parameter', k, k, 'tight')}</td><td class="text">${esc(p.label)}</td><td class="${S.last.quality[k] ? 'warn' : 'blue'}">${display(k)}</td><td>${esc(p.unit || '—')}</td><td>${esc(S.last.quality[k] || (S.projection.age > p.max_age ? 'ANTIGUA' : 'GOOD'))}</td></tr>`;
  });
  return (
    title(
      'Salud de la nave',
      line(
        link(
          '/mct6?grupo=' + (sub === 'Resumen' ? (S.centro ? 'GENERAL' : 'TCS') : sub),
          'NASA Open MCT'
        ),
        button('go', 'Telemetría y mando', 'commands')
      )
    ) +
    tabs('sub', Object.keys(core), sub) +
    stack(
      fields(core[sub]),
      grid(
        stack(
          panel(
            'Canales de ingeniería',
            table(['Identificador', 'Parámetro', 'Valor', 'Unidad', 'Calidad'], rows),
            keys.length + ' canales · ' + S.projection.age + ' s de edad'
          ),
          sub === 'PAYLOAD' ? products() : ''
        ),
        stack(
          panel('Relaciones funcionales', diagram(), sub),
          panel('Historial de generación', pad('<div id="plot"></div>'), 'Últimas 240 muestras'),
          panel('Diccionario', pad('<div id="param"></div>'), 'Perfil experimental'),
          alarmTable()
        )
      )
    )
  );
}
function parameter(k) {
  const p = C.parameters[k];
  $('#param').innerHTML =
    `<h3>${esc(p.label)}</h3><p class="mono amber">${k} · ${display(k)} ${esc(p.unit)}</p><p>${esc(p.origin)} · ${esc(p.kind)} · ciclo ${p.period} s · edad máxima ${p.max_age} s</p><p>${esc(p.calibration)} · ${esc(p.validity)}</p><p>${esc(p.choices?.join(' / ') || 'Umbrales ' + (p.min ?? '—') + ' … ' + (p.max ?? '—'))}</p><p class="muted">Dependencias · ${esc(p.dependencies?.join(', ') || 'medición de origen')}</p>`;
}
async function plot(keys) {
  const target = $('#plot');
  const data = await load('/api/history?keys=' + keys.join(','));
  if (!target.isConnected) return;
  const rows = Array.from(new Map(data.rows.map((r) => [r.seq, r])).values())
    .sort((a, b) => a.utc - b.utc || a.seq - b.seq)
    .slice(-240)
    .map((r) => ({
      x: (r.utc - S.epoch) / 1000,
      ...Object.fromEntries(keys.map((k) => [k, r.quality[k] === 'INVALID' ? undefined : r.values[k]])),
    }));
  target.innerHTML =
    chart(rows, keys) +
    `<p class="space muted">TM ${S.last.seq} · generación ${time(S.last.utc)} · recepción ${iso(S.last.received).slice(11, -1)} · registro ${iso(S.last.wall).slice(0, 19)} UTC</p>`;
}
function lane(tag, items) {
  const parts = items
    .filter((p) => p.b > S.t && p.a < S.t + zoom)
    .map((p) => {
      const left = Math.max(0, (100 * (p.a - S.t)) / zoom),
        w = Math.min(100 - left, (100 * (p.b - S.t)) / zoom - left);
      const info = esc(p.label + ' · ' + utc(p.a) + ' / ' + utc(p.b));
      return `<${p.act ? 'button' : 'span'} class="interval ${p.cls || ''}" title="${info}" aria-label="${info}" style="left:${left}%;width:${w}%" ${p.act ? 'data-act="' + p.act + '" data-id="' + esc(p.id) + '"' : ''}></${p.act ? 'button' : 'span'}>`;
    });
  return `<div class="lane"><span class="mono">${tag}</span><div class="rail">${parts.join('')}</div></div>`;
}
function timeline() {
  const at = draftAt ?? S.t + 5;
  return `<div class="timeline" tabindex="0" role="region" aria-label="Ventanas y reserva de misión">${line(...[600, 5400, 43200].map((v, i) => button('zoom', ['10 min', '90 min', '12 h'][i], v, zoom === v ? 'primary tight' : 'tight')))}<div class="lane"><span class="cap">UTC</span><div class="axis">${[0, 0.25, 0.5, 0.75, 1].map((k) => '<span>' + utc(S.t + k * zoom).slice(0, 5) + '</span>').join('')}</div></div>${ids
    .map((id) =>
      lane(
        id,
        S.contacts
          .filter((p) => p.station === id)
          .map((p) => ({
            a: p.aos,
            b: p.los,
            label: id,
            act: 'window',
            id: p.aos,
            cls: S.now.sites.find((x) => x.id === id).available ? '' : 'off',
          }))
      )
    )
    .join('')}
 ${lane(
   'Eclipse',
   S.eclipses.map((e) => ({ a: e.start, b: e.end, label: 'Eclipse', cls: 'night' }))
 )}
 ${lane(
   'Actividad',
   S.commands
     .filter((c) => !['CANCELADO', 'RECHAZADO'].includes(c.status))
     .map((c) => ({
       a: c.at,
       b: c.end,
       label: c.id + ' ' + c.code,
       act: 'inspect',
       id: c.id,
       cls: 'activity',
     }))
 )}
 <label class="lane"><span class="mono">Reserva</span><input type="range" id="cursor" step="5" min="${S.t + 5}" max="${S.t + zoom}" value="${at}"></label>
 <small>Elegí una ventana o mové la marca de reserva. Intervalos UTC de misión, paso 5 s.</small></div>`;
}
function queue() {
  return panel(
    'Calendario y cola',
    table(
      ['ID', 'T+ / UTC', 'Est.', 'Orden', 'Estado', 'Acción'],
      S.commands
        .slice()
        .reverse()
        .map(
          (c) =>
            `<tr><td>${button('inspect', c.id, c.id, 'tight')}</td><td>${c.at} / ${utc(c.at)}</td><td>${c.station}</td><td>${c.code} ${esc(c.args.id || '')}${c.critical ? ' ◆' : ''}</td><td class="${['RECHAZADO', 'TIEMPO AGOTADO'].includes(c.status) ? 'warn' : ''}">${c.status}</td><td>${c.status === 'SOLICITADO' && permit('approve') ? button('approve', 'Aprobar', c.id) : ''}${c.status === 'APROBADO' && permit('release') ? button('release', 'Liberar', c.id, 'primary') : ''} ${['SOLICITADO', 'APROBADO', 'EN COLA'].includes(c.status) && permit('cancel') ? button('cancel', 'Cancelar', c.id) : ''}</td></tr>`
        ),
      'Sin reservas. La liberación de una orden requiere control de nave.'
    ) + '<div id="trace"></div>',
    S.commands.length + ' solicitudes'
  );
}
function trace(id) {
  const c = S.commands.find((c) => c.id === id);
  if (!c || !$('#trace')) return;
  $('#trace').innerHTML =
    pad(
      `<p class="mono amber">${id} · ${c.code} ${esc(JSON.stringify(c.args))} · límite T+${c.deadline}</p>` +
        (S.centro ? row('Origen', c.native ? 'Yamcs · ' + esc(c.native.slice(0, 12)) : 'Meridiano') : '')
    ) +
    table(
      ['Hora', 'Fase', 'Responsable', 'Evidencia'],
      c.history.map(
        (h) =>
          `<tr><td>${utc(h.t)}</td><td>${h.status}</td><td title="${h.by}">${h.by.slice(0, 10)}</td><td class="text">${esc(h.reason)}</td></tr>`
      )
    );
}
function planning() {
  const at = Math.max(S.t + 5, draftAt || 0);
  const budget = S.projection;
  return (
    title(
      'Planificación de misión',
      line(
        `<span class="mono">${iso(S.epoch + S.t * 1000).slice(0, 10)} · HORIZONTE 12 H</span>`,
        ...(S.centro
          ? [
              link('/mct6?grupo=PLAN', 'Plan en Open MCT'),
              link('/mct6?grupo=agenda', 'Ejecución'),
              link('/mct6?grupo=RECURSOS', 'Recursos'),
            ]
          : [])
      )
    ) +
    stack(
      grid(
        stack(
          panel('Línea de tiempo', timeline(), 'Actividad · contacto · eclipse'),
          panel('Ventanas disponibles', contacts(), 'UTC · AOS incluido / LOS excluido'),
          panel(
            'Próximas sombras',
            table(
              ['Entrada', 'Salida', 'Duración'],
              S.eclipses.map(
                (e) =>
                  `<tr><td>${utc(e.start)}</td><td>${utc(e.end)}</td><td>${dur(e.duration)}</td></tr>`
              )
            )
          )
        ),
        stack(
          panel(
            'Reserva de carga útil',
            pad(
              form(
                'plan',
                stack(
                  select(
                    'Actividad',
                    'kind',
                    opt(
                      {
                        PAIR: 'Secuencia · adquirir y descargar',
                        PAY_ACQUIRE: 'Adquirir',
                        PAY_DOWNLINK: 'Descargar',
                      },
                      planKind
                    )
                  ),
                  `<div class="toolbar">${input('Producto', 'id', 'IMG01', 'pattern="[A-Z][A-Z0-9_\\x2D]{0,11}" maxlength="12"')}${select('Prioridad', 'priority', opts(['1', '2', '3'], '2'))}</div>`,
                  `<div class="toolbar">${input('Inicio T+ (s)', 'at', at, 'type="number" min="0" step="5"')}${select('Estación de bajada', 'station', opts(['AUTO', ...ids], 'AUTO'))}</div>`,
                  input(
                    'Bajada T+ (s) · para secuencia',
                    'down',
                    at + 40,
                    'type="number" min="0" step="5"'
                  ),
                  '<small>30 s de luz · 48 MiB · 25 s de reserva de contacto. La carga de la secuencia requiere liberación durante un pase.</small>'
                ),
                'Validar y reservar'
              ) || 'Acceso de consulta.'
            )
          ),
          panel(
            'Proyección de energía',
            split(
              metric('Mínimo 12 h', num(budget.min_soc), '%', budget.min_soc < 25 ? 'warn' : ''),
              metric('Hasta reserva', num(budget.dark_minutes, 0), 'min sin sol'),
              metric('Espacio neto', num(budget.free, 0), 'MiB')
            ) +
              pad(
                chart(
                  budget.curve.map((k) => ({ ...k, x: k.t, curve: true })),
                  ['soc'],
                  ['Batería estimada · %']
                ) +
                  '<p class="muted">Proyección de tierra con última carga observada. Reserva del 25 %. No sustituye la medición.</p>'
              ),
            'TM + modelo'
          )
        )
      ),
      queue(),
      products()
    )
  );
}
function stations() {
  return (
    title(
      'Estaciones terrestres',
      `<span class="mono">SELECCIÓN · ${S.selection} / SEGUIMIENTO · ${S.now.station || 'LOS'}</span>`
    ) +
    stack(
      panel(
        'Servicios y recepción',
        table(
          [
            'Estación',
            'Disponibilidad',
            'Seguimiento',
            'Azimut',
            'Elevación',
            'Tramas',
            'Perdidas',
            'Última',
            'Reservas',
          ],
          S.now.sites.map(
            (p) =>
              `<tr><td>${p.id} · ${p.name}</td><td>${p.failed ? 'FALLA' : p.maintenance ? 'MANTENIMIENTO' : 'Disponible'}</td><td>${S.now.station === p.id ? 'Asignada' : p.visible ? 'Visible' : 'Fuera de pase'}</td><td>${num(p.az)}°</td><td>${num(p.el)}°</td><td>${p.received}</td><td>${p.lost}</td><td>${p.last === null ? '—' : utc(p.last)}</td><td>${
                S.commands
                  .filter(
                    (c) =>
                      c.station === p.id &&
                      c.at >= S.t &&
                      ['SOLICITADO', 'APROBADO', 'EN COLA'].includes(c.status)
                  )
                  .map((c) => c.id)
                  .join(' ') || '—'
              }</td></tr>`
          )
        ),
        'Geometría simulada · máscara 10°'
      ),
      grid(
        stack(
          panel('Próximos contactos', contacts()),
          panel(
            'Transferencias posibles',
            table(
              ['De', 'A', 'Inicio común', 'Fin', 'Segundos'],
              S.contacts.flatMap((p) =>
                p.overlaps
                  .filter((w) => w.start > p.aos)
                  .map(
                    (w) =>
                      `<tr><td>${p.station}</td><td>${w.with_site}</td><td>${utc(w.start)}</td><td>${utc(w.end)}</td><td>${w.end - w.start}</td></tr>`
                  )
              )
            )
          )
        ),
        stack(
          panel(
            'Operación de estación',
            pad(
              form(
                'station',
                stack(
                  select('Estación', 'name', opts(['AUTO', ...ids], S.selection)),
                  select(
                    'Acción',
                    'operation',
                    opt({
                      select: 'Seleccionar',
                      maintenance: 'Retirar de servicio',
                      recover: 'Recuperar en mantenimiento',
                      enable: 'Habilitar',
                    })
                  ),
                  input('Motivo', 'reason')
                ),
                'Confirmar intervención'
              ) || 'Sólo lectura.'
            )
          ),
          panel(
            'Estado del transporte',
            row(
              'Recepción',
              !S.now.station
                ? S.now.sites.some((p) => p.visible)
                  ? 'Sin estación utilizable'
                  : 'Fuera de cobertura'
                : S.previous === 'unexpected'
                  ? 'Ausencia inesperada'
                  : S.previous === 'los'
                    ? 'Esperando recepción'
                    : 'Con datos'
            ) +
              row('Antigüedad', S.projection.age + ' s') +
              row('Servicio asignado', 'TM, TC y productos simulados') +
              pad(button('procedure', 'Consultar FL-05', 'FL-05'))
          )
        )
      )
    )
  );
}

let analysisWindow = null;
function intervalPanel() {
  const url = new URLSearchParams(location.search);
  const mismatch = url.has('run') && url.get('run') !== S.run;
  const a = Number(url.get('start')),
    b = Number(url.get('end'));
  const valid =
    !mismatch &&
    Number.isSafeInteger(a) &&
    Number.isSafeInteger(b) &&
    0 < a &&
    a < b &&
    b < 4102444800000;
  const values =
    analysisWindow ||
    (valid
      ? { start: a, end: b }
      : { start: Math.max(S.epoch, S.last.utc - 600000), end: Math.max(S.epoch + 5000, S.last.utc) });
  const field = (label, key) => {
    const t =
      Number.isSafeInteger(values[key]) && values[key] > 0 && values[key] < 4102444800000
        ? values[key]
        : S.last.utc;
    return input(label, key, iso(t).slice(0, -1), 'type="datetime-local" step="0.001"');
  };
  return panel(
    'Intervalo de generación',
    pad(
      (mismatch
        ? '<p class="warn">El enlace corresponde a otro ciclo. Elegí un intervalo de la misión actual.</p>'
        : '') +
        `<form id="rango7"><div class="toolbar">${field('Desde UTC', 'start')}${field('Hasta UTC', 'end')}
      <button type="submit">Examinar recepciones</button></div></form><div class="space" id="resultado7">${intervalLinks(values)}</div>`
    ),
    'Archivo del ciclo · UTC'
  );
}
function intervalLinks(bounds) {
  const parameters = new URLSearchParams({ start: bounds.start, end: bounds.end, run: S.run });
  const info = bounds.report
    ? (bounds.total !== S.total
        ? '<p class="warn">Hay nuevas entregas. Repetí la consulta para actualizar el corte.</p>'
        : '') + bounds.report
    : '';
  return (
    line(
      link('/mct6?grupo=GENERAL&' + parameters, 'Open MCT · estado'),
      link('/mct6?grupo=registro&' + parameters, 'Recepciones'),
      link(yamcsUrl(bounds, 'telemetry/packets'), 'Yamcs · paquetes'),
      link(yamcsUrl(bounds, 'telemetry/parameters/Austral6/TCS_BAT_A/-/chart'), 'Yamcs · sonda A')
    ) + info
  );
}
async function inspectBounds(f) {
  const target = $('#resultado7');
  const start = Date.parse(f.elements.start.value + 'Z');
  const end = Date.parse(f.elements.end.value + 'Z');
  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end) ||
    end <= start ||
    start <= 0 ||
    end >= 4102444800000
  ) {
    target.textContent = 'Verificá el comienzo y el final del intervalo UTC.';
    return;
  }
  const run = S.run;
  target.textContent = 'Leyendo archivo…';
  const args = new URLSearchParams({ start, end, run });
  const submit = f.querySelector('button');
  submit.disabled = true;
  let res;
  try {
    res = await load('/api/ingenieria/intervalo?' + args, { signal: AbortSignal.timeout(30000) });
  } catch (e) {
    target.textContent = 'No se pudo consultar el archivo del ciclo.';
    throw e;
  } finally {
    submit.disabled = false;
  }
  if (run !== S.run || !target.isConnected) return;
  const rows = res.rows;
  const seq = new Set(rows.map((x) => x.seq));
  const nums = [...seq];
  const missing = seq.size ? Math.max(...nums) - Math.min(...nums) + 1 - seq.size : 0;
  const sampled = rows.length ? [rows[0], rows.at(-1)].slice(0, Math.min(2, rows.length)) : [];
  const report =
    `<p class="space mono">${rows.length} recepciones · ${seq.size} secuencias · ${missing} ausentes entre extremos</p>` +
    (res.clipped ? '<p class="warn">Intervalo recortado. Reducí el período.</p>' : '') +
    table(
      ['TM', 'Generación', 'Recepción SIM', 'Registro civil'],
      sampled.map(
        (x) =>
          `<tr><td>${x.seq}</td><td>${iso(x.utc)}</td><td>${iso(x.received)}</td><td>${iso(x.wall)}</td></tr>`
      ),
      'Sin recepciones en el intervalo.'
    ) +
    '<small>Primera y última entrega en orden de recepción. Contrastá los huecos con las ventanas de estación.</small>';
  analysisWindow = { start, end, report, total: S.total };
  target.innerHTML = intervalLinks(analysisWindow);
  delete f.dataset.dirty;
}
function commands() {
  const spec = C.commands[code];
  const catalog = Object.entries(C.commands).sort((a, b) =>
    a[1].subsystem.localeCompare(b[1].subsystem)
  );
  const args = Object.entries(spec.args)
    .map(([k, v]) =>
      v.kind === 'enum'
        ? select(v.label, k, opts(v.choices, v.default))
        : v.kind === 'bool'
          ? select(v.label, k, opt({ false: 'Desactivar', true: 'Activar' }, String(v.default)))
          : input(
              v.label,
              k,
              v.default,
              v.kind === 'int' ? `type="number" min="${v.min}" max="${v.max}"` : 'maxlength="12"'
            )
    )
    .join('');
  const request = form(
    'order',
    stack(
      `<div class="toolbar">${args}</div><div class="toolbar">${input('Ejecución T+ (s)', 'at', S.t, 'type="number" min="0" step="5"')}${select('Emplazamiento', 'station', opts(['AUTO', ...ids], S.selection))}</div>`
    ),
    'Solicitar orden'
  );
  const tc = panel(
    'Catálogo de telecomandos',
    pad(
      stack(
        select(
          'Subsistema / identificador / acción',
          'command',
          opt(
            Object.fromEntries(catalog.map(([k, v]) => [k, v.subsystem + ' / ' + k + ' · ' + v.label])),
            code
          )
        ),
        `<p class="${spec.critical ? 'amber' : 'blue'}">${spec.critical ? '◆ Exige aprobación independiente de Dirección' : 'Regla nominal · controlador'} · ${spec.timeout} s</p>`,
        `<p>${esc(spec.preconditions)}</p><p><strong>Verificar</strong> · ${esc(spec.verification)}</p><p class="muted">${esc(spec.alternative)}</p>`,
        request || '<p>Catálogo de consulta para tu función.</p>'
      )
    ),
    catalog.length + ' TC'
  );
  return (
    title(
      'Telemetría y mando',
      line(
        link('/api/ingenieria/xtce', 'Diccionario XTCE'),
        link('/api/ingenieria/binario', 'Lote binario'),
        ...(S.centro
          ? [link(yamcsUrl(), 'Yamcs · listas'), link('/mct6?grupo=GENERAL', 'Open MCT')]
          : [link('/mct6', 'Open MCT')])
      )
    ) +
    stack(
      grid(
        tc,
        stack(
          panel(
            'Telemetría recibida',
            row('Marca de generación', iso(S.last.utc)) +
              row('Recepción simulada', iso(S.last.received)) +
              row('Registro del anfitrión', iso(S.last.wall)) +
              row('Antigüedad simulada', S.projection.age + ' s') +
              row('TC recibidos a bordo', V.OBC_TC_COUNT) +
              row('Marca de orden', V.OBC_TC_TAG) +
              (S.centro
                ? row('Yamcs persistente', '<span id="archive7"></span>') +
                  '<div id="ledger7"></div>' +
                  pad(
                    line(
                      link(yamcsUrl(null, 'commanding/history'), 'Historial de TC'),
                      permit('order') ? link(yamcsUrl(null, 'commanding/send'), 'Mando en Yamcs') : ''
                    ) +
                      '<small>Una sola cola. Revisá el estado del TC antes de repetir una solicitud desde otra consola.</small>'
                  )
                : '') +
              pad(
                line(
                  button(
                    'yamcs',
                    S.centro ? 'Verificar lote local' : 'Contrastar con Yamcs',
                    '',
                    S.centro ? '' : 'primary'
                  ),
                  link('/api/ingenieria/estado', 'Calidad del enlace')
                )
              ) +
              '<div id="yamcs"></div>',
            S.total + ' tramas'
          ),
          alarmTable()
        )
      ),
      queue(),
      S.centro ? intervalPanel() : ''
    )
  );
}
function yamcs(data) {
  const target = $('#yamcs');
  if (!target || !data) return;
  target.innerHTML =
    pad(
      `<p class="mono blue">${esc(data.engine)} · ${data.packets} tramas · ${data.compared} valores</p><p>Hasta ${iso(data.last_utc)} · corte ${esc(data.run)}</p>` +
        (data.stale || S.last.utc !== data.last_utc || data.run !== S.run
          ? '<p class="warn">Lote histórico. Repetí el contraste antes de verificar.</p>'
          : '')
    ) +
    table(
      ['TM', 'ID', 'Valor', 'Límite', 'Calidad'],
      data.alarms
        .slice(-16)
        .reverse()
        .map(
          (a) =>
            `<tr><td>${a.seq}</td><td>${esc(a.id)}</td><td>${num(a.value, 2)}</td><td>${esc(a.level)}</td><td>${esc(a.quality)}</td></tr>`
        ),
      'Sin cruces de umbral en el lote.'
    );
}
function procedures() {
  const d = C.procedures[proc],
    r = S.procedures[proc] || { steps: [], status: 'ABIERTO' };
  const index = panel(
    'Biblioteca de vuelo',
    Object.entries(C.procedures)
      .map(
        ([key, p]) =>
          `<div class="row">${button('procedure', key, key, proc === key ? 'primary' : '')}<span>${esc(p.name)}</span></div>`
      )
      .join('')
  );
  const head = pad(
    `<h3>${esc(d.name)}</h3><p>${esc(d.goal)}</p><p><strong>Aplicación</strong> · ${esc(d.when)}</p><p>${esc(d.limit)}</p>`
  );
  const steps = pad(
    `<ol>${d.steps.map((text, i) => `<li class="${i === r.steps.length ? 'amber' : ''}">${esc(text)}${r.steps[i] ? `<p class="muted mono">TM ${r.steps[i].tm} · ${esc(r.steps[i].text)}</p>` : ''}</li>`).join('')}</ol><p><b>Resultado</b> · ${esc(d.expected)}</p><p><b>Interrupción</b> · ${esc(d.stop)}</p><p><b>Escalar a</b> · ${esc(d.escalation)}</p><p>${esc(d.closure)}</p>`
  );
  const controls = pad(line(...d.commands.map((k) => button('choose', k, k, 'tight'))));
  const assist =
    r.status === 'ABIERTO'
      ? pad(
          form(
            'procedure',
            stack(
              note('Evidencia del paso o motivo de interrupción'),
              select(
                'Actualizar ejecución',
                'status',
                opts([r.steps.length === d.steps.length ? 'CERRADO' : 'PASO', 'INTERRUMPIDO'])
              )
            ),
            'Registrar evidencia'
          )
        )
      : pad(esc(r.closure?.text));
  return (
    title('Procedimientos operacionales') +
    grid(
      stack(
        index,
        panel(
          'Parámetros a contrastar',
          d.channels.length ? fields(d.channels) : pad('Consultar la evidencia del aula terrestre.')
        )
      ),
      panel(
        proc + ' / v' + d.version,
        head + steps + controls + assist,
        r.status + ' · ' + r.steps.length + '/' + d.steps.length
      ),
      'reversed'
    )
  );
}
function ground() {
  if (S.course && !S.centro)
    return (
      title('Alcance de Essential') +
      panel(
        'Práctica local',
        pad(
          '<p>Esta sesión sólo utiliza procesos de vuelo, enlace y operación locales. Para investigar infraestructura de la estación, usá Operations o Cyber Range con un libro nuevo.</p><a href="/#puestos">Consultar puestos en el Hub →</a>'
        )
      )
    );
  const cyber = area === 'security';
  if (S.centro) return gc7(cyber);
  const services = cyber
    ? [
        ['Wazuh · investigación', 'https://localhost:18443/app/login'],
        ['Keycloak · administración de aula', 'http://127.0.0.6:18086/admin/aula/console/'],
      ]
    : [
        ['Zabbix · infraestructura', 'http://127.0.0.3:18081/zabbix.php?action=latest.view'],
        ['Yamcs · archivo del centro inicial', 'http://127.0.0.2:18090/'],
      ];
  return (
    title(cyber ? 'Operaciones de seguridad' : 'Infraestructura terrestre') +
    grid(
      stack(
        panel(
          'Consolas oficiales',
          services.map(([n, url]) => pad(link(url, n))).join('') +
            pad(
              'El centro inicial y el aula tienen archivos independientes. La administración de aula sólo está disponible mientras el entorno descartable está iniciado.'
            )
        ),
        panel(
          'Entorno de entrenamiento',
          pad(
            stack(
              '<p>En una terminal privada, con la copia de esta estación, iniciá el ejercicio mediante Tierra.</p>',
              `<pre>.\\scripts\\Tierra.cmd aula --copia cierre-01 --ejercicio ${cyber ? 'identidad' : 'servicio'}</pre>`,
              link('http://127.0.0.6:18087/entrar', 'Acceso de ingeniería de aula'),
              line(...(cyber ? ['SEC-01', 'SEC-02'] : ['GS-01']).map((k) => button('procedure', k, k)))
            )
          )
        ),
        panel(
          'Dependencias',
          pad(
            `<pre>${cyber ? 'Agente → Manager → Indexer → Dashboard\nKeycloak → sesión → aplicación' : 'Endpoint → red privada → sonda Zabbix\nPostgreSQL → Server → frontend'}</pre>`
          )
        )
      ),
      stack(
        panel('Último ensayo de aula', '<div id="cases"></div>', 'Evidencia aislada'),
        panel(
          'Adjuntos del turno',
          S.evidence.map((e) => row(e.domain, esc(e.id))).join('') || msg('Sin evidencias importadas.')
        )
      ),
      'equal'
    )
  );
}
async function evidence() {
  const el = $('#cases'),
    filter = area === 'security' ? ['E', 'F'] : ['D'];
  const { result: r } = await load('/api/ground');
  if (!el.isConnected) return;
  el.innerHTML = r
    ? pad(
        `<p class="cap">${r.validation ? 'Validación automatizada' : 'Ejercicio'} · ${esc(r.measured_at)} · ${esc(r.run_id)}</p>`
      ) +
      filter
        .map((k) => {
          const c = r.cases[k];
          return c
            ? pad(
                stack(
                  `<h3>${k} · ${c.ok ? 'Comprobado' : 'Sin confirmar'}</h3><p>${esc(c.expected)}</p>`,
                  `<details><summary>Resultados observados</summary><pre>${esc(JSON.stringify(c.observed, null, 2))}</pre></details>`,
                  permit('import')
                    ? button('import', 'Adjuntar evidencia de aula', k + '-' + r.run_id)
                    : ''
                )
              )
            : '';
        })
        .join('')
    : msg('Sin evidencia de Tierra verificada para esta modalidad.');
}
function journal() {
  const cases = S.incidents
    .slice()
    .reverse()
    .map((c) => {
      const next = {
        ABIERTO: 'DIAGNÓSTICO',
        DIAGNÓSTICO: 'INTERVENCIÓN',
        INTERVENCIÓN: 'VERIFICACIÓN',
        VERIFICACIÓN: 'CERRADO',
      }[c.status];
      return panel(
        c.id + ' · ' + c.domain,
        pad(
          stack(
            ...c.steps.map(
              (i) =>
                `<p><span class="mono blue">${i.stage} · TM ${i.tm} ${esc(i.ref)}</span><br>${esc(i.text)}</p>`
            ),
            next
              ? form(
                  'follow',
                  stack(
                    `<input name="id" type="hidden" value="${c.id}"><input name="status" type="hidden" value="${next}">`,
                    note('Evidencia para ' + next.toLowerCase()),
                    '<label>Referencia opcional<input name="ref"></label>'
                  ),
                  'Registrar ' + next.toLowerCase()
                )
              : ''
          )
        ),
        c.status
      );
    });
  return (
    title('Bitácora operacional') +
    grid(
      stack(
        panel('Sucesos del turno', '<div class="scroll">' + log(160) + '</div>', 'Hora de misión · UTC'),
        panel(
          'Decisión',
          pad(form('note', note('Decisión y fundamento'), 'Anotar en bitácora') || 'Sólo lectura.')
        )
      ),
      stack(
        panel(
          'Abrir expediente',
          pad(
            form(
              'incident',
              stack(
                select('Dominio', 'domain', opts(['MISIÓN', 'TÉCNICO', 'SEGURIDAD'])),
                note('Observación y alcance'),
                '<label>Referencia opcional · TC, alarma, procedimiento o adjunto<input name="ref"></label>'
              ),
              'Registrar caso'
            ) || 'Sólo lectura.'
          )
        ),
        ...cases
      ),
      'equal'
    )
  );
}
function shift() {
  const r = S.handover;
  return (
    title('Relevo de turno') +
    grid(
      stack(
        panel(
          'Estado a transferir',
          row('Ciclo', S.run) +
            row('Trama / antigüedad', S.last.seq + ' / ' + S.projection.age + ' s') +
            row('Casos abiertos', S.incidents.filter((i) => i.status !== 'CERRADO').length) +
            row(
              'Actividades por revisar',
              S.commands.filter((i) => !['VERIFICADO', 'CANCELADO'].includes(i.status)).length
            ) +
            row('Procedimientos', Object.keys(S.procedures).length)
        ),
        alarmTable(),
        panel(
          'Parte del turno',
          pad(
            form(
              'handover',
              note('Restricciones, prioridades y comprobaciones pendientes'),
              'Generar informe de relevo'
            ) || 'Sólo lectura.'
          )
        )
      ),
      stack(
        panel(
          'Último informe',
          r
            ? pad(
                stack(
                  `<h3>${iso(r.wall)}</h3><p>${esc(r.next)}</p>`,
                  link('/api/handover', 'Descargar informe completo'),
                  `<pre>${esc(JSON.stringify({ ...r, journal: undefined }, null, 2))}</pre>`
                )
              )
            : msg('Todavía no se generó un parte.')
        ),
        review()
      ),
      'equal'
    )
  );
}
function review() {
  return S.closed
    ? panel(
        'Debriefing',
        pad(
          stack(
            ...S.tasks.map(
              (x) =>
                `<p class="mono">T+${x.at} · ${esc(S.faults[x.fault])} · ${x.error ? esc(x.error) : x.done ? 'Aplicada' : 'Pendiente'}</p>`
            ),
            S.grade
              ? `<p>Diagnóstico ${S.grade.diagnosis}/4 · Intervención ${S.grade.decision}/4 · Verificación ${S.grade.verification}/4</p><p>${esc(S.grade.text)}</p>`
              : 'A la espera de evaluación.'
          )
        )
      )
    : '';
}
function instructor() {
  if (S.course && S.closed)
    return panel(
      'Evaluación de práctica',
      pad('<a href="/#revision">Revisar la entrega en el Hub →</a>')
    );
  const programs = S.course ? [] : S.centro?.scenarios || [];
  const program = programs.find((x) => x.id === S.centro.scenario);
  const status = S.closed
    ? S.grade
      ? form(
          'exercise',
          stack(
            scenarioSelect(),
            select(
              'Modalidad',
              'mode',
              opt({ operativo: 'Entrenamiento operativo', guiado: 'Práctica guiada' })
            ),
            input('Objetivo público', 'goal', program?.description || S.goal)
          ),
          'Abrir nuevo turno'
        )
      : form(
          'grade',
          stack(
            ...['diagnosis', 'decision', 'verification'].map((k, i) =>
              select(
                ['Diagnóstico', 'Pertinencia de la decisión', 'Verificación'][i],
                k,
                opts(['0', '1', '2', '3', '4'])
              )
            ),
            note('Fundamento y devolución')
          ),
          'Cerrar evaluación'
        )
    : form('finish', input('Motivo de cierre', 'reason'), 'Finalizar y revelar eventos');
  return (
    title('Instrucción del ejercicio') +
    grid(
      stack(
        panel(
          'Agenda privada',
          table(
            ['Hora', 'Evento', 'Estado'],
            S.tasks.map(
              (e) =>
                `<tr><td>${utc(e.at)}</td><td class="text">${esc(S.faults[e.fault])}</td><td>${e.error ? esc(e.error) : e.done ? 'Aplicado' : 'Pendiente'}</td></tr>`
            )
          ) +
            (!S.closed
              ? pad(
                  form(
                    'inject',
                    stack(
                      select('Evento simulado', 'fault', opt(S.faults)),
                      input('T+ en segundos', 'at', S.t + 5, 'type="number" step="5" min="5"')
                    ),
                    'Programar evento'
                  )
                )
              : '')
        ),
        review()
      ),
      stack(
        panel('Ejercicio · ' + S.mode, pad(stack(esc(S.goal), status))),
        programs.length && !S.grade
          ? panel(
              'Escenarios de entrenamiento',
              pad(
                '<small>Al cerrar y calificar el ciclo, elegí escenario, modalidad y objetivo público para el siguiente turno.</small>'
              ) +
                table(
                  ['Programa', 'Objetivo propuesto'],
                  programs.map(
                    (x) =>
                      `<tr><td class="text">${esc(x.label)}</td><td class="text">${esc(x.description)}</td></tr>`
                  )
                ),
              'Guiado u operativo'
            )
          : '',
        panel('Evidencia del equipo', log(14))
      ),
      'equal'
    )
  );
}

// Conservar el foco al repintar una misma vista. Evitar trasladarlo a una
// autorización, liberación o cancelación nueva que aún no se revisó.
function focusKey() {
  const el = document.activeElement;
  if (!el?.matches('#desk :focus-visible')) return;
  if (el.matches('select[name=command]')) return 'select[name=command]';
  if (el.matches('[data-bus]')) return '[data-bus="' + CSS.escape(el.dataset.bus) + '"]';
  const { act, id } = el.dataset;
  if (act === 'go' && !el.closest('#nav')) return;
  if (['go', 'step', 'speed', 'sub', 'zoom', 'parameter'].includes(act))
    return '[data-act="' + act + '"][data-id="' + CSS.escape(id) + '"]';
}
function render() {
  const remembered = focusKey();
  V = S.last.values;
  const pages = {
    apertura: aperture,
    overview,
    health,
    planning,
    stations,
    commands,
    procedures,
    ground,
    security: ground,
    journal,
    shift,
    instructor,
  };
  if (!permit('inject') && area === 'instructor') area = 'overview';
  if (area === 'apertura' && !S.centro) area = 'overview';
  $('#desk').hidden = false;
  $('#login').hidden = true;
  $('#nav').innerHTML = Object.keys(modes)
    .filter((k) => k !== 'instructor' || permit('inject'))
    .filter((k) => k !== 'apertura' || S.centro)
    .filter(
      (k) =>
        !S.course ||
        !['ground', 'security'].includes(k) ||
        (S.centro && (k !== 'security' || S.centro.ground.interfaces?.cyber))
    )
    .map(
      (k, i) =>
        `<button type="button" data-act="go" data-id="${k}" aria-current="${area === k}">${window.Vector ? Austral.icon(k) : '<span>' + String(i + (S.centro ? 0 : 1)).padStart(2, '0') + '</span>'}${modes[k]}</button>`
    )
    .join('');
  $('#who').innerHTML = esc(S.user) + `<small>${esc(S.roles.join(' · '))}</small>`;
  const signal = !S.now.station
    ? S.now.sites.some((p) => p.visible)
      ? 'Sin estación utilizable'
      : 'LOS previsto'
    : S.previous === 'los'
      ? 'Esperando recepción'
      : S.previous === 'unexpected'
        ? 'Falta TM'
        : S.last.station + ' / TM';
  $('#clockbar').innerHTML =
    `<span><span class="cap">${S.speed ? 'Misión UTC ≈' : 'Misión UTC'}</span><strong id="clock9" title="Reloj visual entre pasos de 5 s. Las muestras conservan su UTC.">${utc(S.t)}</strong></span><span class="mono" id="elapsed9">T+${dur(S.t)}</span><span class="mono ${S.previous === 'unexpected' ? 'critical' : 'blue'}">${signal} ${S.last.seq} · ${S.projection.age} s</span>
 <span class="push cap amber">${S.closed ? 'Cerrado' : S.speed ? '×' + S.speed : 'Pausa'}</span>` +
    (permit('step') && !S.closed
      ? line(
          ...[0, 1, 5, 30].map((k) =>
            button('speed', k ? k + '×' : 'Pausa', k, S.speed === k ? 'current' : '')
          ),
          button('step', '+5 s', 5),
          S.course?.introductory ? button('step', '+40 s', 40) : '',
          button('step', '+60 s', 60),
          button('next', 'Próx. AOS')
        )
      : '');
  $('#main').innerHTML = pages[area]();
  if (window.Vector && area === 'overview') Vector.trend();
  services7(deferred || S);
  if ($('#scenario-info'))
    $('#scenario-info').textContent =
      S.centro.scenarios.find((x) => x.id === $('select[name=scenario]').value)?.description || '';
  $('#foot').innerHTML =
    `<span>SOC-L / AUSTRAL · ${S.validation ? 'VALIDACIÓN AISLADA' : S.mode.toUpperCase()} · ${S.run} / R${S.revision}</span><span>ANFITRIÓN ${iso(S.wall).slice(0, 19)} UTC · SIN RF</span>`;
  if ($('#trace')) trace(detail || S.commands.at(-1)?.id);
  if ($('#plot')) {
    parameter(plotKeys[0]);
    plot(plotKeys).catch((e) => announce(e.message));
  }
  if ($('#cases')) evidence().catch((e) => announce(e.message));
  if ($('#yamcs')) yamcs(reading);
  if (S.course && !S.centro) {
    const check = $('button[data-act="yamcs"]');
    if (check) {
      check.disabled = true;
      check.textContent = 'Requiere Operations';
    }
  }
  if (area === 'planning') $('select[name=kind]')?.dispatchEvent(new Event('change', { bubbles: true }));
  if (remembered) $(remembered)?.focus();
}
function navigate(name) {
  const keyboard = document.activeElement?.matches('#desk :focus-visible');
  const fromNav = document.activeElement?.closest('#nav');
  if (deferred) {
    S = deferred;
    deferred = null;
  }
  area = name;
  if (location.hash !== '#' + area) history.replaceState(null, '', '#' + area);
  render();
  if (keyboard && !fromNav) {
    $('#main').focus({ preventScroll: true });
    $('#main').scrollIntoView({ block: 'start' });
  } else {
    window.scrollTo(0, 0);
    $('#nav [aria-current=true]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }
}
let clockAnchor;
function clockTick() {
  const a = clockAnchor;
  if (!a || !S?.speed || a.run !== S.run || a.t !== S.t || a.speed !== S.speed || document.hidden)
    return;
  const clock = $('#clock9');
  if (!clock) return;
  const delta = (performance.now() - a.start) / 1000;
  const shown = a.t + Math.min(4, Math.floor(a.phase + delta * a.speed));
  const stamp = utc(shown);
  if (clock.textContent !== stamp) {
    clock.textContent = stamp;
    $('#elapsed9').textContent = 'T+' + dur(shown);
    const timer = $('.timer9[data-end]');
    if (timer?.dataset.end) timer.textContent = dur(Math.max(0, Number(timer.dataset.end) - shown));
  }
}
async function refresh(force = false) {
  if (pending) return;
  pending = true;
  try {
    const state = await load('/api/state', { signal: AbortSignal.timeout(12000) });
    clockAnchor = Number.isFinite(state.visual_phase)
      ? {
          t: state.t,
          run: state.run,
          phase: state.visual_phase,
          speed: state.speed,
          start: performance.now(),
        }
      : null;
    if (!C) C = await load('/api/catalog');
    if (S && (S.run !== state.run || String(S.roles) !== String(state.roles))) force = true;
    if (!S && state.centro && !Object.hasOwn(modes, location.hash.slice(1))) area = 'apertura';
    if (!force && S && S.revision === state.revision) {
      if (S.centro && state.centro) {
        S = state;
        services7(state);
      }
      return;
    }
    if (
      !force &&
      (busy || document.activeElement?.closest('form') || document.querySelector('form[data-dirty]'))
    ) {
      if (state.centro) {
        deferred = state;
        services7(state);
      }
      return;
    }
    if (S && S.run !== state.run) {
      reading = null;
      detail = '';
      draftAt = null;
      analysisWindow = null;
    }
    deferred = null;
    S = state;
    render();
  } finally {
    pending = false;
  }
}
async function send(payload) {
  if (busy) return;
  if (S.speed && !['speed'].includes(payload.action)) {
    announce('Pausá el reloj para confirmar sobre una revisión estable.');
    return;
  }
  busy = true;
  announce('');
  try {
    const rev =
      payload.action === 'speed' && payload.speed === 0
        ? (await load('/api/state')).revision
        : S.revision;
    await load('/api/action', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF': S.csrf },
      body: JSON.stringify({ ...payload, revision: rev }),
    });
    if (['plan', 'order'].includes(payload.action)) {
      draftAt = null;
      detail = '';
    }
    while (pending) await new Promise((r) => setTimeout(r, 30));
    const preserve =
      payload.action === 'speed' && payload.speed === 0
        ? [...document.querySelectorAll('form[data-dirty]')].map((f) => [
            f.dataset.form,
            new FormData(f),
          ])
        : [];
    await refresh(true);
    for (const [name, form] of preserve) {
      const updated = [...document.querySelectorAll('form[data-form="' + name + '"]')].find(
        (f) => name !== 'follow' || f.elements.namedItem('id').value === form.get('id')
      );
      if (updated)
        for (const [k, v] of form) {
          const field = updated.elements.namedItem(k);
          if (field && field.type !== 'hidden' && !['at', 'down', 'status'].includes(k)) field.value = v;
        }
    }
    if (payload.action === 'release') {
      const c = S.commands.find((c) => c.id === payload.id);
      announce(c.id + ' · ' + c.status + ' · ' + c.history.at(-1).reason);
    }
    if (payload.action === 'plan' || payload.action === 'order') {
      announce('Solicitud registrada. Revisá la cola para su liberación.');
      $('#trace')?.scrollIntoView({ block: 'nearest' });
    }
  } catch (err) {
    try {
      await refresh(true);
    } catch {}
    announce(err.message);
  } finally {
    busy = false;
  }
}
async function click(b) {
  const { act, id } = b.dataset;
  announce('');
  if (act === 'dismiss') return;
  if (act === 'logout') {
    await load('/api/logout', {
      method: 'POST',
      headers: { 'X-CSRF': S.csrf, 'Content-Type': 'application/json' },
      body: '{}',
    });
    location.replace('/');
    return;
  }
  if (act === 'go') {
    navigate(id);
    return;
  }
  if (act === 'sub') {
    sub = id;
    render();
    return;
  }
  if (act === 'zoom') {
    zoom = Number(id);
    render();
    return;
  }
  if (act === 'window') {
    draftAt = Math.ceil(Math.max(S.t + 5, Number(id) + 1) / 5) * 5;
    navigate('planning');
    $('select[name=station]') &&
      ($('select[name=station]').value = S.contacts.find((p) => p.aos === Number(id)).station);
    return;
  }
  if (act === 'inspect') {
    detail = id;
    trace(id);
    $('#trace').scrollIntoView({ block: 'nearest' });
    return;
  }
  if (act === 'parameter') {
    parameter(id);
    if (['int', 'float'].includes(C.parameters[id].kind)) await plot([id]);
    $('#param').scrollIntoView({ block: 'nearest' });
    return;
  }
  if (act === 'choose') {
    code = id;
    navigate('commands');
    return;
  }
  if (act === 'procedure') {
    proc = id;
    navigate('procedures');
    return;
  }
  if (act === 'yamcs') {
    b.disabled = true;
    b.textContent = 'Procesando en Yamcs…';
    try {
      reading = await load('/api/ingenieria/yamcs');
      yamcs(reading);
    } finally {
      b.disabled = false;
      b.textContent = S.centro ? 'Verificar lote local' : 'Contrastar con Yamcs';
    }
    return;
  }
  if (act === 'step') return send({ action: 'step', seconds: Number(id) });
  if (act === 'speed') return send({ action: 'speed', speed: Number(id) });
  if (act === 'next') {
    const target = S.contacts.find(
      (c) =>
        c.aos > S.t &&
        ['AUTO', c.station].includes(S.selection) &&
        S.now.sites.find((p) => p.id === c.station).available
    );
    if (!target) throw Error('Sin AOS disponible en este horizonte.');
    const seconds = Math.ceil((target.aos - S.t) / 5) * 5;
    if (
      confirm(
        'Avanzar ' + dur(seconds) + ' hasta la siguiente ventana. Se procesará la agenda pendiente.'
      )
    )
      return send({ action: 'step', seconds });
    return;
  }
  if (act === 'import') return send({ action: 'import', case: id[0], run: id.slice(2) });
  if (act === 'release') {
    detail = id;
    return send({ action: act, id });
  }
  if (act === 'approve' || act === 'cancel') {
    const reason = prompt(
      'Motivo de ' + (act === 'cancel' ? 'cancelación' : 'aprobación independiente') + ' de ' + id
    );
    if (reason) return send({ action: act, id, reason });
  }
}
function submit(f) {
  const action = f.dataset.form,
    d = Object.fromEntries(new FormData(f));
  if (action === 'plan') {
    const items = [];
    if (d.kind !== 'PAY_DOWNLINK')
      items.push({
        at: Number(d.at),
        code: 'PAY_ACQUIRE',
        args: { id: d.id, priority: Number(d.priority) },
        station: 'AUTO',
      });
    if (d.kind !== 'PAY_ACQUIRE')
      items.push({
        at: Number(d.kind === 'PAIR' ? d.down : d.at),
        code: 'PAY_DOWNLINK',
        args: { id: d.id },
        station: d.station,
      });
    return send({ action, items });
  }
  if (action === 'order') {
    const args = {};
    for (const [name, spec] of Object.entries(C.commands[code].args))
      args[name] =
        spec.kind === 'bool' ? d[name] === 'true' : spec.kind === 'int' ? Number(d[name]) : d[name];
    return send({ action, items: [{ code, args, at: Number(d.at), station: d.station }] });
  }
  if (action === 'inject') d.at = Number(d.at);
  if (action === 'procedure') d.key = proc;
  if (action === 'grade') for (const k of ['diagnosis', 'decision', 'verification']) d[k] = Number(d[k]);
  if (
    ['finish', 'exercise'].includes(action) &&
    !confirm('Confirmar esta transición del ejercicio y conservar el registro.')
  )
    return;
  return send({ action, ...d });
}
document.addEventListener('input', (e) => {
  const f = e.target.closest('form');
  if (f) f.dataset.dirty = 'true';
  if (e.target.id === 'cursor') {
    draftAt = Number(e.target.value);
    if ($('input[name=at]')) {
      $('input[name=at]').value = draftAt;
      $('input[name=down]').value = draftAt + 40;
    }
  }
});
document.addEventListener('change', (e) => {
  if (e.target.name === 'scenario') {
    const selected = S.centro.scenarios.find((x) => x.id === e.target.value);
    $('#scenario-info').textContent = selected?.description || '';
    if (selected?.description) $('input[name=goal]').value = selected.description;
  }
  if (e.target.name === 'command') {
    code = e.target.value;
    render();
    // El selector de varias líneas mantiene el foco en la opción hasta el cambio.
    $('select[name=command]')?.focus();
  }
  if (e.target.name === 'kind') {
    planKind = e.target.value;
    const el = $('input[name=down]');
    el.disabled = planKind !== 'PAIR';
    el.parentElement.hidden = el.disabled;
  }
});
$('.skip').addEventListener('click', (e) => {
  if ($('#desk').hidden) return;
  e.preventDefault();
  $('#main').focus({ preventScroll: true });
  $('#main').scrollIntoView({ block: 'start' });
});
document.addEventListener('keydown', (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  const bar = e.target.closest('#nav, .tabs');
  if (!bar || !e.target.matches('button')) return;
  const buttons = [...bar.querySelectorAll('button:not(:disabled)')];
  const index = buttons.indexOf(e.target);
  const next = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: buttons.length - 1 };
  if (!Object.hasOwn(next, e.key)) return;
  e.preventDefault();
  buttons[(next[e.key] + buttons.length) % buttons.length].focus();
});
document.addEventListener('click', (e) => {
  const b = e.target.closest('button[data-act]');
  if (b) click(b).catch((err) => announce(err.message));
});
document.addEventListener('submit', (e) => {
  e.preventDefault();
  if (e.target.id === 'rango7') return inspectBounds(e.target).catch((e) => announce(e.message));
  submit(e.target);
});
async function start() {
  window.addEventListener('hashchange', () => {
    const key = location.hash.slice(1);
    if (S && Object.hasOwn(modes, key)) navigate(key);
  });
  if (Object.hasOwn(modes, location.hash.slice(1))) area = location.hash.slice(1);
  try {
    await atlas();
  } catch {
    land = '';
  }
  $('#loginmap').innerHTML = map(false);
  try {
    await refresh(true);
  } catch (err) {
    $('#login').hidden = false;
    if (location.search)
      $('#loginmsg').textContent = location.search.includes('permiso')
        ? 'Verificá tu rol individual en Keycloak.'
        : 'El proveedor de identidad no está disponible.';
    else if (!err.message.includes('Ingresá con')) $('#loginmsg').textContent = err.message;
  }
  function poll() {
    if (S && !$('#desk').hidden && !busy && !document.hidden)
      refresh().catch((err) => {
        if (S?.centro) {
          const p = $('#pulse7');
          p.hidden = false;
          p.className = 'critical';
          p.textContent = 'Sin actualización del centro · la última lectura puede ser antigua.';
        }
        announce(err.message);
      });
  }
  document.addEventListener('visibilitychange', poll);
  setInterval(clockTick, 200);
  let cycle = 0;
  setInterval(() => {
    cycle = (cycle + 1) % 4;
    if (S?.speed || !cycle) poll();
  }, 1000);
}
start();
