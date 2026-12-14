// Proveedor SOCL de lectura. Vistas, consultas y conductor de tiempo de NASA Open MCT 4.3.
(() => {
  'use strict';
  const id = (key) => ({ namespace: 'austral', key });
  const plots = {
    GENERAL: ['Estado de misión', 'EPS_SOC TCS_BAT_A ADCS_ERROR FDIR_ACTIVE', true],
    RECURSOS: ['Planificación · recursos observados', 'EPS_WH OBC_FREE PAY_STATE PAY_PENDING', true],
    TCS: ['Batería y cámara · °C', 'TCS_BAT_A TCS_BAT_B TCS_PACK TCS_CAM'],
    ACT: ['Regulación y alimentación', 'TCS_BAT_CMD TCS_BAT_ON EPS_W_BAT TCS_BAT_ISO', true],
    EPS: ['Balance de potencia · W', 'EPS_SOLAR EPS_LOAD EPS_NET EPS_W_BAT'],
    ADCS: ['Orientación · °', 'ADCS_ROLL ADCS_PITCH ADCS_YAW ADCS_ERROR'],
    OBC: ['Computadora y almacenamiento', 'OBC_CPU OBC_RAM OBC_FREE OBC_WATCHDOG', true],
    COMMS: ['Calidad y recepción', 'COMMS_QUALITY COMMS_RATE COMMS_MISSED COMMS_ERRORS', true],
    PAYLOAD: ['Productos de observación', 'PAY_CAPTURED PAY_DELIVERED PAY_ONBOARD PAY_PENDING'],
    FDIR: ['Protección autónoma', 'FDIR_ACTIVE FDIR_UNACK FDIR_TCS_HOT FDIR_EPS_LOW', true],
  };
  const events = new Set();
  const clocks = new Set();
  let snapshot;
  let channels;
  let ordered;
  let conflicts;
  let suspect;
  let invalid;
  let status;
  const series = (identifier) => ({
    identifier,
    interpolate: 'none',
    markers: true,
    markerSize: 4,
    alarmMarkers: true,
  });

  const input = new URLSearchParams(location.search);
  const geo = {
    EARTH_LAT: ['Latitud de subsatélite', 'lat', '°'],
    EARTH_LON: ['Longitud de subsatélite', 'lon', '°'],
    EARTH_EL: ['Elevación del enlace', 'el', '°'],
    EARTH_SUN: ['Iluminación orbital', 'sunlit', ''],
  };
  const planListeners = new Set();
  let updatePlan;
  let historyCache;
  let historyStatus = '';
  let archiveSummary = null;
  let gaps = 0;
  let repeats = 0;
  let late = 0;
  function missionPlan() {
    const { epoch, commands = [], contacts = [], eclipses = [] } = snapshot.context || {};
    const plan = { COR: [], USH: [], CAN: [], Eclipse: [], Actividades: [] };
    const add = (type, start, end, name, color, textColor = '#171b20') => {
      if (!plan[type] || ![epoch, start, end].every(Number.isFinite) || end <= start) return;
      plan[type].push({
        type,
        start: epoch + 1000 * start,
        end: epoch + 1000 * end,
        name,
        color,
        textColor,
      });
    };
    for (const p of contacts)
      add(p.station, p.aos, p.los, p.station + ' · ' + Math.round(p.max_el) + '°', '#96badb');
    for (const p of eclipses) add('Eclipse', p.start, p.end, 'Eclipse', '#46515a', '#e5e6df');
    for (const p of commands) {
      if (!['CANCELADO', 'RECHAZADO', 'TIEMPO AGOTADO'].includes(p.status))
        add('Actividades', p.at, p.end, [p.id, p.code, p.station, p.status].join(' · '), '#e99640');
    }
    return { body: plan };
  }
  function uniqueFrames(rows) {
    const unique = new Map();
    const conflict = new Set();
    for (const row of rows) {
      const prev = unique.get(row.seq);
      if (!prev) unique.set(row.seq, row);
      else if (
        prev.utc !== row.utc ||
        JSON.stringify(prev.values) !== JSON.stringify(row.values) ||
        JSON.stringify(prev.quality) !== JSON.stringify(row.quality)
      )
        conflict.add(row.seq);
    }
    const list = [...unique.values()]
      .filter((r) => !conflict.has(r.seq))
      .sort((a, b) => a.utc - b.utc || a.seq - b.seq);
    const seq = Array.from(unique.keys());
    return {
      list,
      summary: {
        conflicts: conflict.size,
        repeats: rows.length - unique.size,
        gaps: seq.length ? Math.max(...seq) - Math.min(...seq) + 1 - seq.length : 0,
        late: rows.filter((r) => r.received - r.utc > 5000).length,
      },
    };
  }
  async function archive(start, end) {
    // Una sola consulta compartida por las series de un mismo gráfico.
    const run = snapshot.run;
    const from = Math.floor(start),
      to = Math.ceil(end);
    const key = [run, from, to, snapshot.total].join('/');
    if (historyCache?.key !== key) {
      const query = new URLSearchParams({ run, start: from, end: to });
      const item = { key };
      item.promise = (async () => {
        const res = await fetch('/api/ingenieria/intervalo?' + query, {
          cache: 'no-store',
          signal: AbortSignal.timeout(30000),
        });
        if (!res.ok) throw Error('El archivo no está disponible.');
        const body = await res.json();
        if (body.run !== snapshot.run) throw Error('Cambió el ciclo.');
        const frames = uniqueFrames(body.rows);
        if (historyCache === item) {
          archiveSummary = frames.summary;
          historyStatus = body.clipped ? 'Rango recortado' : 'Archivo';
          report();
        }
        return { rows: body.rows, ordered: frames.list };
      })().catch((err) => {
        if (historyCache === item) {
          historyCache = null;
          archiveSummary = null;
          historyStatus = 'Sin archivo';
          report();
        }
        throw err;
      });
      historyCache = item;
    }
    return historyCache.promise;
  }
  function numeral(k, v) {
    return channels[k].kind === 'enum' ? channels[k].choices.indexOf(v) : Number(v);
  }
  function timeReferences(latest) {
    document.getElementById('comparar').hidden = !snapshot.context;
    const set = (key, stamp) => {
      const field = document.getElementById(key);
      if (Number.isFinite(stamp)) {
        const iso = new Date(stamp).toISOString();
        field.textContent = iso.slice(11, 23);
        field.title = iso;
        field.dateTime = iso;
      } else {
        field.textContent = '—';
        field.removeAttribute('datetime');
        field.removeAttribute('title');
      }
    };
    document.getElementById('tiempos').hidden = false;
    document.getElementById('ciclo').textContent = 'UTC · ' + snapshot.run;
    const { epoch, now } = snapshot.context || {};
    set(
      'sim',
      Number.isFinite(now?.t) && Number.isFinite(epoch)
        ? epoch + now.t * 1000
        : Math.floor(snapshot.now / 1000) * 1000
    );
    set('gen', latest?.utc);
    set('rec', latest?.received);
    set('registro', latest?.wall);
    set('civil', snapshot.host_utc);
  }
  function compare(bounds) {
    if (!snapshot.context || !bounds) return;
    const start = Math.floor(bounds.start),
      end = Math.ceil(bounds.end);
    if (
      historyStatus &&
      ((ordered.length && start > ordered[0].utc) || snapshot.total <= snapshot.rows.length)
    ) {
      archiveSummary = null;
      historyCache = null;
      historyStatus = '';
      report();
    }
    const query = new URLSearchParams({ start, end, run: snapshot.run });
    document.getElementById('comparar').href =
      (snapshot.context.campus ? '/meridiano?' : '/?') + query + '#commands';
    const address = snapshot.context.centro?.yamcs_url;
    const target = document.getElementById('archivo-yamcs');
    if (target && /^http:\/\/127\.0\.0\.(?:[89]|16):18090(?:\/|$)/.test(address)) {
      target.hidden = false;
      const packets = new URL('/telemetry/packets', address);
      packets.search = new URLSearchParams({
        c: 'austral__realtime',
        interval: 'CUSTOM',
        customStart: new Date(start).toISOString(),
        customStop: new Date(end + 1).toISOString(),
      });
      target.href = packets.href;
      target.title = 'Yamcs · ' + new Date(start).toISOString() + ' / ' + new Date(end).toISOString();
    }
  }
  function tree(mct) {
    const objects = new Map();
    const put = (key, name, type, parent, composition, model = {}) => {
      const object = {
        identifier: id(key),
        name,
        type,
        location: parent ? 'austral:' + parent : 'ROOT',
        createdBy: 'SOCL',
        modifiedBy: 'SOCL',
        ...model,
      };
      if (composition) object.composition = composition.map(id);
      objects.set(key, object);
    };
    const groups = [...new Set(Object.values(channels).map((c) => c.subsystem))];
    put('nandu', 'ÑANDÚ-1 · Simulación', 'folder', null, [
      ...(snapshot.context ? ['PLAN', 'agenda'] : []),
      ...Object.keys(plots),
      'registro',
      ...groups.map((g) => 'lista_' + g),
    ]);
    if (snapshot.context) {
      // El plan consulta estos dos modelos del SDK por clave sin namespace. No se
      // habilita persistencia ni edición de la planificación en el navegador.
      mct.objects.addProvider('', {
        async get(identifier) {
          const key = identifier.key;
          if (key === 'plan-execution-monitoring' || key === 'activity-states')
            return {
              identifier,
              type: key,
              name: key,
              location: null,
              execution_monitoring: {},
              activities: {},
            };
        },
      });
      mct.install(mct.plugins.PlanLayout({ creatable: false }));
      const selectFile = missionPlan();
      const swimlaneVisibility = Object.fromEntries(Object.keys(selectFile.body).map((k) => [k, true]));
      put('PLAN', 'Planificación · ventanas y reservas', 'plan', 'nandu', null, {
        selectFile,
        configuration: { clipActivityNames: false, swimlaneVisibility },
      });
      let previous = JSON.stringify(selectFile);
      updatePlan = () => {
        const selectFile = missionPlan();
        const key = JSON.stringify(selectFile);
        if (key === previous) return;
        previous = key;
        const updated = {
          ...objects.get('PLAN'),
          selectFile,
          persisted: snapshot.host_utc,
          modified: snapshot.host_utc,
        };
        objects.set('PLAN', updated);
        for (const notify of planListeners) notify(updated);
      };
    }
    for (const [key, [name, keys, stacked]] of Object.entries(plots)) {
      const members = keys.split(' ');
      put(
        key,
        key + ' · ' + name,
        'telemetry.plot.' + (stacked ? 'stacked' : 'overlay'),
        'nandu',
        members,
        {
          configuration: {
            series: members.map((k) => series(id(k))),
            objectStyles: {},
            yAxis: {},
            xAxis: {},
            legend: { expandByDefault: true },
          },
        }
      );
    }
    // La tabla nativa conserva todas las recepciones y sus cuatro referencias de tiempo.
    put('registro', 'Recepciones · TCS y EPS', 'austral.log', 'nandu', null, {
      telemetry: {
        values: [
          { key: 'utc', name: 'Generación', format: 'utc', hints: { domain: 1 } },
          { key: 'seq', name: 'TM', format: 'integer', hints: { range: 1 } },
          ...[
            'TCS_BAT_A',
            'TCS_BAT_B',
            'TCS_BAT_CMD',
            'TCS_BAT_ON',
            'EPS_W_BAT',
            'TCS_BAT_ISO',
            'EPS_NET',
          ].map((key) => ({
            key,
            name: channels[key].label,
            unit: channels[key].unit,
            format: 'float',
          })),
          { key: 'quality', name: 'Excepciones de calidad', format: 'string' },
          { key: 'received', name: 'Recepción SIM', format: 'utc' },
          { key: 'wall', name: 'Recepción civil', format: 'utc' },
        ],
      },
    });
    if (snapshot.context) {
      const log = objects.get('registro').telemetry.values;
      const fields = [
        'OBC_TC_COUNT',
        'OBC_TC_TAG',
        'PAY_STATE',
        'PAY_REMAIN_S',
        'PAY_CAPTURED',
        'PAY_DELIVERED',
      ];
      put('agenda', 'Ejecución · lecturas de mando y carga útil', 'austral.log', 'nandu', null, {
        telemetry: {
          values: [
            ...log.slice(0, 2),
            ...fields.map((key) => ({
              key,
              name: channels[key].label,
              unit: channels[key].unit,
              format: channels[key].kind === 'enum' ? 'string' : 'integer',
            })),
            ...log.slice(-3),
          ],
        },
      });
    }
    for (const g of groups) {
      const keys = Object.keys(channels).filter((k) => channels[k].subsystem === g);
      put('lista_' + g, g + ' · ' + keys.length + ' parámetros', 'folder', 'nandu', keys);
    }
    for (const [k, c] of Object.entries(channels)) {
      const choices = c.choices || (c.kind === 'bool' ? ['OFF', 'ON'] : []);
      const codes = choices.map((v, i) => i + ' = ' + v).join(', ');
      put(k, c.label, 'austral.channel', 'lista_' + c.subsystem, null, {
        description: [k, c.origin, c.validity, codes].filter(Boolean).join(' · '),
        configuration: { series: [series(id(k))] },
        telemetry: {
          values: [
            { key: 'utc', name: 'Generación', format: 'utc', hints: { domain: 1 } },
            {
              key: k,
              name: c.label,
              unit: c.unit,
              format: c.kind === 'float' ? 'float' : 'integer',
              hints: { range: 1 },
            },
            { key: 'quality', name: 'Calidad', format: 'string' },
            ...(choices.length ? [{ key: 'state', name: 'Estado', format: 'string' }] : []),
            { key: 'seq', name: 'TM', format: 'integer' },
            { key: 'received', name: 'Recepción SIM', format: 'utc' },
            { key: 'wall', name: 'Recepción civil', format: 'utc' },
          ],
        },
      });
    }
    mct.types.addType('austral.channel', { name: 'TM de ÑANDÚ-1', cssClass: 'icon-telemetry' });
    mct.types.addType('austral.log', { name: 'Entregas SOC-L', cssClass: 'icon-tabular-scrolling' });
    mct.objects.addRoot(id('nandu'));
    mct.objects.addProvider('austral', {
      async get(identifier) {
        return objects.get(identifier.key);
      },
      observe(identifier, notify) {
        if (identifier.key === 'PLAN') planListeners.add(notify);
        return () => planListeners.delete(notify);
      },
    });
  }

  function convert(obj, row) {
    const { utc, seq, received, wall, values, quality } = row;
    const k = obj.identifier.key;
    if (obj.type === 'austral.log') {
      const record = {
        utc,
        seq,
        received,
        wall,
        quality:
          Object.entries(quality)
            .map(([p, q]) => p + ' ' + q)
            .join(', ') || 'GOOD',
      };
      for (const col of obj.telemetry.values)
        if (Object.hasOwn(values, col.key))
          record[col.key] = col.format === 'string' ? String(values[col.key]) : Number(values[col.key]);
      return record;
    }
    const value = geo[k] ? row.geo?.[geo[k][1]] : values[k];
    return {
      utc,
      seq,
      received,
      wall,
      quality: quality[k] || 'GOOD',
      state: String(value),
      [k]: numeral(k, value),
    };
  }

  function level(obj, row) {
    const k = obj.identifier.key;
    const c = channels[k];
    if (row.quality === 'SUSPECT') return 'Sospechosa';
    if (row[k] < c.min || row[k] > c.max) return 'Fuera de límite';
  }

  function install(mct) {
    tree(mct);
    const supports = (obj) => ['austral.channel', 'austral.log'].includes(obj.type);
    const visible = (obj, row) =>
      obj.type === 'austral.log' ||
      (row.quality[obj.identifier.key] !== 'INVALID' &&
        (!geo[obj.identifier.key] || row.geo?.[geo[obj.identifier.key][1]] != null));
    mct.telemetry.addProvider({
      supportsRequest: supports,
      supportsSubscribe: supports,
      supportsLimits: (obj) => obj.type === 'austral.channel',
      getLimitEvaluator: (obj) => ({
        evaluate(row) {
          const name = level(obj, row);
          if (name) return { name, cssClass: 'is-limit--upr is-limit--yellow' };
        },
      }),
      getLimits(obj) {
        const { min, max } = channels[obj.identifier.key];
        const warning = {};
        if (min !== undefined) warning.low = { value: min, color: '#e99640' };
        if (max !== undefined) warning.high = { value: max, color: '#e99640' };
        return { limits: async () => (Object.keys(warning).length ? { warning } : {}) };
      },
      async request(obj, options) {
        const start = options.start ?? 0,
          end = options.end ?? snapshot.now;
        const older =
          snapshot.history &&
          snapshot.total > snapshot.rows.length &&
          start > 0 &&
          start < end &&
          (!ordered.length || start <= ordered[0].utc);
        const source = older ? await archive(start, end) : { rows: snapshot.rows, ordered };
        let rows = (obj.type === 'austral.log' ? source.rows : source.ordered).filter(
          (r) => r.utc >= start && r.utc <= end && visible(obj, r)
        );
        if (options.strategy === 'latest') rows = rows.slice(-(options.size || 1));
        return rows.map((r) => convert(obj, r));
      },
      subscribe(obj, callback) {
        const record = {
          log: obj.type === 'austral.log',
          send(row) {
            if (visible(obj, row)) callback(convert(obj, row));
          },
        };
        events.add(record);
        return () => events.delete(record);
      },
    });
    mct.install(mct.plugins.UTCTimeSystem());
    mct.time.addClock({
      key: 'sim6',
      name: 'ÑANDÚ-1',
      cssClass: 'icon-clock',
      description: 'UTC simulada de SOC-L',
      currentValue: () => snapshot.now,
      on(event, fn) {
        if (event === 'tick') clocks.add(fn);
      },
      off(event, fn) {
        if (event === 'tick') clocks.delete(fn);
      },
    });
    const span = Math.max(60000, snapshot.now - (ordered[0]?.utc ?? snapshot.now) + 10000);
    const offsets = (ms) => ({ start: -ms, end: 5000 });
    mct.install(
      mct.plugins.Conductor({
        menuOptions: [
          {
            name: 'Realtime',
            timeSystem: 'utc',
            clock: 'sim6',
            clockOffsets: offsets(span),
            presets: [1, 5, 30, 120].map((n) => ({
              label: n + ' min',
              clockOffsets: offsets(n * 60000),
            })),
          },
          {
            name: 'Fixed',
            timeSystem: 'utc',
            bounds: { start: snapshot.now - span, end: snapshot.now + 5000 },
            presets: [5, 30, 120, 1440].map((n) => ({
              label: n + ' min',
              bounds: { start: () => snapshot.now - n * 60000, end: () => snapshot.now + 5000 },
            })),
          },
        ],
      })
    );
    status = mct.indicators.simpleIndicator();
    status.iconClass('icon-clock');
    mct.indicators.add(status);
    report();
  }

  function reader() {
    const byId = (k) => document.getElementById(k);
    const panel = byId('lecturas9'),
      samples = byId('muestra9'),
      groups = byId('grupo9');
    if (!panel) return;
    const choices = {
      Cruce: [
        'Térmica, potencia y protección',
        'TCS_BAT_A TCS_BAT_B TCS_BAT_CMD TCS_BAT_ON EPS_W_BAT EPS_SOLAR EPS_LOAD EPS_NET OBC_MODE FDIR_TCS_HOT COMMS_QUALITY',
      ],
      ...plots,
    };
    for (const [k, v] of Object.entries(choices)) groups.add(new Option(v[0], k));
    const stamp = (t) => (Number.isFinite(t) ? new Date(t).toISOString().replace('T', ' ') : '—');
    let frames = [],
      last,
      host,
      now;
    function draw() {
      const rows = panel.querySelector('tbody');
      rows.replaceChildren();
      const frame = frames.find((x) => x.seq === Number(samples.value));
      const explain = (r) =>
        'TM ' +
        r.seq +
        '    Generación ' +
        stamp(r.utc) +
        '    Recepción SIM ' +
        stamp(r.received) +
        '\nRegistro civil ' +
        stamp(r.wall) +
        '    Edad de misión ' +
        age(now, r.utc) +
        '    Edad civil ' +
        age(host, r.wall);
      const age = (a, b) =>
        Number.isFinite(a) && Number.isFinite(b) && a >= b ? Math.floor((a - b) / 1000) + ' s' : '—';
      byId('referencia9').textContent = frame
        ? 'Selección · ' + explain(frame) + '\nÚltima · ' + explain(last)
        : 'Sin tramas comparables en esta ventana.';
      if (!frame) return;
      for (const key of choices[groups.value][1].split(' ')) {
        const c = channels[key];
        if (!c) continue;
        const tr = rows.insertRow();
        const put = (v, warn = false) => {
          const td = tr.insertCell();
          td.textContent = v;
          if (warn) td.className = 'warn9';
        };
        put(c.label + '\n' + key);
        for (const r of [frame, last]) {
          const v = r.values[key],
            q = v == null ? 'SIN DATO' : r.quality[key] || 'GOOD';
          const outside = typeof v === 'number' && (v < c.min || v > c.max);
          put(
            q === 'INVALID' || v == null
              ? '—'
              : typeof v === 'boolean'
                ? v
                  ? 'Sí'
                  : 'No'
                : String(v).replace(/^(\-?\d+)\./, '$1,')
          );
          const warning = outside && q !== 'INVALID';
          put(
            (q === 'GOOD' && !warning ? '' : '⚠ ') + q + (warning ? ' · límite' : ''),
            q !== 'GOOD' || warning
          );
        }
        put(c.unit === 'degC' ? '°C' : c.unit || '—');
        put(
          [c.min != null ? '≥ ' + c.min : '', c.max != null ? '≤ ' + c.max : '']
            .filter(Boolean)
            .join(' · ') || '—'
        );
      }
    }
    function capture() {
      const previous = samples.value;
      frames = ordered.slice().sort((a, b) => b.seq - a.seq);
      last = frames[0];
      host = snapshot.host_utc;
      now =
        Number.isFinite(snapshot.context?.now?.t) && Number.isFinite(snapshot.context.epoch)
          ? snapshot.context.epoch + 1000 * snapshot.context.now.t
          : Math.floor(snapshot.now / 1000) * 1000;
      samples.replaceChildren(
        ...frames.map((r) => new Option('TM ' + r.seq + ' · ' + stamp(r.utc), String(r.seq)))
      );
      if (frames.some((r) => String(r.seq) === previous)) samples.value = previous;
      draw();
    }
    groups.onchange = samples.onchange = draw;
    byId('actualiza9').onclick = capture;
    byId('leer9').onclick = () => {
      capture();
      panel.showModal();
    };
  }

  function report() {
    const latest = ordered.at(-1);
    const summary = archiveSummary || { gaps, conflicts, repeats, late };
    const plural = (n, single, plural) => (n ? n + ' ' + (n === 1 ? single : plural) : '');
    const age = latest ? Math.max(0, Math.floor((snapshot.now - latest.utc) / 1000)) : 0;
    const ctx = snapshot.context;
    const receiver = ctx?.centro?.services?.receiver;
    const state = receiver?.archived
      ? 'TM de archivo · esperando recepción'
      : receiver?.available === false
        ? 'Recepción degradada'
        : ctx?.previous === 'unexpected'
          ? 'Falta TM'
          : ctx?.previous === 'los'
            ? 'LOS previsto'
            : ctx?.previous === 'unassigned'
              ? 'Sin estación'
              : receiver?.connected === false
                ? 'Recepción degradada'
                : '';
    const flags = [
      latest && age > 15 ? 'ANTIGUA' : '',
      state,
      historyStatus,
      plural(summary.gaps, 'ausente', 'ausentes'),
      summary.conflicts ? 'CONFLICTO TM' : '',
      plural(summary.repeats, 'repetida', 'repetidas'),
      plural(summary.late, 'tardía', 'tardías'),
      invalid ? invalid + ' sin lectura' : '',
      suspect ? suspect + ' sosp.' : '',
      !archiveSummary && snapshot.total > snapshot.rows.length ? 'Últimas ' + snapshot.rows.length : '',
    ].filter(Boolean);
    status.text(
      ['SIM', latest ? 'TM ' + latest.seq + ' · ' + age + ' s' : 'Sin TM', ...flags].join(' · ')
    );
    status.description(
      (flags.length ? flags.join(' · ') + '. ' : '') +
        'UTC de generación simulada. Las ausencias son saltos entre extremos de la ventana, incluidos LOS. Se omiten valores inválidos y secuencias en conflicto. Recepciones conserva las entregas.'
    );
    timeReferences(latest);
  }

  function collate() {
    const frames = uniqueFrames(snapshot.rows);
    invalid = suspect = 0;
    ({ conflicts, repeats, late, gaps } = frames.summary);
    ordered = frames.list;
    for (const q of Object.values(ordered.at(-1)?.quality || {})) {
      if (q === 'INVALID') invalid++;
      if (q === 'SUSPECT') suspect++;
    }
  }

  async function read() {
    const query = snapshot
      ? new URLSearchParams({ desde: snapshot.total, cursor: snapshot.cursor })
      : '';
    const res = await fetch('/api/ingenieria/datos?' + query, {
      cache: 'no-store',
      signal: AbortSignal.timeout(10000),
    });
    if (res.status === 401 || res.status === 403) location.replace('/');
    if (!res.ok) throw new Error('Consulta no disponible');
    return res.json();
  }

  async function tick() {
    try {
      const next = await read();
      if (next.run !== snapshot.run || (!next.append && snapshot.rows.length)) {
        location.reload();
        return;
      }
      const before = new Set(ordered.map((r) => r.seq));
      const priorConflicts = conflicts;
      const fresh = next.rows;
      next.rows = [...snapshot.rows, ...fresh].slice(-2048);
      snapshot = next;
      if (fresh.length) collate();
      if (conflicts !== priorConflicts) {
        location.reload();
        return;
      }
      clocks.forEach((fn) => fn(next.now));
      updatePlan?.();
      for (const sub of events) {
        const items = sub.log ? fresh : ordered.filter((r) => !before.has(r.seq));
        items.forEach((r) => sub.send(r));
      }
      report();
    } catch {
      status.text('SIM · Sin conexión');
      const badge = document.getElementById('ciclo');
      if (badge) badge.textContent = 'Sin conexión · datos retenidos';
    }
    setTimeout(tick, 1500);
  }

  async function start() {
    snapshot = await read();
    if (input.has('run') && input.get('run') !== snapshot.run) {
      document.getElementById('message').textContent =
        'Cambió el ciclo. Volvé a seleccionar el intervalo en SOC-L.';
      return;
    }
    channels = snapshot.parameters;
    if (snapshot.context) {
      for (const [key, [label, field, unit]] of Object.entries(geo)) {
        channels[key] = {
          label,
          unit,
          subsystem: 'TIERRA',
          kind: field === 'sunlit' ? 'bool' : 'float',
          origin: 'Geometría calculada en tierra',
          validity: 'Muestreada sólo con TM recibida',
          max_age: 15,
        };
      }
      plots.DINAMICA = ['Dinámica orbital · cálculo de tierra', Object.keys(geo).join(' '), true];
    }
    collate();
    openmct.setAssetPath('/openmct/');
    openmct.install(install);
    if (!location.hash) {
      const key = input.get('grupo');
      const group =
        key === 'registro' ||
        (snapshot.context && ['PLAN', 'agenda'].includes(key)) ||
        Object.hasOwn(plots, key)
          ? key
          : snapshot.context
            ? 'GENERAL'
            : 'TCS';
      const view =
        group === 'PLAN'
          ? 'plan.view'
          : ['agenda', 'registro'].includes(group)
            ? 'table'
            : plots[group][2]
              ? 'plot-stacked'
              : 'plot-overlay';
      const settings = new URLSearchParams({ view, hideInspector: 'true' });
      const start = Number(input.get('start')) || (group === 'PLAN' ? snapshot.now - 60000 : 0);
      const end = Number(input.get('end')) || (group === 'PLAN' ? snapshot.now + 12 * 3600000 : 0);
      if (
        Number.isSafeInteger(start) &&
        Number.isSafeInteger(end) &&
        0 < start &&
        start < end &&
        end < 4102444800000
      ) {
        settings.set('tc.mode', 'fixed');
        settings.set('tc.timeSystem', 'utc');
        settings.set('tc.startBound', start);
        settings.set('tc.endBound', end);
      }
      if (matchMedia('(max-width: 720px)').matches) settings.set('hideTree', 'true');
      history.replaceState(null, '', '#/browse/austral:nandu/austral:' + group + '?' + settings);
    }
    openmct.router.once('afterNavigation', () => {
      document
        .querySelector('.l-shell__create-button')
        ?.replaceChildren(document.getElementById('socl-toolbar').content.cloneNode(true));
      const search = document.querySelector('.c-gsearch input[type="search"]');
      if (search) search.placeholder = 'Buscar en Open MCT';
      reader();
      if (snapshot.context) {
        compare(openmct.time.getBounds());
        openmct.time.on('boundsChanged', compare);
      }
      requestAnimationFrame(() => openmct.layout.handleSyncTreeNavigation?.());
      setTimeout(tick, 1500);
    });
    openmct.start('#app');
  }
  start().catch(() => {
    const message = document.getElementById('message');
    if (message)
      message.textContent = 'No se pudo abrir Open MCT. Verificá la sesión y la conexión local.';
  });
})();
