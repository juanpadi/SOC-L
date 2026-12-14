'use strict';
const variant = location.pathname.slice(1);
const concept = { a: 'Meridiano', b: 'Folio', c: 'Vector' }[variant];
const V = variant.toUpperCase();
document.documentElement.dataset.variant = variant;
const q = (s) => document.querySelector(s);
const brand = `<img class="signature" src="/socl/ui/brand/socl${variant === 'b' ? '-tinta' : ''}.svg" alt="SOCL">`;
const returnLink = `<a class="back" href="/" title="Comparar propuestas de Austral">${symbol('chevron-left')} Austral / ${V} · ${concept}</a>`;
const openMCT = `<a href="/mct" class="mct" target="_blank" rel="noopener">Open MCT ${symbol('arrow-up-right')}</a>`;
const form = `<form id="login">
 <div class="cap">ÑANDÚ-1 / Simulación local</div>
 <h1>Acceso a la consola</h1>
 <label for="username">Usuario</label><input name="name" required value="operador" id="username" autocomplete="username" maxlength="32" spellcheck="false">
 <label for="password">Contraseña</label><input type="password" name="password" id="password" autocomplete="current-password" maxlength="256" required>
 <div id="authError" role="alert"></div>
 <button type="submit" class="primary">Iniciar sesión ${symbol('arrow-right')}</button>
 <p>Usá la contraseña temporal que aparece en la terminal de Austral.</p></form>`;
const identity = `<div class="identity">${brand}<div>Space Operations<br>&amp; Cybersecurity Lab</div></div>`;
const stations = `<div class="station-list">${network.map(([id, lon, lat], i) => `<div><b>${id}</b> ${['Córdoba', 'Ushuaia', 'Canarias'][i]}<span>${Math.abs(lat).toFixed(1)}° ${lat < 0 ? 'S' : 'N'} &nbsp; ${Math.abs(lon).toFixed(1)}° O</span></div>`).join('')}</div>`;
const plate = `<div class="cover-plate"><div class="cap">Red de estaciones simuladas</div>
 <canvas id="atlas-cover" role="img" aria-label="Estaciones ficticias de Córdoba, Ushuaia y Canarias"></canvas>${stations}</div>`;
const ship = `<img src="/austral/ui/nandu.svg" class="ship" alt="Esquema de un microsatélite con paneles desplegados">`;
const loginViews = {
  a: `<div class="login-h">${identity}${returnLink}</div><div class="login-body">${plate}${form}</div>`,
  b: `<div class="login-h">${returnLink}<span>Space Operations &amp; Cybersecurity Lab</span></div><div class="login-body"><section>${brand}${form}</section>${plate}</div>`,
  c: `<div class="login-h">${identity}${returnLink}</div><div class="login-body"><section class="cover-c">
 <div class="cap">Vehículo simulado / ÑANDÚ-1</div>${ship}
 <div class="specs"><span>Órbita baja</span><span>i &nbsp; 97,6°</span><span>15,05 rev/día</span></div></section>${form}</div>`,
};
q('#entry').innerHTML =
  `<div class="login-frame">${loginViews[variant]}<div class="login-f"><span>SOCL / Austral</span><span>Entorno de revisión · Datos temporales</span></div></div>`;
const brandBlock = `<a class="brand" href="#mision" aria-label="SOCL · Misión">${brand}</a>`;
const account = `<div class="user"><span id="who"></span><button class="icon" id="logout" aria-label="Cerrar sesión" title="Cerrar sesión">${symbol('log-out')}</button></div>`;
const missionBlock = `<div class="nameplate"><span class="cap">Simulación</span><b>ÑANDÚ-1</b></div>`;
const clockBlock = `<div class="clock"><span class="cap">UTC de misión</span><div id="time"></div></div>`;
const stepBlock = `<div class="clock-buttons"><span id="rateText"></span><div id="controls"></div><div id="actions"></div></div>`;
const statusBlock = `<div class="statusSet"><span id="mode"></span><span id="station"></span><span id="fresh"></span></div>`;
const exerciseBlock = `<div id="exercise"></div>`;
const rack = q('#rack'),
  nav = q('#nav'),
  clockbar = q('#clockbar');
if (variant === 'a') {
  rack.innerHTML = brandBlock + missionBlock + statusBlock + clockBlock + account;
  clockbar.innerHTML = stepBlock + openMCT + exerciseBlock;
} else if (variant === 'b') {
  rack.innerHTML = brandBlock + missionBlock + clockBlock + account;
  rack.insertBefore(nav, rack.querySelector('.clock'));
  clockbar.innerHTML = statusBlock + stepBlock + exerciseBlock;
} else {
  rack.innerHTML = brandBlock + missionBlock + clockBlock + stepBlock + account;
  clockbar.innerHTML = statusBlock + openMCT + exerciseBlock;
  q('#main').after(nav);
}
q('#foot').innerHTML = `${returnLink}<span id="context"></span>${variant === 'b' ? openMCT : ''}`;

