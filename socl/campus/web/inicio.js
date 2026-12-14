'use strict';
(() => {
  const q = (s) => document.querySelector(s),
    icon = Austral.icon,
    esc = (s) => String(s ?? '').replace(/[<>&"']/g, (c) => '&#' + c.charCodeAt(0) + ';'),
    block = q('#content');
  const items = {
    inicio: ['Inicio'],
    academia: ['Academia', 'SOC-L Academy', 'Cursos y procedimientos para operar y proteger la misión.'],
    operaciones: [
      'Operaciones',
      'Operaciones de misión',
      'Control, seguimiento e ingeniería de ÑANDÚ-1.',
    ],
    cyber: ['Cyber Range', 'Cyber Range', 'Detección, análisis y respuesta a incidentes.'],
    practica: ['Entrenamiento', 'Centro de entrenamiento', 'Prácticas guiadas y evaluación de turnos.'],
    biblioteca: ['Biblioteca', 'Biblioteca técnica', 'Manuales y referencias de consulta.'],
    admin: ['Administración', 'Administración', 'Configuración, acceso y recuperación.'],
  };
  const lessons = window.ACADEMY.es;
  let session = '',
    catalogue,
    state,
    learned = [],
    page,
    selection = 'NOM',
    profile = 0,
    active = false,
    submitted,
    cycle,
    polling = false,
    ending = false,
    failures = 0;
  function error(text = '') {
    q('#alert').textContent = text;
    q('#alert').hidden = !text;
  }
  async function post(action, params = {}) {
    const resp = await fetch('/local', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Puesto': session },
      body: JSON.stringify({ action, ...params }),
    });
    if (!resp.ok)
      throw Error(
        resp.status === 403
          ? 'Venció el acceso local. Volvé a abrir el lanzador.'
          : resp.status === 409
            ? 'Esa selección no está disponible en el estado actual. Revisá el perfil y la práctica.'
            : 'No se pudo completar la operación. Revisá el diagnóstico en Administración.'
      );
    return resp.json();
  }
  const home =
    () => `<section class="welcome"><div class="horizon" aria-hidden="true"></div><h1><img src="/puesto/socl.svg" alt="SOC-L"></h1><div class="full">Space Operations &amp; Cybersecurity Lab</div><p class="tagline">Formación, operación y defensa<br> de misiones espaciales</p><div class="label"><strong>ÑANDÚ-1</strong><span id="mission">Simulación local</span></div></section>
<div class="tiles">${Object.entries(items)
      .slice(1)
      .map(
        ([key, [, label, desc]]) =>
          `<a class="tile" href="#${key}"><span class="photo" aria-hidden="true"></span>${icon(key)}<strong>${label}</strong><span class="desc">${desc}</span><span class="arrow">${icon('arrow')}</span></a>`
      )
      .join('')}</div>`;
  const title = (label, name) => `<p class="kicker">${label}</p><h1>${esc(name)}</h1>`;
  const practice = {
    F02: 'GUARDIA',
    F03: 'PLAN',
    F04: 'TERM',
    M01: 'GUARDIA',
    M02: 'TERM',
    M03: 'TERM',
    M04: 'PLAN',
    M05: 'NOM',
    M06: 'TERM',
    T01: 'CYB-04',
    T02: 'CYB-02',
    T03: 'CYB-07',
    T04: 'CYB-02',
    T05: 'CYB-10',
    C01: 'CYB-01',
    C02: 'CYB-03',
    C03: 'CYB-03',
    C04: 'CYB-01',
    C05: 'CYB-01',
  };
  function academy(id) {
    const l =
      lessons.find((x) => x.id === id) || lessons.find((x) => !learned.includes(x.id)) || lessons[0];
    const next = lessons[lessons.indexOf(l) + 1],
      key = practice[l.id] || 'NOM';
    return `<div class="line9 end"><div>${title('SOC-L Academy / Estudio local', 'Academia')}</div><div class="line9"><progress max="${lessons.length}" value="${learned.length}" aria-label="Autoevaluaciones completas"></progress><span id="adv">${learned.length} de ${lessons.length} módulos</span></div></div>
 <div class="page9"><aside class="rail" aria-label="Trayectos de aprendizaje">${[
   ...new Set(lessons.map((x) => x.track)),
 ]
   .map(
     (name) =>
       `<h2>${esc(name)}</h2>${lessons
         .filter((x) => x.track === name)
         .map(
           (x) =>
             `<a href="#academia/${x.id}" ${x === l ? 'aria-current="page"' : ''}><span>${x.id}</span>${esc(x.title)} <b data-id="${x.id}">${learned.includes(x.id) ? '✓' : ''}</b></a>`
         )
         .join('')}`
   )
   .join('')}</aside>
 <article class="lesson"><div class="kicker">${l.id} / ${esc(l.track)}</div><h1>${esc(l.title)}</h1>
 <p class="aim">${esc(l.purpose)}</p><p class="muted"><b>Antes de empezar</b> · ${esc(l.requires)}</p><h2>Conceptos</h2><p>${esc(l.theory)}</p>
 <details><summary>Glosario y referencias</summary><p>${esc(l.glossary)}</p><p>Lecturas opcionales que requieren conexión a Internet.</p><p><a target="_blank" rel="noopener noreferrer" href="https://github.com/juanpadi/SOC-L/releases">SOC-L Academy · Tutorial y materiales disponibles en versiones publicadas ↗</a></p>${l.sources
   .filter((x) => x.url.startsWith('https://'))
   .map(
     (x) =>
       `<p><a target="_blank" rel="noopener noreferrer" href="${esc(x.url)}">${esc(x.name)} ↗</a></p>`
   )
   .join('')}</details>
 <a target="_blank" rel="noopener" href="/clase/${l.image}"><img src="/clase/${l.image}" alt="Ampliar captura del laboratorio para ${esc(l.title)}"></a>
 <small class="muted">Captura de referencia del laboratorio. Podés ampliarla en otra pestaña.</small>
 <h2>Actividad en el laboratorio</h2><p>${esc(l.practice)}</p>
 <a class="goto" href="#practica/${key}">Preparar ${esc(catalogue.programs[key].name)} ${icon('arrow')}</a>
 <h2>Errores frecuentes</h2><p>${esc(l.errors)}</p>
 <form id="exam" data-id="${l.id}"><fieldset><legend>${esc(l.question)}</legend>${l.options.map((v, i) => `<label><input type="radio" name="choice" value="${i}" required>${esc(v)}</label>`).join('')}<div class="line9"><button>Comprobar respuesta</button>${next ? `<a href="#academia/${next.id}">Siguiente módulo →</a>` : '<a href="#practica">Ir a entrenamiento →</a>'}</div><p role="status" id="answer"></p></fieldset></form>
 <p class="muted">El progreso se guarda en este equipo y es independiente de la evaluación del instructor.</p></article></div>`;
  }
  const manuals = {
    'primeros-pasos': 'Guía inicial',
    operacion: 'Operación de misión',
    ingenieria: 'Ingeniería terrestre',
    seguridad: 'Ciberseguridad',
    directorio: 'Identidades y directorio',
    monitoreo: 'Wazuh y Zabbix',
    taller: 'Talleres guiados',
  };
  function library(id) {
    const name = Object.hasOwn(manuals, id) ? id : 'primeros-pasos';
    fetch('/manual/' + name)
      .then((r) => {
        if (!r.ok) throw Error();
        return r.text();
      })
      .then((t) => {
        const a = q('#read');
        if (a?.dataset.key === name) a.textContent = t;
      })
      .catch(() => error('No se encontró el documento local.'));
    return (
      title('Austral / Consulta sin conexión', 'Biblioteca técnica') +
      `<div class="page9"><aside class="rail">${Object.entries(manuals)
        .map(
          ([k, v]) => `<a href="#biblioteca/${k}" ${k === name ? 'aria-current="page"' : ''}>${v}</a>`
        )
        .join(
          ''
        )}</aside><article class="frame9"><pre id="read" data-key="${name}"></pre></article></div>`
    );
  }
  const row = (name, v) =>
    `<div class="status9"><span>${esc(name)}</span><strong>${esc(v)}</strong></div>`;
  const option = (v, l, v0) =>
    `<option value="${esc(v)}" ${v === v0 ? 'selected' : ''}>${esc(l)}</option>`;
  function training(id) {
    const cat = catalogue.programs;
    if (id && Object.hasOwn(cat, id)) {
      selection = id;
      profile = cat[id].level;
    } else {
      profile = page === 'cyber' ? 2 : page === 'operaciones' ? 1 : 0;
      selection = profile === 2 ? 'CYB-01' : profile === 1 ? 'GUARDIA' : 'NOM';
    }
    return (
      title('Austral / Preparación', items[page][1]) +
      `<p>Elegí los recursos de esta sesión. Cada práctica abre un libro independiente.</p><div class="choice">${catalogue.profiles.map((x, i) => `<button data-profile="${i}"><b>${esc(x)}</b><span>${['Meridiano y Open MCT. Para empezar sin infraestructura adicional.', 'Suma Yamcs, Keycloak, Linux y Zabbix. Requiere Java y una copia preparada en WSL.', 'Incluye la estación de seguridad y Wazuh. El panel requiere memoria adicional.'][i]}</span></button>`).join('')}</div>
 <div class="page9 split9"><section class="frame9"><h2>Configurar ejercicio</h2><form id="setup"><div class="line9"><label>Práctica<select id="code" name="code"></select></label><label>Modalidad<select name="mode" id="mode"></select></label></div><div id="brief"></div>
 <label id="wazuh"><span><input type="checkbox" name="panel" checked> Preparar Wazuh Dashboard</span></label>
 <details><summary>Opciones de entrenamiento</summary><div class="line9"><label>Demora en segundos<input min="0" max="3600" step="5" name="delay" type="number" value="0" required></label><label>Variante<select name="variant"><option>0</option><option>1</option><option>2</option></select></label></div></details>
 <p id="need" class="muted"></p><div class="actions9"><button class="goto" id="start">Iniciar práctica ${icon('arrow')}</button><button id="prepare" hidden>Preparar infraestructura</button></div></form></section>${statusPanel()}</div>`
    );
  }
  function selectProfile() {
    document
      .querySelectorAll('[data-profile]')
      .forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.profile === profile)));
    q('#code').innerHTML =
      Object.entries(catalogue.programs)
        .filter(([, x]) => x.level <= profile)
        .map(([k, x]) => option(k, k + ' · ' + x.name, selection))
        .join('') + option('Sorteo', 'Sorteo', selection);
    q('#mode').innerHTML = catalogue.modes
      .slice(0, profile ? 5 : 2)
      .map((x) => option(x, x, 'Guiada'))
      .join('');
    q('#wazuh').hidden = profile !== 2;
    const brief = () => {
      selection = q('#code').value;
      const x = catalogue.programs[selection];
      q('#brief').innerHTML = x
        ? `<p>${esc(x.objective)}</p><p class="muted">${esc(x.tools.join(' · '))}</p>`
        : '<p>El supervisor selecciona una práctica compatible al abrir el libro.</p>';
    };
    if (state.plan && state.profile === catalogue.profiles[profile]) {
      q('#code').value = state.plan.code;
      q('#mode').value = state.plan.mode;
      q('#setup [name=delay]').value = state.plan.delay;
      q('#setup [name=variant]').value = state.plan.variant;
      q('#wazuh input').checked = state.plan.panel;
    }
    q('#code').onchange = brief;
    brief();
    update();
  }
  const statusPanel =
    () => `<aside id="progress9" class="frame9"><h2>Estado de la práctica</h2><div role="status" id="phase"></div>
 <div class="actions9"><button class="goto" id="begin" hidden>Comenzar práctica →</button><button class="goto" id="open" hidden>Abrir Hub →</button><button id="stop" hidden>Detener</button></div><div id="health"></div><p class="muted">Detener conserva el libro. La infraestructura de práctica se retira al terminar.</p></aside>`;
  function admin() {
    return (
      title('Austral / Puesto local', 'Administración') +
      `<div class="page9 split9"><section class="frame9"><h2>Preparación de esta instalación</h2><p>El inventario comprueba archivos locales. La conexión a cada servicio se verifica durante el inicio.</p><div id="checks"></div><div class="actions9"><button id="admin" class="goto">Abrir mantenimiento local</button><button id="diagnose">Volver a comprobar</button></div><p>En la ventana de escritorio podés instalar, configurar SSO, administrar respaldos, recuperar y actualizar la instalación. Para gestionar funciones, abrí Mis accesos en Puestos con una sesión federada.</p></section>${statusPanel()}</div>`
    );
  }
  function render() {
    if (!catalogue || !state) return;
    const [key, id] = location.hash.slice(1).split('/');

    page = Object.hasOwn(items, key) ? key : 'inicio';
    q('#menu').innerHTML = Object.entries(items)
      .map(
        ([k, [name]]) =>
          `<a href="#${k}" ${page === k ? 'aria-current="page"' : ''}>${icon(k)}${esc(name)}</a>`
      )
      .join('');
    document.title = items[page][0] + ' · SOC-L Austral';
    error();
    block.innerHTML = {
      inicio: home,
      academia: academy,
      biblioteca: library,
      admin,
      practica: training,
      operaciones: training,
      cyber: training,
    }[page](id);
    if (q('#code')) selectProfile();
    else update();
    if (q('.rail [aria-current]'))
      q('.rail').scrollTop = Math.max(
        0,
        q('.rail [aria-current]').offsetTop - q('.rail').offsetTop - 60
      );
    q('#central').focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
  function update() {
    const t = state;
    if (!t || !q('#availability')) return;
    const name = t.healthy
      ? 'Hub disponible'
      : t.reservation
        ? 'Infraestructura preparada'
        : t.playing
          ? 'En preparación o cierre'
          : 'Sin práctica activa';
    q('#availability').textContent = name;
    if (q('#mission')) q('#mission').textContent = name;
    if (q('#phase')) {
      const phase = t.error || t.phase;
      if (q('#phase').textContent !== phase) q('#phase').textContent = phase;
      q('#health').innerHTML =
        (t.profile ? row('Perfil', t.profile) : '') +
        (t.plan ? row('Selección', t.plan.code + ' · ' + t.plan.mode) : '') +
        (t.infrastructure != null ? row('Infraestructura', t.infrastructure + ' s') : '') +
        (t.reservation ? row('Reserva disponible', t.remaining + ' s') : '') +
        Object.entries(t.services)
          .map((a) => row(...a))
          .join('') +
        (t.startup != null
          ? row('Inicio del Hub', t.startup + ' s')
          : t.seconds != null && t.playing && !t.reservation
            ? row('Transcurrido', t.seconds + ' s')
            : '');
      q('#stop').hidden = !t.playing;
      const stopLabel = t.reservation ? 'Cancelar reserva' : 'Detener';
      if (q('#stop').textContent !== stopLabel) q('#stop').textContent = stopLabel;
      q('#begin').hidden = !t.reservation;
      q('#begin').disabled = active || submitted === t.reservation;
      q('#open').hidden = !t.healthy;
    }
    if (q('#checks'))
      q('#checks').innerHTML =
        Object.entries(t.requirements)
          .map(([k, v]) => row(k, v ? 'Presente' : 'Falta'))
          .join('') + row('Espacio libre', t.disk + ' GiB');
    if (q('#start')) {
      const missing = !t.ready || (!!profile && !t.professional);
      q('#prepare').hidden = !profile;
      q('#setup')
        .querySelectorAll('input,select')
        .forEach((el) => {
          el.disabled = !!t.plan && t.playing && t.profile === catalogue.profiles[profile];
        });
      q('#prepare').disabled = missing || t.playing || active;
      q('#need').innerHTML = t.reservation
        ? 'Usá Comenzar práctica en el panel de estado para abrir la selección reservada. Para cambiarla, cancelá la reserva.'
        : t.playing && t.plan && !t.healthy
          ? 'Esperá la verificación. Vas a poder iniciar desde el panel de estado.'
          : t.playing
            ? 'Hay una sesión en este equipo. Volvé al Hub o detenela antes de iniciar otra.'
            : missing
              ? 'Revisá los requisitos en <a href="#admin">Administración</a>. La Academia está disponible.'
              : profile
                ? 'Ingresá al Hub con tu cuenta y segundo factor. Podés preparar los servicios por separado y comenzar la práctica en los próximos 10 minutos.'
                : 'Acceso de práctica asociado a este puesto.';
      q('#start').disabled = missing || t.playing || active;
    }
  }
  async function refresh() {
    const v = await post('status');
    state = v;
    update();
    failures = 0;
  }
  async function run(fn) {
    if (active) return;
    active = true;
    error();
    update();
    try {
      await fn();
    } catch (e) {
      error(e.message || 'Acción sin confirmar.');
    } finally {
      active = false;
      update();
      schedule();
    }
  }
  document.addEventListener('submit', (e) => {
    e.preventDefault();
    const f = e.target,
      d = Object.fromEntries(new FormData(f));
    if (f.id === 'exam') {
      const l = lessons.find((x) => x.id === f.dataset.id);
      if (+d.choice !== l.answer) {
        q('#answer').textContent = 'Revisá los conceptos y volvé a intentarlo.';
        return;
      }
      q('#answer').textContent = 'Correcto. ' + l.feedback;
      run(async () => {
        learned = (await post('learning', { lesson: l.id })).learned;
        q('#adv').textContent = learned.length + ' de ' + lessons.length + ' módulos';
        q('progress').value = learned.length;
        q('.rail [data-id="' + l.id + '"]').textContent = '✓';
      });
      return;
    }
    if (f.id === 'setup')
      run(async () => {
        await post(e.submitter?.id === 'prepare' ? 'prepare' : 'start', {
          ...d,
          delay: +d.delay,
          variant: +d.variant,
          profile: catalogue.profiles[profile],
          panel: profile === 2 && !!d.panel,
        });
        await refresh();
      });
  });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.profile) {
      profile = +b.dataset.profile;
      selection = profile === 2 ? 'CYB-01' : profile === 1 ? 'GUARDIA' : 'NOM';
      selectProfile();
      return;
    }
    if (b.id === 'open') {
      const win = window.open('about:blank', '_blank');
      if (win) win.opener = null;
      run(async () => {
        try {
          const x = await post('open');
          if (win) win.location.replace(x.url);
          else location.assign(x.url);
        } catch (err) {
          win?.close();
          throw err;
        }
      });
      return;
    }
    if (b.id === 'begin') {
      const reservation = state.reservation;
      run(async () => {
        await post('begin', { reservation });
        submitted = reservation;
        await refresh();
      });
      return;
    }
    if (
      b.id === 'stop' &&
      confirm(
        state.reservation
          ? '¿Retirar la infraestructura sin iniciar el ejercicio?'
          : '¿Detener la práctica y conservar el libro?'
      )
    )
      run(async () => {
        await post('stop');
        await refresh();
      });
    if (b.id === 'admin')
      run(async () => {
        await post('admin');
        b.textContent = 'Mantenimiento solicitado';
      });
    if (b.id === 'diagnose') run(refresh);
    if (b.id === 'exit')
      run(async () => {
        await post('close');
        ending = true;
        clearTimeout(cycle);
        sessionStorage.removeItem('puesto');
        document.body.innerHTML =
          '<main><h1>SOC-L · Inicio cerrado</h1><p>Podés cerrar esta pestaña. Las prácticas se detienen por separado desde el lanzador.</p></main>';
      });
  });
  function clock() {
    if (q('#wall')) q('#wall').textContent = 'UTC ' + new Date().toISOString().slice(11, 19);
  }
  function schedule(immediate = false) {
    clearTimeout(cycle);
    if (ending || polling) return;
    const busy = state?.playing && !state.healthy && !state.reservation;
    const ms = document.hidden ? 30000 : immediate ? 0 : busy ? 250 : state?.playing ? 950 : 4000;
    cycle = setTimeout(poll, ms);
  }
  async function poll() {
    if (!active && !polling && !ending) {
      polling = true;
      try {
        await refresh();
      } catch {
        if (++failures > 1) {
          error('Sin comunicación con el lanzador. Volvé a abrir SOC-L.');
          if (q('#open')) q('#open').hidden = true;
          for (const id of ['#start', '#begin', '#prepare']) if (q(id)) q(id).disabled = true;
          if (q('#availability')) q('#availability').textContent = 'Estado sin confirmar';
        }
      } finally {
        polling = false;
      }
    }
    schedule();
  }
  document.addEventListener('visibilitychange', () => {
    if (state) schedule(true);
  });
  q('.saltar').addEventListener('click', (event) => {
    event.preventDefault();
    const main = q('#central');
    main.focus({ preventScroll: true });
    main.scrollIntoView({ block: 'start' });
  });
  window.addEventListener('hashchange', render);
  window.addEventListener('lectura', (e) =>
    post('learning', { prefs: e.detail }).catch(() => error('No se guardaron las preferencias.'))
  );
  async function start() {
    const key = new URLSearchParams(location.hash.slice(1)).get('entrada');
    if (key) history.replaceState(null, '', '/');
    session = key ? (await post('enter', { key })).session : sessionStorage.getItem('puesto');
    if (!session) throw Error('Abrí SOC-L desde el lanzador de escritorio.');
    sessionStorage.setItem('puesto', session);
    const records = await Promise.all([
      post('catalogue'),
      post('status'),
      post('learning').catch(() => null),
    ]);
    catalogue = records[0];
    state = records[1];
    learned = records[2]?.learned || [];
    if (records[2]?.prefs.theme) Austral.apply(records[2].prefs);
    render();
    clock();
    setInterval(clock, 1000);
    cycle = setTimeout(poll, 1300);
  }
  start().catch((e) => {
    block.innerHTML = '<h1>SOC-L</h1>';
    error(e.message);
  });
})();
