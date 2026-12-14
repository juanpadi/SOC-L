'use strict';
// Alfabeto de la consola. Cajas de 24, extremos rectos y ejes ortogonales.
const strokes = {
  'layout-dashboard': 'M3 12h18M12 3v18M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4 M9 12l3-3 3 3-3 3z',
  activity: 'M2 13h5l3-8 4 14 3-6h5M3 5h2m14 14h2',
  'radio-tower': 'M5 3l16 12Q9 21 5 3zM13 9l5-6m-2 0h2v2M11 15l-3 6m5-5 3 5M5 21h14',
  orbit: 'M12 3a9 9 0 1 0 .01 0M3 20 20 3M3 11h4m10 2h4M8 2l-1 4M16 22l1-4',
  radio: 'M3 20h18M5 16v-3h2v3m4 0V9h2v7m4 0V4h2v12',
  bell: 'M4 16l2-3V8l3-4h6l3 4v5l2 3v1H4zM10 20h4M12 8v4',
  'shield-check': 'M4 4l8-2 8 2v9l-8 9-8-9zM8 11l3 3 5-6',
  shield: 'M4 4l8-2 8 2v9l-8 9-8-9z',
  'move-diagonal': 'M4 20 20 4M4 13v7h7M13 4h7v7',
  'chart-no-axes-combined': 'M3 3v17h18M6 15l5-6 4 3 6-8M8 20v-2m6 2v-2',
  'arrow-up-right': 'M5 19 19 5M7 5h12v12',
  'arrow-right': 'M3 12h17m-7-7 7 7-7 7',
  'log-out': 'M10 4H4v16h6M9 12h12l-4-5m4 5-4 5',
  pause: 'M7 5h3v14H7zM14 5h3v14h-3z',
  play: 'M5 4v16l14-8z',
  'skip-forward': 'M4 5v14l11-7zM19 5v14',
  'step-forward': 'M4 12h11l-5-5m5 5-5 5m9-13v16',
  'flask-conical': 'M8 3h8m-6 1v6L4 20v1h16v-1l-6-10V4M8 14h8',
  'triangle-alert': 'M12 3 2 21h20zM12 10v4m0 3v1',
  'satellite-dish': 'M3 5l16 13Q6 24 3 5zM12 11l6-7M10 18l-2 3h8M18 2v3h3',
  'battery-charging': 'M3 6h16v12H3zM22 10v4M6 9v6m4-6v6m4-6v6',
  thermometer: 'M10 14V4l2-2 2 2v10a4 4 0 1 1-4 0M12 16v2M5 6h2m-2 4h2',
  sun: 'M12 7a5 5 0 1 0 .01 0M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
  moon: 'M15 3a9 9 0 1 0 6 12A10 10 0 0 1 15 3z',
  zap: 'M13 2 4 14h7l-1 8 10-13h-8z',
  'globe-2': 'M12 3a9 9 0 1 0 .01 0M3 12h18M12 3Q3 12 12 21Q21 12 12 3',
  database: 'M3 4h18v6H3zm0 10h18v6H3zM6 7h4m-4 10h4',
  'list-filter': 'M4 5h16M4 12h13M4 19h8',
  'list-checks': 'M2 5l2 2 3-4M10 5h11M2 12h4m4 0h11M2 19h4m4 0h11',
  cpu: 'M5 5h14v14H5zM8 2v3m8-3v3M8 19v3m8-3v3M2 8h3m-3 8h3m14-8h3m-3 8h3M9 9h6v6H9z',
  send: 'M3 3l18 9-18 9 3-9-3-9zm3 9h8',
  'chevron-left': 'M15 4l-8 8 8 8',
  'chevron-right': 'M9 4l8 8-8 8',
  'fingerprint-pattern': 'M4 13V8l5-5h6l5 5v5M8 18V9l3-2h3l2 2v9m-4-7v11M5 17l-1 3m15-3 1 3',
  server: 'M4 3h16v18H4zM4 9h16M4 15h16M7 6h3m-3 6h3m-3 6h3',
  'lock-keyhole': 'M5 10h14v11H5zM8 10V5l2-2h4l2 2v5m-4 4v3',
  menu: 'M3 5h18M3 12h18M3 19h18',
};
strokes['chart-line'] = strokes['chart-no-axes-combined'];
strokes.battery = strokes['battery-charging'];
function symbol(name) {
  return `<svg class="sig" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="miter" stroke-linecap="square" aria-hidden="true"><path d="${strokes[name] || strokes['layout-dashboard']}"/></svg>`;
}
function engrave() {
  document.querySelectorAll('[data-icon]').forEach((el) => {
    el.outerHTML = symbol(el.dataset.icon);
  });
}
