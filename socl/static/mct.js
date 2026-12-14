// Adaptador de sólo lectura para Open MCT 4.3.1 y el archivo de ÑANDÚ-1.
(() => {
  'use strict';

  const channels = {
    battery: ['Carga de batería', '%'],
    voltage: ['Tensión', 'V'],
    solar: ['Generación solar', 'W'],
    load: ['Consumo', 'W'],
    temp: ['Temperatura', '°C'],
    alt_km: ['Altitud', 'km'],
    el: ['Elevación', '°'],
    range_km: ['Distancia oblicua', 'km'],
    seq: ['Secuencia', ''],
  };
  const id = (key) => ({ namespace: 'socl', key });
  const subscriptions = new Set();
  const ticks = new Set();
  const minute = 60000;
  let sample;

  async function api(path) {
    const response = await fetch(path, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
    if (response.status === 401 || response.status === 503) location.replace('/');
    if (!response.ok) throw new Error('SOC-L HTTP ' + response.status);
    return response.json();
  }

  async function readHistory(start, end) {
    const query = new URLSearchParams({ start: Math.max(0, Math.ceil(start)), end: Math.floor(end) });
    const { rows, truncated } = await api('/api/history?' + query);
    if (truncated) {
      openmct.notifications.info(
        'Se muestran las últimas 20 000 muestras. Acotá el intervalo para ver las anteriores.'
      );
    }
    return rows.sort((a, b) => a.utc - b.utc || a.seq - b.seq);
  }

  function installChannels(mct) {
    mct.types.addType('socl.channel', {
      name: 'Telemetría simulada',
      cssClass: 'icon-telemetry',
      description: 'Muestras recibidas en los pases simulados de ÑANDÚ-1.',
    });
    mct.objects.addRoot(id('nandu'));
    mct.objects.addProvider('socl', {
      async get(identifier) {
        const { key } = identifier;
        if (key === 'nandu') {
          return {
            identifier,
            type: 'folder',
            location: 'ROOT',
            name: 'ÑANDÚ-1 · Simulación',
            composition: Object.keys(channels).map(id),
          };
        }
        if (!Object.hasOwn(channels, key)) return undefined;
        const [name, unit] = channels[key];
        return {
          identifier,
          name,
          type: 'socl.channel',
          location: 'socl:nandu',
          createdBy: 'SOC-L',
          modifiedBy: 'SOC-L',
          // Los intervalos sin recepción no deben parecer mediciones continuas.
          configuration: { series: [{ identifier, interpolate: 'none', markerSize: 3 }] },
          telemetry: {
            values: [
              { key: 'utc', name: 'UTC de misión', format: 'utc', hints: { domain: 1 } },
              { key, name, unit, format: 'float', hints: { range: 1 } },
            ],
          },
        };
      },
    });
    const supports = (object) => object.type === 'socl.channel';
    mct.telemetry.addProvider({
      supportsRequest: supports,
      supportsSubscribe: supports,
      async request(object, options) {
        const rows = await readHistory(options.start, options.end);
        return options.strategy === 'latest' ? rows.slice(-(options.size || 1)) : rows;
      },
      subscribe(object, callback) {
        const subscriber = (row) => callback(row);
        subscriptions.add(subscriber);
        return () => subscriptions.delete(subscriber);
      },
    });
  }

  function installMissionTime(mct) {
    mct.install(mct.plugins.UTCTimeSystem());
    mct.time.addClock({
      key: 'socl',
      name: 'ÑANDÚ-1',
      cssClass: 'icon-clock',
      description: 'UTC del simulador SOC-L',
      currentValue: () => sample.now,
      on(event, fn) {
        if (event === 'tick') ticks.add(fn);
      },
      off(event, fn) {
        if (event === 'tick') ticks.delete(fn);
      },
    });
    const offsets = (minutes) => ({ start: -minutes * minute, end: 3000 });
    const age = sample.tm ? sample.now - sample.tm.utc : 0;
    mct.install(
      mct.plugins.Conductor({
        menuOptions: [
          {
            name: 'Realtime',
            timeSystem: 'utc',
            clock: 'socl',
            clockOffsets: offsets(5 + Math.ceil(age / minute)),
            presets: [1, 5, 30, 120].map((n) => ({ label: n + ' min', clockOffsets: offsets(n) })),
          },
          {
            name: 'Fixed',
            timeSystem: 'utc',
            bounds: { start: sample.now - 30 * minute, end: sample.now },
            presets: [5, 30, 120, 1440].map((n) => ({
              label: n + ' min',
              bounds: { start: () => sample.now - n * minute, end: () => sample.now },
            })),
          },
        ],
      })
    );
  }

  function monitor(mct) {
    const status = mct.indicators.simpleIndicator();
    status.description('Edad de la última muestra de ÑANDÚ-1 en segundos simulados');
    status.iconClass('icon-clock');
    mct.indicators.add(status);

    function update() {
      status.text(
        sample.tm
          ? 'SIM · Última TM hace ' + (sample.now - sample.tm.utc) / 1000 + ' s'
          : 'SIM · Sin telemetría'
      );
    }
    update();

    // Un único sondeo alimenta tanto el reloj como todas las vistas abiertas.
    async function poll() {
      try {
        const next = await api('/api/latest?client=openmct');
        const prev = sample.tm;
        const row = next.tm;
        let received = [];
        if (subscriptions.size && row && row.seq !== prev?.seq) {
          // Si se aceleró el reloj, completar las muestras intermedias desde el archivo.
          received =
            prev && row.seq > prev.seq + 1
              ? (await readHistory(prev.utc, row.utc)).filter(
                  (r) => r.seq > prev.seq && r.seq <= row.seq
                )
              : [row];
        }
        sample = next;
        update();
        ticks.forEach((tick) => tick(next.now));
        received.forEach((r) => subscriptions.forEach((send) => send(r)));
      } catch {
        status.text('SIM · Sin conexión con SOC-L');
      }
      setTimeout(poll, 1000);
    }
    setTimeout(poll, 1000);
  }

  async function start() {
    sample = await api('/api/latest?client=openmct');
    openmct.setAssetPath('/openmct/');
    openmct.install(installChannels);
    openmct.install(installMissionTime);
    openmct.install(monitor);
    if (!location.hash) {
      // En pantallas angostas, abrir el gráfico con los paneles laterales plegados.
      // El operador puede desplegarlos con los controles originales de Open MCT.
      const view = new URLSearchParams({ view: 'plot-single' });
      if (matchMedia('(max-width: 940px)').matches) view.set('hideInspector', 'true');
      if (matchMedia('(max-width: 720px)').matches) view.set('hideTree', 'true');
      history.replaceState(null, '', '#/browse/socl:nandu/socl:battery?' + view);
    }
    openmct.router.once('afterNavigation', () => {
      // Adaptación visual de 4.3.1. No se registra ningún proveedor de escritura.
      const create = document.querySelector('.l-shell__create-button');
      create?.replaceChildren(document.getElementById('socl-toolbar').content.cloneNode(true));
      const search = document.querySelector('.c-gsearch input[type="search"]');
      if (search) search.placeholder = 'Buscar en Open MCT';
      requestAnimationFrame(() => openmct.layout.handleSyncTreeNavigation?.());
    });
    openmct.start('#app');
  }
  start().catch((error) => {
    console.error(error);
    const message = document.getElementById('message');
    if (message)
      message.textContent = 'No se pudo abrir Open MCT. Verificá la sesión y la conexión local.';
  });
})();
