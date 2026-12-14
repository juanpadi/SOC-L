'use strict';
const $ = (q) => document.querySelector(q);
const main = $('main');
const escape = (x) => String(x ?? '').replace(/[<>&"']/g, (ch) => '&#' + ch.charCodeAt(0) + ';');
const opt = (v, l = v) => `<option value="${escape(v)}">${escape(l)}</option>`;
const cap = (t) => `<span class="cap brand">${escape(t)}</span>`;
const tag = (l, r = '') => `<h2 class="bar">${escape(l)}<b>${escape(r)}</b></h2>`;
const defs = (obj) =>
  '<dl>' +
  Object.entries(obj)
    .map(([k, v]) => `<dt>${escape(k)}</dt><dd>${escape(Array.isArray(v) ? v.join(' · ') : v)}</dd>`)
    .join('') +
  '</dl>';
const list = (arr) => '<ol>' + arr.map((t) => `<li>${escape(t)}</li>`).join('') + '</ol>';
const when = (t) => new Date(t).toISOString().slice(11, 19);
let s,
  course,
  local,
  frame,
  active = '',
  busy = false,
  coast = '';
const tabs = {
  inicio: 'Práctica',
  puestos: 'Puestos',
  expediente: 'Expediente',
  academia: 'Academia',
  manuales: 'Manuales',
  revision: 'Evaluación',
};
function msg(text = '') {
  $('#notice').hidden = !text;
  $('#notice').textContent = text;
}
function out(text) {
  s = course = null;
  active = '';
  $('#profile').textContent = $('#user').textContent = '';
  $('nav').hidden = $('#leave').hidden = true;
  main.innerHTML = `<section class="panel">${cap('Austral / Acceso')}<h1>Entrar al laboratorio</h1><p>${escape(text)}</p>${local ? '<p>En el lanzador SOC-L elegí <b>Abrir Hub</b>. Usá el último enlace emitido. Se canjea una sola vez en 45 segundos y abre una sesión de hasta una hora.</p>' : location.search.includes('error=permiso') ? '<p>Si hubo un cambio de puesto, confirmá tu identidad nuevamente.</p><a class="cta" href="/auth/login?mfa=1">Volver a ingresar con Keycloak →</a>' : '<a class="cta" href="/auth/login">Ingresar con Keycloak →</a>'}</section>`;
}
async function api(path, body) {
  const r = await fetch(
    path,
    body
      ? {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRF': s?.csrf || '' },
          body: JSON.stringify(body),
        }
      : {}
  );
  if (r.status === 401) {
    out('La sesión está cerrada o venció. Tu libro se conserva.');
    throw Error('');
  }
  const j = await r.json().catch(() => ({}));
  if (j.reauth) throw Object.assign(Error(j.error), { reauth: true });
  if (!r.ok) throw Error(j.error || 'Acceso no disponible. Verificá tus permisos y volvé a ingresar.');
  return j;
}
const coords = ([lon, lat]) => [+(450 + lon * 2.5).toFixed(1), +(225 - lat * 2.5).toFixed(1)];
function line(arr) {
  let prev;
  return arr
    .map(coords)
    .map(([x, y]) => {
      const move = prev === undefined || Math.abs(prev - x) > 450;
      prev = x;
      return (move ? 'M' : 'L') + x + ',' + y;
    })
    .join('');
}
async function world() {
  const m = await api('/asset/world.json');
  coast = topojson
    .feature(m, m.objects.countries)
    .features.flatMap((f) =>
      f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates
    )
    .map((p) => line(p[0].filter((_, i) => i % 3 === 0)) + 'Z')
    .join('');
}
function orbit() {
  const n = s.now,
    mid = Math.floor(s.track.length / 2),
    [x, y] = coords([n.lon, n.lat]);
  return `<svg role="img" aria-label="Traza orbital de Ñandú-1, posición y estaciones de tierra" viewBox="0 0 900 450"><path d="${coast}" fill="#303f4b" stroke="#526476" stroke-width=".9"/>
 <path stroke="#667b8c" opacity=".45" fill="none" d="${Array.from({ length: 13 }, (_, i) => 'M' + 75 * i + ' 0v450 M0 ' + 75 * i + 'h900').join('')}"/>
 <path stroke="#93a9b9" d="M0 225h900" stroke-dasharray="4 6"/>
 <g fill="none" stroke-width="3"><path d="${line(s.track.slice(0, mid + 1))}" stroke="#a6cef1"/><path d="${line(s.track.slice(mid))}" stroke="#e99640" stroke-dasharray="7 6"/></g>
 ${n.sites.map((p) => `<g transform="translate(${coords([p.lon, p.lat])})"><rect x="-5" y="-5" width="10" height="10" fill="${n.station === p.id ? '#e99640' : '#171b20'}" stroke="#e99640" stroke-width="2"/><text fill="#e5e6df" x="13" y="6" font-family="Mono" font-size="19" stroke="#171b20" stroke-width="5" paint-order="stroke">${p.id}</text></g>`).join('')}
 <g transform="translate(${x} ${y})" stroke="#ffac56" fill="#171b20" stroke-width="3"><circle r="10"/><path d="M-21 0h14m14 0h14M0-21v14M0 7v14"/></g></svg>
 <figcaption><span>ÑANDÚ-1　${n.lat.toFixed(2)}° / ${n.lon.toFixed(2)}°</span><span>━━ Pasada　<b class="brand">┄┄ Prevista</b></span></figcaption>`;
}
const pending = () =>
  course.records.filter(
    (x) => ['Pendiente', 'Escalamiento', 'Incidente', 'Solicitud'].includes(x.field) && !x.resolved
  );
const any = (...roles) => course.assigned.some((x) => roles.includes(x));
function stations(compact = false) {
  const c = s.centro,
    i = c?.ground.interfaces || {},
    y = c?.services.yamcs;
  const rows = [
    [
      'Meridiano',
      'Control, planificación y bitácora',
      '/meridiano#overview',
      course.canOrder ? 'Control' : 'Según rol',
    ],
    ['Open MCT', 'Series y archivo de ingeniería', '/mct6?grupo=GENERAL', 'Consulta'],
    [
      'Yamcs',
      'Paquetes, parámetros e historial de mando',
      y?.available ? c.yamcs_url + 'telemetry/parameter-lists?c=austral__realtime' : '',
      y?.status || 'Operations',
    ],
    [
      'Zabbix',
      'Disponibilidad de la estación de práctica',
      i.zabbix ? 'zabbix' : '',
      i.zabbix ? 'Según rol' : c ? 'Sin panel' : 'Operations',
    ],
    [
      'Wazuh',
      'Eventos del gestor del ejercicio',
      i.wazuh ? 'wazuh' : '',
      i.wazuh ? 'Según rol' : i.cyber ? 'Sin panel' : 'Cyber Range',
    ],
    [
      'Keycloak',
      'Mi cuenta federada',
      c
        ? s.validation
          ? 'http://127.0.0.5:18082/realms/socl/account/'
          : 'http://127.0.0.4:18082/realms/socl/account/'
        : '',
      c ? 'Cuenta' : 'Operations',
    ],
    [
      'Mis accesos',
      'Puestos disponibles y permisos efectivos',
      c ? '/api/permisos/vista' : '',
      c ? 'Cuenta' : 'Operations',
    ],
    [
      'Consola Linux',
      'Archivos y servicios de la estación aislada',
      course.range?.terminal ? '#consola' : '',
      course.range?.terminal ? 'En Puestos' : 'Según ejercicio',
    ],
    [
      'Directorio',
      'Dominio de laboratorio independiente',
      c ? '/api/permisos/directorio' : '',
      c ? 'Administración' : 'Desde el lanzador',
    ],
  ];
  return (
    '<div class="tools">' +
    rows
      .filter((r) => !compact || r[2])
      .map(([label, detail, url, status], j) => {
        const panel = ['zabbix', 'wazuh'].includes(url),
          t = panel ? 'button' : url ? 'a' : 'div';
        return `<${t} ${panel ? 'data-panel="' + url + '"' : url?.startsWith('#') ? 'href="' + escape(url) + '"' : url ? 'href="' + escape(url) + '" target="_blank" rel="noopener"' : 'class="off"'}><span class="mono">${String(j + 1).padStart(2, '0')}</span><div><b>${label}</b><span>${detail}</span></div><em>${escape(status)} ${url ? '↗' : ''}</em></${t}>`;
      })
      .join('') +
    '</div>'
  );
}
function home() {
  const target = s.closed
    ? '#revision'
    : course.introductory
      ? '/meridiano#planning'
      : '/meridiano#overview';
  return `<div class="hero"><div>${cap('Práctica / ' + course.mode)}<h1>${escape(course.name)}</h1><p>${escape(course.objective)}</p><div class="line"><a class="cta" id="enter" href="${target}">${s.closed ? 'Revisar resultado' : 'Abrir Meridiano'}　→</a><a href="#academia">Ir a la Academia</a></div></div><figure id="orbit"></figure></div><div class="strip" id="strip"></div>
 <div class="grid"><section>${tag(course.introductory ? 'Guía del primer pase' : 'Consigna de turno', course.participant)}
 ${
   course.introductory
     ? `<div class="progress"><strong>Del plan a la imagen</strong><p>Empezá con el reloj en pausa y la estación Córdoba en contacto.</p>
 ${list(['En Planificación revisá la carga y el espacio libre. Elegí Secuencia · adquirir y descargar.', 'Usá IMG01, inicio en 5 s y bajada en 45 s. Validá y reservá. Revisá las dos órdenes y liberá cada una durante el pase.', 'Avanzá 40 s en total. Comprobá el almacenamiento de 48 MiB. Avanzá otros 40 s y verificá la recepción y la huella del producto.', 'Volvé al Hub. Registrá las evidencias y las restricciones para quien te releve.'])}</div>`
     : ''
 }
 ${defs({ 'Condición de partida': course.requires, 'Evidencia que vas a necesitar': course.evidence, 'Riesgo para la misión': course.impact, 'Acciones permitidas': course.allowed })}
 <div class="actions"><a href="#expediente">Abrir expediente →</a><span id="pending"></span></div></section>
 <section>${tag('Accesos de turno', course.profile)}<div id="quick"></div>
 ${defs({ 'Funciones asignadas': s.roles, 'Instrumentos de la práctica': course.tools, 'Origen de la telemetría': course.source })}
 <div class="actions"><a href="#puestos">Ver todos los puestos →</a></div></section></div>`;
}
const note = (label) =>
  `<label>${label}<textarea name="text" minlength="8" maxlength="420" required></textarea></label>`;
function journal() {
  return `<h1>Expediente de turno</h1><div class="grid"><section>${tag('Anotaciones', s.run)}<div id="records"></div></section><section class="panel">${
    !s.closed && course.canWrite
      ? `<h2>Nueva anotación</h2><p>Identificá la fuente y el efecto sobre la misión. Omití datos personales y secretos.</p><form data-do="record"><label>Actúo desde<select name="seat">${course.assigned
          .filter((k) => !['observer', 'instructor'].includes(k))
          .map((k) => opt(k, course.roles[k]))
          .join(
            ''
          )}</select></label><p>El cambio de puesto conserva tu identidad. Sólo otra persona puede confirmar la recepción.</p><label>Tipo<select name="field">${course.fields.map((x) => opt(x)).join('')}</select></label><label>Responsable<select name="owner">${Object.entries(
          course.roles
        )
          .filter(([k]) => k !== 'observer')
          .map(([k, v]) => opt(k, v))
          .join('')}</select></label><label>Vincular a un pendiente<select name="ref">${
          opt('', 'Sin vínculo') +
          pending()
            .map((x) => opt(x.id, x.id + ' · ' + x.text.slice(0, 35)))
            .join('')
        }</select></label><label>Adjuntar recibo del servidor<select name="proof">${opt('', 'Sin recibo') + (course.range?.forensics?.actions || []).map((x) => opt(x.id, x.id + ' · ' + x.command)).join('')}</select></label>${note('Hecho, interpretación o decisión')}<button class="cta">Registrar</button></form>`
      : 'Expediente de consulta.'
  }<div class="actions"><a href="/meridiano#journal">Bitácora de misión</a><a href="#revision">Evaluación →</a></div></section></div>`;
}
function academy() {
  const lessons = window.ACADEMY?.es || [],
    id = location.hash.split('/')[1];
  const lesson = lessons.find((x) => x.id === id) || lessons[0];
  if (!lesson) return '<h1>Academia</h1><p>Material pendiente de instalación.</p>';
  const l = lesson;
  return `<div class="grid"><article>${cap('SOC-L Academy / ' + l.track)}<h1>${escape(l.title)}</h1>${defs({ Objetivo: l.purpose, Requisitos: l.requires })}<p class="progress">${escape(l.theory)}</p><a href="/api/captura/${encodeURIComponent(l.image)}" target="_blank" rel="noopener"><img src="/api/captura/${encodeURIComponent(l.image)}" alt="Ampliar captura · ${escape(l.title)}"></a>${defs({ Glosario: l.glossary, Práctica: l.practice, 'Errores frecuentes': l.errors })}
 <form id="exam" class="panel"><label>${escape(l.question)}<select required name="choice">${opt('', 'Elegí una respuesta') + l.options.map((v, i) => opt(i, v)).join('')}</select></label><button>Comprobar</button><p role="status" id="answer"></p></form>
 <h3>Referencias públicas</h3><p>Consulta opcional fuera del laboratorio.</p>${l.sources
   .filter((x) => x.url.startsWith('https://'))
   .map(
     (x) =>
       `<p><a href="${escape(x.url)}" target="_blank" rel="noopener noreferrer">${escape(x.name)} ↗</a></p>`
   )
   .join('')}</article>
 <section>${[...new Set(lessons.map((x) => x.track))]
   .map(
     (k) =>
       tag(k) +
       '<div class="tools">' +
       lessons
         .filter((x) => x.track === k)
         .map(
           (x) =>
             `<a href="#academia/${escape(x.id)}" ${x === l ? 'aria-current="page"' : ''}>${escape(x.title)}<em>${x === l ? 'Actual' : '→'}</em></a>`
         )
         .join('') +
       '</div>'
   )
   .join('')}</section></div>`;
}
const translate = (key) =>
  ({
    station: 'Estación',
    incident: 'Abrir incidente',
    follow: 'Seguimiento',
    note: 'Anotar',
    procedure: 'Procedimiento',
    handover: 'Relevo',
    verify: 'Verificar',
    resume: 'Reanudar',
    repair: 'Restituir',
    inspect: 'Inspeccionar',
    step: 'Avanzar',
    order: 'Solicitar',
    speed: 'Velocidad',
    approve: 'Aprobar',
    release: 'Liberar',
    cancel: 'Cancelar',
    plan: 'Planificar',
    next: 'Siguiente contacto',
    review: 'Evaluar',
    close: 'Cerrar',
    range: 'Práctica de seguridad',
    fault: 'Contingencia',
    ack: 'Acusar recibo',
  })[key] || key;
function receipt() {
  const r = course.range?.terminal?.receipt;
  if (!r) return '<p>Aún sin intervenciones registradas.</p>';
  return (
    tag('Última intervención', r.id) +
    defs({
      Acción: translate(r.command),
      Responsable: r.by,
      Inicio: new Date(r.started).toISOString(),
      Fin: new Date(r.finished).toISOString(),
      Antes: r.before,
      Después: r.after,
      Resultado: r.status,
      Salida: r.code,
      TM: r.seq,
    }) +
    (r.output ? `<pre tabindex="0">${escape(r.output)}</pre>` : '')
  );
}
function custody() {
  const f = course.range.forensics;
  if (!f) return '<p>Sin evidencia preservada en este turno.</p>';
  return (
    tag('Evidencia del ejercicio', f.incident) +
    defs({
      Activo: f.asset,
      Archivo: f.path,
      'SHA-256 de la copia': f.artifact?.sha256 || 'Sin copia',
      'Eventos registrados': f.events.length,
      Intervenciones: f.actions.length,
    }) +
    '<button id="export">Exportar evidencia JSON</button> <a href="#expediente">Documentar en expediente →</a><p>El archivo de investigación excluye texto libre y salidas de consola. Una alerta de integridad no demuestra autoría. Contrastá la recuperación de la estación y la de la nave por separado.</p>'
  );
}
function terminal() {
  const t = course.range.terminal,
    opts = t.commands.map((k) => opt(k)).join('');
  return `<h1>Consola Linux</h1><div class="grid"><section class="panel"><h2>Estación de la práctica</h2><p>Ejecutá una herramienta a la vez. El catálogo muestra los argumentos habilitados para tus funciones. Las modificaciones requieren confirmación.</p>${opts ? `<form id="terminal"><label>Comando<input required list="comandos" name="command" autocomplete="off" spellcheck="false" maxlength="240"/></label><datalist id="comandos">${opts}</datalist>${t.commands.some((k) => k.startsWith('ed ')) ? '<details><summary>Entrada para ed</summary><label>Línea<input type="number" min="1" name="line"></label><label>Reemplazo<input maxlength="160" name="text"></label></details>' : ''}<button class="cta">Ejecutar</button></form><details><summary>Comandos disponibles (${t.commands.length})</summary><div class="catalogue">${t.commands.map((k) => `<button data-fill="${escape(k)}">${escape(k)}</button>`).join('')}</div></details>` : 'Consulta de práctica cerrada'}<div id="custody"></div></section><section class="panel" id="receipt"></section></div>`;
}
function timeline(c) {
  // Los segundos de misión pueden coincidir. Conservamos todas las entradas y
  // el orden de cada fuente sin reordenar los registros del expediente.
  const events = [
    ...c.schedule.map((x) => [x.at, x.fault + (x.done ? ' · ejecutado' : ' · pendiente')]),
    ...c.markers.map((x) => [x.t, x.kind + ' · TM ' + x.seq + (x.fim ? ' · FIM ' + x.fim : '')]),
    ...c.records.map((x) => [x.t, x.field + ' · ' + x.text]),
  ];
  return events.sort((a, b) => a[0] - b[0]).map(([second, text]) => 'T+' + second + ' · ' + text);
}
function review() {
  const c = course,
    r = c.review;
  return `<h1>Evaluación y relevo</h1><div class="grid"><section>${tag('Resultado de misión', s.closed ? 'Cerrado' : 'En curso')}
 ${c.outcome ? defs({ 'Último modo recibido': c.outcome.mode, 'Antigüedad en segundos': c.outcome.age, 'Imágenes entregadas': c.outcome.delivered, 'Mandos verificados': c.outcome.verified, Pendientes: c.outcome.pending.join(', ') || 'Ninguno', 'Criterio de recuperación': c.recovery, 'Consigna de relevo': s.handover?.next }) : '<p>Conservá evidencias y registrá qué conviene hacer si se pierde el contacto.</p>'}
 ${s.handover ? '<a href="/api/handover">Descargar relevo</a>' : ''}
 ${s.closed ? `<h3>Secuencia del ejercicio</h3>${list(timeline(c))}<a href="/meridiano#journal">Contrastar con la bitácora →</a>` : c.canDeliver ? `<form data-do="deliver">${note('Informe de relevo y alternativas consideradas')}<p>La entrega cierra este libro. Para repetir, iniciá otra práctica.</p><button class="cta">Entregar y cerrar</button></form>` : '<a href="/meridiano#shift">Preparar el relevo supervisado →</a>'}</section>
 <section class="panel"><h2>Desempeño individual</h2><p>${r ? 'Revisión docente registrada' : 'Pendiente de evaluación humana. El resultado técnico por sí solo no determina la calificación.'}</p>
 ${s.closed && c.instructor && !r ? `<form data-do="rubric">${c.rubric.map((x, i) => `<label>${x}<select name="m${i}" required>${opt('', 'Sin evaluar') + [0, 1, 2, 3, 4].map((v) => opt(v)).join('')}</select></label>`).join('')}${note('Fundamentos y alternativas válidas')}<button>Firmar revisión</button></form>` : list(c.rubric.map((x, i) => x + (r ? ' · ' + r.marks[i] + '/4' : '')))}
 <p>${escape(r?.feedback)}</p></section></div>`;
}
function show() {
  if (!s) return;
  const key = location.hash.slice(1).split('/')[0],
    links = { ...tabs, ...(course.instructor ? { docente: 'Instructor' } : {}) };
  if (course.range?.terminal) links.consola = 'Consola Linux';
  active = Object.hasOwn(links, key) ? key : 'inicio';
  $('nav').innerHTML = Object.entries(links)
    .map(([k, v]) => `<a href="#${k}" ${k === active ? 'aria-current="page"' : ''}>${v}</a>`)
    .join('');
  $('nav').hidden = $('#leave').hidden = false;
  $('#profile').textContent = course.profile;
  $('#user').textContent = s.user;
  const screens = {
    inicio: home,
    consola: terminal,
    puestos: () =>
      `<h1>Puestos de trabajo</h1><div class="grid"><section>${tag('Herramientas', s.run)}<div id="all"></div></section><section>${tag('Autenticación', local ? 'Escritorio' : 'OIDC')}${defs({ 'Sesión activa': s.user, 'Funciones vigentes': s.roles, 'Permisos de misión': s.permissions.map(translate), Autoridad: 'Meridiano valida también las solicitudes de Yamcs. La aprobación crítica requiere otra identidad.' })}<div id="range"></div></section></div>`,
    expediente: journal,
    academia: academy,
    revision: review,
    manuales: () =>
      `<h1>Manuales</h1><div class="tools">${Object.entries({
        arranque: 'Preparar y recuperar',
        identidad: 'Identidades y directorio',
        taller: 'Talleres guiados',
        operacion: 'Operación de misión',
        ingenieria: 'Ingeniería terrestre',
        seguridad: 'Seguridad',
        ...(course.instructor ? { instructor: 'Guía reservada' } : {}),
      })
        .map(
          ([k, v]) =>
            `<a href="/api/manual/${k}" target="_blank" rel="noopener">${v}<em>Texto ↗</em></a>`
        )
        .join('')}</div>`,
    docente: () =>
      `<h1>Instructor</h1><p>Referencia privada de vuelo · Sólo para supervisión.</p><div class="line"><a href="/meridiano#instructor">Puesto docente</a><button id="reference">Leer referencia</button>${course.supervised && !s.closed ? '<button data-clock>Iniciar ×1</button><button data-stop>Pausa de seguridad</button>' : ''}</div><section id="raw" aria-live="polite"></section>`,
  };
  main.innerHTML = screens[active]();
  paint();
}
function fill(q, value) {
  const el = $(q);
  if (el && el.innerHTML !== value) el.innerHTML = value;
}
function paint() {
  if (!s) return;
  if (active === 'inicio') {
    fill('#orbit', orbit());
    fill(
      '#strip',
      Object.entries({
        'Paso UTC': when(s.epoch + 1000 * s.t),
        Reloj: s.speed ? '×' + s.speed : 'Pausa',
        Estación: s.now.station || 'Sin pase',
        'Última TM': '#' + s.last.seq,
        Antigüedad: s.t - s.last.t + ' s',
        'Equipo UTC': when(s.wall),
      })
        .map(([k, v]) => `<div><span>${k}</span><b>${v}</b></div>`)
        .join('')
    );
    fill('#pending', pending().length + ' pendientes');
    fill('#quick', stations(true));
  }
  if (active === 'consola') {
    fill('#receipt', receipt());
    fill('#custody', custody());
  }
  if (active === 'puestos') {
    fill('#all', stations());
    const z = course.range;
    if (z)
      fill(
        '#range',
        tag('Verificación de puesto') +
          defs(z.status) +
          z.actions.map(([k, v]) => `<button data-range="${k}">${escape(v)}</button>`).join('') +
          (z.terminal
            ? '<div class="actions"><a href="#consola">Investigar en Linux →</a></div>' + receipt()
            : '')
      );
  }
  if (active === 'expediente')
    fill(
      '#records',
      course.records
        .slice()
        .reverse()
        .map(
          (x) =>
            `<article>${cap(x.id + ' / T+' + x.t + ' / TM ' + x.tm)}<h3>${escape(x.field)} · ${escape(course.roles[x.owner])}</h3><p>${escape(x.text)}</p><small>${escape(course.roles[x.seat] || 'Puesto')} · ${escape(x.by)} → ${escape(course.roles[x.owner])} · ${escape(x.proof)} ${x.ack ? 'Recibido · ' + escape(x.ack) : ''} </small><small>${escape(x.ref)} ${x.resolved ? 'Resuelto' : ''} · ${when(x.time)} UTC</small></article>`
        )
        .join('') || '<p>Todavía no hay anotaciones.</p>'
    );
}
async function refresh(force = false, background = false) {
  const z = await api('/api/state');
  if (background && (busy || !s || z.revision < s.revision)) return;
  const next = JSON.stringify([z.run, z.roles, z.closed, !!z.course.review, z.csrf]);
  s = z;
  course = z.course;
  if (force || next !== frame || !active) {
    frame = next;
    show();
  } else paint();
}
async function action(data) {
  const intervention = data.action === 'range',
    who = s.user,
    at = new Date().toISOString();
  if (intervention) {
    msg(`Solicitud enviada · ${who} · ${at} · esperando confirmación del servidor`);
    main.setAttribute('aria-busy', 'true');
  }
  try {
    await api('/api/action', { ...data, revision: s.revision });
  } catch (e) {
    if (intervention && s)
      e.message = `${who} · ${at} · ${e.message || 'Estado sin confirmar. Revisá el recibo antes de reintentar.'}`;
    throw e;
  } finally {
    main.removeAttribute('aria-busy');
  }
  await refresh(true);
  const r = course?.range?.terminal?.receipt;
  if (intervention && r && r.by === s.actor && r.command === (data.command || data.operation))
    msg(r.id + ' · ' + r.status + ' · ' + new Date(r.finished).toISOString());
  else msg('Operación registrada en el libro de práctica · ' + who + ' · ' + new Date().toISOString());
}
async function work(fn) {
  if (busy) {
    msg('Hay una operación pendiente. Esperá su confirmación para continuar.');
    return;
  }
  busy = true;
  try {
    await fn();
  } catch (e) {
    msg(e.message);
    if (e.reauth) {
      const a = document.createElement('a');
      a.href = '/auth/login?mfa=1';
      a.textContent = ' Volver a verificar identidad →';
      $('#notice').append(a);
    }
  } finally {
    busy = false;
  }
}
document.addEventListener('submit', (e) => {
  e.preventDefault();
  const f = e.target,
    d = Object.fromEntries(new FormData(f));
  if (f.id === 'exam') {
    const l =
      window.ACADEMY.es.find((x) => x.id === location.hash.split('/')[1]) || window.ACADEMY.es[0];
    $('#answer').textContent =
      Number(d.choice) === l.answer
        ? 'Correcto. ' + l.feedback
        : 'Revisá la evidencia y volvé a intentarlo.';
    return;
  }
  if (f.id === 'terminal') {
    const t = course.range.terminal;
    const command = d.command.trim(),
      confirmChange = t.changes.includes(command);
    if (!t.commands.includes(command)) return msg('Comando fuera del catálogo de tu puesto.');
    if (confirmChange && !confirm('Confirmar en la estación de esta práctica\n' + command)) return;
    const body = { action: 'range', operation: 'terminal', command, confirm: confirmChange };
    if (command.startsWith('ed ')) body.edit = [Number(d.line), d.text];
    work(() => action(body));
    return;
  }
  d.action = f.dataset.do;
  if (d.action === 'rubric') d.marks = course.rubric.map((_, i) => Number(d['m' + i]));
  if (d.action === 'deliver' && !confirm('¿Cerrar el libro y registrar tu entrega?')) return;
  work(() => action(d));
});
document.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b || b.form) return;
  work(async () => {
    if (b.id === 'leave') {
      const result = await api('/api/logout', {});
      out(
        result.federated ? 'Sesión cerrada.' : 'Sesión local cerrada. Comprobá la salida del proveedor.'
      );
      msg();
    }
    if (b.id === 'reference') {
      const ref = await api('/api/docente');
      if (!s || !course.instructor || document.hidden || active !== 'docente') return;
      const labels = {
        TCS_BAT_A: 'Sonda A / °C',
        TCS_BAT_B: 'Sonda B / °C',
        EPS_SOC: 'Batería / %',
        OBC_FREE: 'Libre / MiB',
        OBC_MODE: 'Modo',
      };
      const summary = (values) =>
        defs(Object.fromEntries(Object.entries(labels).map(([key, label]) => [label, values[key]])));
      fill(
        '#raw',
        tag('Muestra privada / ' + ref.run, 'T+' + ref.t + ' s') +
          '<div class="grid"><div>' +
          tag('Simulador') +
          summary(ref.actual) +
          '</div><div>' +
          tag('Última recepción', 'TM ' + ref.last.seq) +
          summary(ref.last.values) +
          '</div></div>' +
          tag('Agenda de vuelo', ref.course.code) +
          list(
            ref.agenda.map(
              (x) => 'T+' + x.at + ' · ' + x.fault + (x.done ? ' · procesado' : ' · pendiente')
            )
          ) +
          '<a href="/api/manual/instructor" rel="noopener" target="_blank">Consultar criterios del instructor ↗</a>'
      );
    }
    if (b.hasAttribute('data-clock')) await action({ action: 'start_clock' });
    if (b.hasAttribute('data-stop')) await action({ action: 'speed', speed: 0, run: s.run });
    if (b.id === 'export') {
      const data = course.range.forensics;
      if (!data) return;
      const report = {
        ...data,
        emitted: new Date().toISOString(),
        revision: s.revision,
        seq: s.last.seq,
        records: course.records.map(({ id, time, t, field, owner, by, proof, ref, ack, resolved }) => ({
          id,
          time,
          t,
          field,
          owner,
          by,
          proof,
          ref,
          ack,
          resolved,
        })),
      };
      const a = document.createElement('a');
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
      );
      a.download = 'SOC-L-' + data.incident + '.json';
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return;
    }
    if (b.dataset.fill) {
      const inp = $('#terminal input[name=command]');
      inp.value = b.dataset.fill;
      inp.focus();
      return;
    }
    if (
      ['repair', 'resume'].includes(b.dataset.range) &&
      !confirm('¿Confirmás la intervención en la copia del ejercicio?')
    )
      return;
    if (b.dataset.range) await action({ action: 'range', operation: b.dataset.range });
    if (b.dataset.panel) {
      const win = window.open('about:blank', '_blank');
      if (win) win.opener = null;
      try {
        const info = await api('/api/panel/' + b.dataset.panel, {});
        if (win) win.location.replace(info.url);
        else location.assign(info.url);
      } catch (err) {
        win?.close();
        throw err;
      }
    }
  });
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    const raw = $('#raw');
    if (raw) raw.textContent = '';
  } else if (s && !busy) work(() => refresh());
});
// El enlace de salto no es una sección. No debe vaciar lo escrito en el expediente.
$('.skip').addEventListener('click', (e) => {
  e.preventDefault();
  main.focus({ preventScroll: true });
  main.scrollIntoView({ block: 'start' });
});
window.addEventListener('hashchange', () => {
  const keyboard = document.activeElement?.matches('a:focus-visible');
  msg();
  show();
  main.focus({ preventScroll: true });
  if (keyboard && main.offsetTop > innerHeight / 3) main.scrollIntoView({ block: 'start' });
  else window.scrollTo(0, 0);
});
work(async () => {
  const token = new URLSearchParams(location.hash.slice(1)).get('inicio');
  if (token) history.replaceState(null, '', '/');
  local = (await api('/salud')).local;
  try {
    if (token) await api('/ingresar', { ticket: token });
    await world();
    await refresh();
  } catch (e) {
    out(
      location.search
        ? 'Revisá la autenticación o el rol asignado.'
        : e.message || 'Ingresá para continuar.'
    );
    return;
  }
  let polling = false;
  setInterval(async () => {
    if (!s || busy || polling || document.hidden) return;
    polling = true;
    try {
      await refresh(false, true);
    } catch (e) {
      if (s) out('No se puede verificar el servicio. Revisá el lanzador y volvé a abrir el Hub.');
      msg(e.message);
    } finally {
      polling = false;
    }
  }, 4000);
});
