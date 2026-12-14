'use strict';
// Proyecciones de presentación. No se propaga ni se predice nada en el navegador.
const ink = {
  graphite: '#171B20',
  steel: '#252B32',
  ivory: '#E5E6DF',
  amber: '#E99640',
  orbital: '#648DB5',
};
const monoFont = (size) => `500 ${size}px "IBM Plex Mono",monospace`;
function segment(ctx, x1, y1, x2, y2, color, width = 1, dash = []) {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.setLineDash(dash);
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.setLineDash([]);
}
function spot(ctx, x, y, r, color, fill) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.lineWidth = 1;
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill();
  }
  if (color) {
    ctx.strokeStyle = color;
    ctx.stroke();
  }
}
function imprint(ctx, text, x, y, color, size = 11, align = 'left') {
  ctx.fillStyle = color;
  ctx.font = monoFont(size);
  ctx.textAlign = align;
  ctx.textBaseline = 'middle';
  ctx.fillText(text, x, y);
}
// Sólo una referencia geográfica pública de los tres emplazamientos ficticios antes de autenticar.
const network = [
  ['COR', -64.2, -31.4],
  ['USH', -68.3, -54.8],
  ['CAN', -16.5, 28.3],
];
function atlas(el, cover = false) {
  const [ctx, w, h] = canvas(el);
  if (!world || !w || !h) return;
  const globe = layout.globe;
  const light = layout.light;
  const small = w < 490;
  const radius = Math.min(w * 0.461, h * 0.457);
  const center = cover ? [-44, -26] : [S.geo.lon + 16, Math.max(-65, Math.min(65, S.geo.lat + 8))];
  const proj = globe
    ? d3
        .geoOrthographic()
        .translate([w / 2, h / 2])
        .scale(radius)
        .rotate([-center[0], -center[1]])
    : // El lienzo plano se escala en Y más abajo. El ecuador parte del centro de un plano 2:1.
      d3
        .geoEquirectangular()
        .scale(w / (Math.PI * 2))
        .translate([w / 2, w / 4]);
  const path = d3.geoPath(proj, ctx);
  const sea = light ? '#d5dce0' : '#171B20';
  const land = light ? ink.orbital : cover ? '#344552' : '#374655';
  const border = light ? '#ABC2D4' : '#61717d';
  const legend = light ? '#313e49' : '#c0c9cd';
  const live = light ? '#171B20' : ink.amber;
  const line = (obj, color, width = 0.6, fill = null, dash = []) => {
    ctx.beginPath();
    path(obj);
    ctx.lineWidth = width;
    ctx.setLineDash(dash);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (color) {
      ctx.strokeStyle = color;
      ctx.stroke();
    }
    ctx.setLineDash([]);
  };
  const sphere = { type: 'Sphere' };
  ctx.save();
  if (globe) {
    line(sphere, border, 0.8, sea);
  } else {
    ctx.fillStyle = sea;
    ctx.fillRect(0, 0, w, h);
    ctx.scale(1, (2 * h) / w);
  }
  const countries = { type: 'FeatureCollection', features: world };
  line(countries, border, globe ? 0.58 : 0.5, land);
  line(d3.geoGraticule().step([15, 15])(), light ? '#36587680' : '#8ca0b53b', 0.7);
  line(
    {
      type: 'LineString',
      coordinates: [
        [-180, 0],
        [-90, 0],
        [0, 0],
        [90, 0],
        [180, 0],
      ],
    },
    light ? '#304257' : '#899aad',
    0.75,
    null,
    [3, 4]
  );
  if (globe) {
    spot(ctx, w / 2, h / 2, radius, light ? '#314d67' : ink.orbital);
    for (let i = 0; i < 360; i += 2) {
      const k = ((i - 90) * Math.PI) / 180,
        a = radius + 4,
        b = a + (i % 30 === 0 ? 8 : i % 10 === 0 ? 5 : 2);
      segment(
        ctx,
        w / 2 + a * Math.cos(k),
        h / 2 + a * Math.sin(k),
        w / 2 + b * Math.cos(k),
        h / 2 + b * Math.sin(k),
        light ? '#40566a' : '#899baa',
        i % 10 === 0 ? 1.3 : 0.6
      );
    }
  }
  if (!cover) {
    // Misma huella gráfica de v1 para la máscara de 10° sobre una Tierra esférica.
    // La selección de estación y los límites de cada pase proceden del simulador.
    const mask = (10 * Math.PI) / 180;
    const angularRadius =
      ((Math.acos((Math.cos(mask) * 6371) / (6371 + S.geo.alt_km)) - mask) * 180) / Math.PI;
    if (Math.abs(S.geo.lat) < 90 - angularRadius) {
      const footprint = d3
        .geoCircle()
        .center([S.geo.lon, S.geo.lat])
        .radius(angularRadius)
        .precision(3)();
      line(footprint, light ? '#244d74' : '#96badb', 1.15, light ? '#244d7424' : '#648db533');
    }
    const visible = (coords) => !globe || d3.geoDistance(center, coords) < Math.PI / 2;
    const past = S.track.slice(0, 101),
      future = S.track.slice(100);
    const orbit = (coordinates, stroke, width, dash) =>
      line({ type: 'LineString', coordinates }, stroke, width, null, dash);
    orbit(past, light ? ink.ivory : '#1c2127', 4);
    orbit(past, live, 2.2);
    orbit(future, light ? ink.graphite : ink.ivory, 1.7, [5, 5]);
    for (let i = 0; i < S.track.length; i += 20) {
      if (!visible(S.track[i])) continue;
      spot(
        ctx,
        ...proj(S.track[i]),
        2.3,
        light ? ink.graphite : sea,
        i > 100 ? (light ? ink.graphite : ink.ivory) : live
      );
    }
  }
  ctx.restore();
  if (!globe) {
    for (let i = 0; i < 36; i++) {
      const x = (w * i) / 36,
        n = i * 10 - 180;
      segment(ctx, x, 0, x, i % 3 === 0 ? 9 : 4, border);
      segment(ctx, x, h, x, h - (i % 3 === 0 ? 9 : 4), border);
      if (!small && i % 6 === 0 && i > 0)
        imprint(ctx, Math.abs(n) + '°' + (n === 0 ? '' : n < 0 ? 'O' : 'E'), x + 5, 14, legend, 10);
    }
    for (let n = -60; n <= 60; n += 30) {
      let y = ((90 - n) * h) / 180;
      segment(ctx, 0, y, 6, y, border);
      segment(ctx, w - 6, y, w, y, border);
      if (!small)
        imprint(ctx, Math.abs(n) + '°' + (n === 0 ? '' : n < 0 ? 'S' : 'N'), 10, y - 7, legend, 10);
    }
  }
  const xy = (coords) => {
    let [x, y] = proj(coords);
    return [x, globe ? y : (y * 2 * h) / w];
  };
  // Mantener el símbolo circular aunque el mapa rectangular cambie de proporción.
  const satellite = cover ? null : xy([S.geo.lon, S.geo.lat]);
  if (satellite) {
    const [x, y] = satellite;
    spot(ctx, x, y, 10, live, light ? ink.ivory : sea);
    ctx.fillStyle = live;
    ctx.fillRect(x - 4, y - 4, 8, 8);
  }
  const boxes = [];
  const stations = cover ? network : S.geo.stations.map((s) => [s.id, s.lon, s.lat]);
  for (const [id, lon, lat] of stations) {
    if (globe && d3.geoDistance(center, [lon, lat]) >= Math.PI / 2) continue;
    const [x, y] = xy([lon, lat]),
      sel = !cover && S.geo.link === id;
    const fg = sel || cover ? (light ? ink.graphite : ink.amber) : light ? '#22384c' : ink.ivory;
    const offset = id === 'USH' ? 6 : id === 'CAN' ? -6 : 0;
    ctx.strokeStyle = fg;
    ctx.lineWidth = 1.5;
    ctx.fillStyle = light ? ink.ivory : sea;
    ctx.fillRect(x - 3.5, y - 3.5, 7, 7);
    ctx.strokeRect(x - 3.5, y - 3.5, 7, 7);
    if (sel) {
      ctx.fillStyle = fg;
      ctx.fillRect(x - 2, y - 2, 4, 4);
    }
    ctx.fillStyle = light ? '#E5E6DFef' : '#171B20ea';
    const labelX = x > w - 42 ? x - 40 : x + 9;
    ctx.fillRect(labelX, y - 8 + offset, 31, 16);
    imprint(ctx, id, labelX + 5, y + offset, fg, 11);
    boxes.push([Math.min(x - 4, labelX), Math.max(x + 4, labelX + 31), y + offset]);
  }
  if (cover) return;
  const [x, y] = satellite;
  const sides = x >= 112 ? [x - 110, x + 30] : [x + 30, x - 110];
  const offsets = y < 52 ? [31, -30, 54, -54] : [-30, 31, -54, 54];
  const candidates = offsets
    .flatMap((dy) => sides.map((tx) => [tx, y + dy]))
    .filter(([tx, ty]) => tx > 0 && tx + 80 < w && ty > 11 && ty < h - 11);
  const [tx, ty] = candidates.find(([tx, ty]) =>
    boxes.every(([l, r, cy]) => tx + 82 < l || tx > r + 2 || Math.abs(cy - ty) > 20)
  ) ||
    candidates[0] || [Math.max(1, Math.min(w - 81, x - 40)), y < 52 ? y + 31 : y - 30];
  segment(ctx, x + (tx < x ? -6 : 6), y + (ty > y ? 6 : -6), tx < x ? tx + 80 : tx, ty, live, 1.3);
  ctx.fillStyle = live;
  ctx.fillRect(tx, ty - 10, 80, 21);
  imprint(ctx, 'ÑANDÚ-1', tx + 40, ty + 1, light ? ink.ivory : ink.graphite, 12, 'center');
}
function plot(el, rows, key, full) {
  if (!rows.length) return;
  const [ctx, w, h] = canvas(el);
  if (w < 2 || h < 2) return;
  const light = layout.light;
  const x0 = full ? 68 : 1,
    x1 = w - (full ? 32 : 4),
    y0 = full ? 23 : 4,
    y1 = h - (full ? 36 : 5);
  const fg = light ? '#344352' : '#b6c3cf',
    grid = light ? '#a1acae' : '#4c5761';
  const col = light ? '#244f73' : layout.precisionGrid ? '#94bee3' : ink.amber;
  const vals = rows.map((m) => m[key]),
    lo = Math.min(...vals),
    hi = Math.max(...vals);
  const padValue = (hi - lo) * 0.14 || 1,
    top = hi + padValue,
    dy = top - lo + padValue;
  const start = rows[0].utc,
    durationMs = rows.at(-1).utc - start;
  const xx = (m) => x0 + (durationMs ? (m.utc - start) / durationMs : 0.5) * (x1 - x0);
  const yy = (v) => y0 + ((top - v) / dy) * (y1 - y0);
  if (full) {
    const ticks = Math.max(2, Math.floor((x1 - x0) / 115));
    for (let j = 0; j <= ticks; j++) {
      const x = x0 + ((x1 - x0) * j) / ticks;
      segment(ctx, x, y0, x, y1 + 5, grid, 0.7, layout.precisionGrid ? [] : [2, 4]);
      imprint(ctx, time(start + (durationMs * j) / ticks), x, y1 + 17, fg, 11, 'center');
      if (durationMs >= 3600000 || date(start) !== date(start + durationMs))
        imprint(ctx, date(start + (durationMs * j) / ticks).slice(0, 5), x, y1 + 29, fg, 10, 'center');
    }
    for (let j = 0; j <= 4; j++) {
      const y = y0 + ((y1 - y0) * j) / 4;
      segment(ctx, x0 - 4, y, x1, y, grid, 0.7);
      imprint(ctx, number(top - (dy * j) / 4, fields[key][3]), x0 - 11, y, fg, 11, 'right');
    }
    if (key === 'temp' && lo < 38 && hi > 38) {
      segment(ctx, x0, yy(38), x1, yy(38), fg, 1, [6, 5]);
      imprint(ctx, 'Retorno ≤ 38 °C', x0 + 8, yy(38) - 10, fg, 11);
    }
    if (layout.precisionGrid) {
      for (let i = 0; i <= ticks * 5; i++)
        segment(
          ctx,
          x0 + ((x1 - x0) * i) / (ticks * 5),
          y1 - 4,
          x0 + ((x1 - x0) * i) / (ticks * 5),
          y1,
          fg
        );
    }
  } else {
    segment(ctx, x0, h / 2, x1, h / 2, grid, 0.8, [2, 4]);
  }
  ctx.beginPath();
  ctx.strokeStyle = col;
  ctx.lineWidth = full ? 2.35 : 1.7;
  rows.forEach((row, i) => {
    const x = xx(row),
      y = yy(row[key]);
    if (!i || row.utc - rows[i - 1].utc > 2000) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
  rows.forEach((row, i) => {
    if (!rows[i + 1] || rows[i + 1].utc - row.utc > 2000 || (full && rows.length < 140 && i % 5 === 0)) {
      const r = i === rows.length - 1 ? 3 : 1.9;
      ctx.fillStyle = col;
      ctx.fillRect(xx(row) - r, yy(row[key]) - r, 2 * r, 2 * r);
    }
  });
}
function drawPlates() {
  if (!S) {
    const cover = document.querySelector('#atlas-cover');
    if (cover && !document.querySelector('#entry').hidden) atlas(cover, true);
    return;
  }
  if ($('#map')) atlas($('#map'));
  layout.drawExtra?.();
  document.querySelectorAll('.spark').forEach((el) => plot(el, S.trend, el.dataset.key, false));
  if ($('#chart')) plot($('#chart'), historyRows, parameter, true);
}
