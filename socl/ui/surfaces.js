'use strict';
// Presentación por defecto de la consola. El comparador local configura sólo sus propias páginas.
const layout = {
  title: 'SOC-L · ÑANDÚ-1',
  mission: missionScreen,
  navIcons: true,
  channelIcons: true,
  light: false,
  globe: false,
  precisionGrid: false,
};

function band(title, extra = '', target = '') {
  return `<div class="band"><h2>${target ? `<a href="#${target}">${title} ${symbol('arrow-up-right')}</a>` : title}</h2>${extra}</div>`;
}
function passData() {
  const site = bySite(S.geo.link);
  const win = site
    ? S.passes.find((w) => active(w) && w.station === site.id)
    : S.passes.find((w) => w.aos > S.t);
  return { site, win, station: bySite(win.station), left: duration((site ? win.los : win.aos) - S.t) };
}
function coords() {
  const g = S.geo;
  return `<div class="coordinates">${[
    ['Latitud', number(Math.abs(g.lat)) + '° ' + (g.lat >= 0 ? 'N' : 'S')],
    ['Longitud', number(Math.abs(g.lon)) + '° ' + (g.lon >= 0 ? 'E' : 'O')],
    ['Altitud', number(g.alt_km, 1) + ' km'],
    ['Velocidad', number(g.speed_kms, 2) + ' km/s'],
  ]
    .map(([name, val]) => `<div><span>${name}</span><b>${val}</b></div>`)
    .join('')}</div>`;
}
function mapView() {
  const sunlight = S.geo.sunlit;
  return `<section class="trajectory">${band('Traza orbital', `<div class="legend"><span>Pasada</span><span>Prevista</span><span class="coverage" title="Huella aproximada sobre una Tierra esférica">Huella 10°</span><b>${symbol(sunlight ? 'sun' : 'moon')} ${sunlight ? 'Sol' : 'Eclipse'}</b></div>`, page === 'orbita' ? '' : 'orbita')}
 <div class="map-area"><canvas id="map" role="img" aria-label="Traza calculada de ÑANDÚ-1. Línea continua para los 50 minutos anteriores y discontinua para los 50 previstos. Huella aproximada con máscara de 10 grados fuera de los polos."></canvas></div>
 ${coords()}</section>`;
}
function links() {
  const { site, win, station, left } = passData();
  const pc = site ? Math.min(100, ((S.t - win.aos) / (win.los - win.aos)) * 100) : 0;
  return `<section class="link-block">${band(site ? 'Contacto en curso' : 'Próximo contacto', `<b>${station.id}</b>`, 'enlace')}
 <div class="contact-line"><strong>${station.name}</strong><div><span>${site ? 'LOS' : 'AOS'} en</span><b>${left}</b></div></div>
 <div class="ruler" role="img" aria-label="${Math.round(pc)} por ciento del pase completado">
 <div style="width:${pc}%"></div>${Array.from({ length: 21 }, (_, i) => `<i style="left:${i * 5}%"></i>`).join('')}</div>
 <div class="edges"><span>AOS ${time(stamp(win.aos))}</span><span>LOS ${time(stamp(win.los))}</span></div>
 <div class="azel">${site ? `<span>Azimut <b>${number(site.az, 1)}°</b></span><span>Elevación <b>${number(site.el, 1)}°</b></span><span>Alcance <b>${number(site.range_km, 0)} km</b></span>` : 'Sin recepción · Estación prevista'}</div>
 </section>`;
}
function telemetry(keys) {
  return `<section class="channels">${band('Telemetría', `<span>${time(S.tm.utc)} UTC</span>`, page === 'salud' ? '' : 'salud')}
 <div class="readouts">${keys
   .map((k) => {
     const [label, unit, ico, d] = fields[k];
     return `<a class="channel" href="#historial/${k}" title="Historial de ${label}">
 <span class="ch-label">${layout.channelIcons ? symbol(ico) : ''}${label}</span>
 <b>${number(S.tm[k], d)} <small>${unit}</small></b>
 <canvas class="spark" data-key="${k}" role="img" aria-label="Tendencia reciente de ${label}"></canvas></a>`;
   })
   .join('')}</div>
 </section>`;
}
function schedule(limit = 4) {
  return `<section class="schedule">${band('Ventanas de contacto', limit > 4 ? '<span>UTC · Máscara 10°</span>' : '<span>UTC</span>', page === 'terreno' ? '' : 'terreno')}
 ${table(
   ['Estación', 'AOS', 'LOS', 'Pico', ...(limit > 4 ? ['Duración'] : []), 'Estado'],
   S.passes.slice(0, limit).map((w) => {
     const live = active(w);
     const t = (n) =>
       time(stamp(n)) +
       (date(stamp(n)) !== date(S.now) ? `<small> ${date(stamp(n)).slice(0, 5)}</small>` : '');
     return `<tr class="${live ? 'live' : ''}"><td><b>${w.station}</b> ${bySite(w.station).name}</td>
   <td>${t(w.aos)}</td><td>${t(w.los)}</td><td>${number(w.max_el, 1)}°</td>
   ${limit > 4 ? `<td>${duration(w.los - w.aos)}</td>` : ''}<td>${live ? 'En curso' : 'En ' + duration(w.aos - S.t)}</td></tr>`;
   })
 )}</section>`;
}
function journal(n = 4) {
  return `<section class="journal">${band('Bitácora', `<span>${S.alarm ? '1 alarma' : 'Sin alarmas'}</span>`, 'eventos')}
 <div>${S.events
   .slice(0, n)
   .map(
     (e) =>
       `<div class="event"><time>${time(e.utc)}</time><b class="${severity(e)}">${escapeText(e.kind)}</b><span>${escapeText(e.detail)}</span></div>`
   )
   .join('')}</div>
 </section>`;
}
function missionScreen() {
  const m = mapView(),
    p = links();
  return `<div class="board mission-board"><h1 class="sr">Misión ÑANDÚ-1</h1>${m}<div class="stack">${p}${telemetry(['battery', 'temp', 'solar', 'load'])}</div>${schedule(4)}${journal(4)}</div>`;
}
function archiveScreen(selector, pageButtons, data) {
  const [name, unit, , dec] = fields[parameter];
  const count = historyRows.length;
  const first = historyRows[0],
    last = historyRows.at(-1);
  const values = historyRows.map((r) => r[parameter]);
  const val = (n) => `<b>${number(n, dec)} <small>${unit}</small></b>`;
  const warning = historyTruncated
    ? '<p class="bar warn">Sólo las 20.000 últimas tramas. Para consultar las anteriores, acotá el intervalo en Open MCT.</p>'
    : '';
  const range = count
    ? `${date(first.utc)} · ${time(first.utc)} – ${date(first.utc) === date(last.utc) ? '' : date(last.utc) + ' · '}${time(last.utc)}`
    : '';
  const curve = count
    ? `<canvas id="chart" class="chart" role="img" aria-label="${name}, ${range} UTC. Valores en la tabla de muestras."></canvas>`
    : '<p class="empty">Sin telemetría recibida. Ampliá el intervalo de consulta.</p>';
  const limits = count
    ? `<div class="limits"><div>Última TM${val(last[parameter])}</div><div>Mínima${val(Math.min(...values))}</div><div>Máxima${val(Math.max(...values))}</div></div>`
    : '';
  const rail = layout.historyIndex?.() || '';
  return `<div class="archive-page">
 <div class="archive-heading"><div><span class="cap">Historial de telemetría / ÑANDÚ-1</span><h1>${name} <span>${unit}</span></h1></div>${selector}</div>
 <div class="archive-data">${warning}<div class="analysis">${rail}<section class="chartbox">${band('Evolución · UTC', count ? `<span>${range}</span>` : '')}${curve}</section>${limits}</div>
 <section class="measurements">${band(`Muestras recibidas <small>${count} tramas</small>`, pageButtons)}${data}</section></div>
 </div>`;
}