// Sólo el comparador compone las presentaciones alternativas.
function mast() {
  return `<div class="folio-mast"><div><span class="cap">01 / Operaciones de misión</span><h1>ÑANDÚ-1</h1></div>
 <div class="stamp">${date(S.now)}<br>${time(S.now)} UTC</div></div>`;
}
function plan(health = false) {
  // En Salud el teclado ya recorre estos mismos destinos en la columna de telemetría.
  const order = health ? ' tabindex="-1"' : '';
  return `<div class="plan">${ship}
 <svg class="leaders" viewBox="0 0 800 410" aria-hidden="true" fill="none">
   <path d="M408 80H299L242 24H174M615 133L678 215H764M409 264L495 355H620M324 213L273 162H45"/>
   <g fill="#E99640" stroke="none">${[
     [408, 80],
     [615, 133],
     [409, 264],
     [324, 213],
   ]
     .map(([x, y]) => `<rect x="${x - 4}" y="${y - 4}" width="8" height="8"/>`)
     .join('')}</g>
 </svg>
 <div class="point antenna">${health ? 'Enlace actual' : 'Enlace'} <b>${S.geo.link || 'Sin señal'}</b></div>
 <a class="point panel-r" href="#historial/solar"${order}>Paneles <b>${number(S.tm.solar, 1)} W</b></a>
 <a class="point panel-l" href="#historial/voltage"${order}>Bus <b>${number(S.tm.voltage, 3)} V</b></a>
 <a class="point thermal" href="#historial/temp"${order}>Térmico <b>${number(S.tm.temp)} °C</b></a></div>`;
}
function drawing() {
  return `<section class="craft">${band('ÑANDÚ-1 · Subsistemas', `<span>Esquema sin escala · TM ${S.tm.seq} · Edad ${S.t - S.tm.t} s</span>`, 'salud')}
 ${plan()}
 <div class="craft-base"><span>Carga útil <b>${S.tm.mode === 'SAFE' ? 'Desconectada' : 'Activa'}</b></span><span>Calefactor <b>${S.tm.heater ? 'Trabado' : 'Sin consumo'}</b></span><span>Balance <b>${S.tm.solar > S.tm.load ? '+' : ''}${S.tm.solar - S.tm.load} W</b></span></div>
 </section>`;
}
function sight(el) {
  const [ctx, w, h] = canvas(el),
    x = w / 2,
    y = h / 2,
    r = Math.min(w, h) / 2 - 19;
  if (r < 5) return;
  const site = bySite(S.geo.link);
  for (let i = 0; i < 360; i += 5) {
    const k = (i * Math.PI) / 180,
      d = i % 30 ? 4 : 8;
    segment(
      ctx,
      x + r * Math.sin(k),
      y - r * Math.cos(k),
      x + (r - d) * Math.sin(k),
      y - (r - d) * Math.cos(k),
      '#97A6B1',
      1
    );
  }
  for (let z of [1, 2 / 3, 1 / 3]) spot(ctx, x, y, z * r, '#6E8191');
  segment(ctx, x - r, y, x + r, y, '#657888');
  segment(ctx, x, y - r, x, y + r, '#657888');
  ['N', 'E', 'S', 'O'].forEach((name, i) =>
    imprint(
      ctx,
      name,
      x + (r + 11) * Math.sin((i * Math.PI) / 2),
      y - (r + 11) * Math.cos((i * Math.PI) / 2),
      ink.ivory,
      11,
      'center'
    )
  );
  if (!site) {
    imprint(ctx, 'SIN ENLACE', x, y - 10, ink.amber, 12, 'center');
    return;
  }
  const a = (site.az * Math.PI) / 180,
    d = (r * (90 - site.el)) / 90,
    px = x + d * Math.sin(a),
    py = y - d * Math.cos(a);
  segment(ctx, x, y, px, py, ink.amber, 1.8);
  spot(ctx, px, py, 6, ink.amber, ink.graphite);
  spot(ctx, px, py, 3, null, ink.amber);
}
function alternativeMission() {
  const m = mapView(),
    p = links();
  if (variant === 'b')
    return `<div class="board b-board"><div class="folio-index">${mast()}${p}<a class="see-all" href="#historial">Ver historial de TM ${symbol('arrow-right')}</a></div>${m}${telemetry(['battery', 'temp', 'voltage', 'load'])}${schedule(4)}${journal(3)}</div>`;
  return `<div class="board c-board"><h1 class="sr">Instrumentos de ÑANDÚ-1</h1><div class="sight-box">${p}
 <div class="sky"><canvas id="sky" role="img" aria-label="Diagrama de azimut y elevación de la estación en enlace. Cenit al centro."></canvas></div>
 <span class="sight-leg">Elevación 0° / 30° / 60° / 90°</span></div>${drawing()}${telemetry(['battery', 'temp', 'solar', 'load', 'voltage'])}
 ${m}${schedule(4)}${journal(4)}</div>`;
}
function channelIndex() {
  return `<div class="traces">${band('Canales')}${Object.entries(fields)
    .map(
      ([k, f]) =>
        `<a href="#historial/${k}" ${parameter === k ? 'aria-current="true"' : ''}><span>${f[0]}</span><b>${number(S.tm[k], f[3])} ${f[1]}</b></a>`
    )
    .join('')}</div>`;
}

layout.title = 'SOCL Austral / ' + concept;
if (variant !== 'a') {
  layout.mission = alternativeMission;
  layout.channelIcons = false;
}
if (variant === 'b') {
  layout.globe = true;
  layout.light = true;
  layout.navIcons = false;
}
if (variant === 'c') {
  layout.precisionGrid = true;
  layout.historyIndex = channelIndex;
  layout.drawExtra = () => {
    if (q('#sky')) sight(q('#sky'));
    // Ensayo de Salud en Austral. Los canales y las protecciones se conservan completos.
    const station = q('.health .station-data');
    if (station && !q('.health .craft')) {
      const last = `Última TM ${S.tm.seq} · Edad ${S.t - S.tm.t} s`;
      station.insertAdjacentHTML(
        'beforebegin',
        `<section class="craft">${band('ÑANDÚ-1 · Sin escala', `<span>${last}</span>`)}${plan(true)}</section>`
      );
    }
  };
}
