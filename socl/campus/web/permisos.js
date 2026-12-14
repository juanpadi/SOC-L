'use strict';
const id = (name) => document.getElementById(name);
const enterprise = location.pathname.endsWith('/directorio');
const labels = {
  target: 'Participante',
  scope: 'Ámbito',
  disabled: 'Suspendido',
  revision: 'Revisión',
  roles: 'Puestos',
  before: 'Antes',
  after: 'Después',
  revoked: 'Sesiones retiradas',
  sessions: 'Sesiones activas',
  enabled: 'Cuenta habilitada',
  autenticaciones: 'Ingresos',
  cambios: 'Cambios de Samba',
  fallidos: 'Ingresos fallidos',
  operacion: 'Última operación',
  muestra: 'Sonda',
  resultado: 'Resultado',
  inicial: 'Inicial',
  habilitado: 'Cuenta habilitada',
  token_activo: 'Token activo',
  pertenece_al_grupo: 'Pertenencia al grupo',
  logout_audit: 'Revocación auditada',
  update_audit: 'Cambio auditado',
  lectura: 'Lectura del parte',
  ldaps: 'LDAPS verificado',
  operaciones_locales: 'Operaciones de Samba',
  emitido: 'Aviso enviado',
  hora: 'Hora UTC',
  interrumpir: 'Interrumpir el directorio',
  rescate: 'Comprobar rescate local',
  ingresar: 'Iniciar sesión de prueba',
  acceso: 'Consultar parte',
  habilitar: 'Habilitar',
  deshabilitar: 'Deshabilitar',
  retirar: 'Retirar del grupo',
  asignar: 'Asignar',
  revocar: 'Revocar sesiones',
  suspender: 'Suspender',
  sesion: 'Comprobar sesión',
  iniciar: 'Preparar dominio',
  cerrar: 'Descartar entorno',
  recuperar: 'Recuperar el servicio',
  restaurar: 'Restaurar copia inicial',
  usuarios: 'Usuarios',
  grupos: 'Grupos',
  politica: 'Política',
  auditoria: 'Auditoría',
  estado: 'Estado',
};
const areas = {
  Consulta: ['estado', 'usuarios', 'grupos', 'politica', 'auditoria', 'sesion', 'acceso'],
  'Cuenta y grupos': ['ingresar', 'retirar', 'asignar', 'revocar', 'deshabilitar', 'habilitar'],
  Continuidad: ['interrumpir', 'rescate', 'recuperar', 'restaurar'],
};
let state,
  member,
  busy = false,
  timer;
const iso = (value) => new Date(value).toISOString().replace('T', ' ').replace('Z', ' UTC');
function el(tag, text) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  return element;
}
function report(message, error = false, login = false) {
  id('message').textContent = message;
  id('feedback').classList.toggle('error', error);
  id('login').hidden = !login;
}
function values(parent, record) {
  const dl = el('dl');
  for (const [key, value] of Object.entries(record)) {
    const name = labels[key] || key.replaceAll('_', ' ');
    dl.append(el('dt', name));
    let text = value;
    if (Array.isArray(value)) text = value.map((v) => state.available[v] || v).join(', ') || '—';
    else if (value === true || value === false) text = value ? 'Sí' : 'No';
    else if (key === 'hora') text = iso(value);
    else if (value && typeof value === 'object') {
      const dd = el('dd');
      values(dd, value);
      dl.append(dd);
      continue;
    }
    dl.append(el('dd', text ?? 'Sin respuesta'));
  }
  if (parent.tagName === 'DL') parent.replaceChildren(...dl.childNodes);
  else parent.replaceChildren(dl);
}
function button(parent, label, action) {
  const btn = el('button', label);
  btn.type = 'button';
  btn.onclick = action;
  parent.append(btn);
}
function choices(parent, actions, path, readonly = false) {
  for (const operation of actions)
    button(parent, labels[operation], () => intervene(path, operation, !readonly));
}
async function api(path = '', data) {
  const r = await fetch(
    '/api/permisos' + path,
    data
      ? {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRF': state.csrf },
          body: JSON.stringify({ ...data, run: state.run }),
        }
      : {}
  );
  const j = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (r.status === 401) {
      for (const item of document.querySelectorAll('article')) item.hidden = true;
      state = null;
    }
    const err = new Error(
      r.status === 401
        ? 'La sesión terminó. Ingresá de nuevo.'
        : j.error || 'La solicitud no fue autorizada.'
    );
    err.login = r.status === 401 || j.renew;
    throw err;
  }
  return j;
}
function drawDirectory() {
  const status = state.directory;
  id('domain').hidden = false;
  id('power').replaceChildren();
  const ready = status?.estado === 'activo';
  id('ops').hidden = !ready;
  if (!status) {
    id('capacity').textContent = 'Iniciá Cyber Range para disponer del dominio opcional.';
    return;
  }
  values(id('health'), {
    estado: status.estado,
    ...status.muestra,
    ...(status.hora ? { hora: status.hora } : {}),
  });
  let explanation =
    'La preparación requiere el paquete de directorio, 6 GiB de disco y 3 GiB de memoria libres.';
  if (!state.admin && !ready)
    explanation = 'Administración de seguridad puede iniciar el módulo para este ejercicio.';
  if (status.estado === 'no disponible')
    explanation =
      'No se confirmó la preparación. Comprobá paquetes, recursos y que el dominio no esté ocupado.';
  if (status.estado === 'preparando')
    explanation = 'Verificando archivos, certificados y servicios. Puede demorar algunos minutos.';
  if (ready) {
    explanation = status.emitido
      ? 'Última muestra enviada a Zabbix. Contrastá los cambios con Wazuh.'
      : 'Entrega de observabilidad sin confirmar.';
    const controls = id('directory-actions');
    controls.replaceChildren();
    for (const [label, operations] of Object.entries(areas)) {
      const readonly = label === 'Consulta';
      if (!state.admin && !readonly) continue;
      const section = el('div');
      section.className = 'buttons';
      choices(section, operations, '/directorio', readonly);
      controls.append(el('p', label), section);
    }
  }
  if (state.admin && status.estado !== 'preparando')
    choices(id('power'), [ready ? 'cerrar' : 'iniciar'], '/directorio');
  id('capacity').textContent = explanation;
  clearTimeout(timer);
  if (ready || status.estado === 'preparando')
    timer = setTimeout(() => refresh(true), ready ? 15000 : 3500);
}
async function refresh(silent = false) {
  if (busy) {
    timer = setTimeout(() => refresh(true), 3000);
    return;
  }
  busy = true;
  try {
    state = await api();
    document.querySelector('h1').textContent = enterprise ? 'Directorio empresarial' : 'Mis accesos';
    id('scope').textContent = state.profile + ' · ' + state.run;
    id('role').textContent = state.roles.join(' · ');
    if (!silent) report('Sesión verificada. Las decisiones corresponden al ejercicio activo.');
    if (state.admin && !state.recent)
      report('Para administrar, confirmá tu identidad. La lectura sigue disponible.', false, true);
    if (enterprise) drawDirectory();
    else {
      id('participant').textContent = state.participant;
      values(id('permissions'), state.access);
      id('membership').hidden = id('personal').hidden = false;
      id('assign').hidden = !Object.keys(state.available).length;
      id('pending').hidden = !state.pending;
      if (state.pending) {
        const { target, action, id: request } = state.pending;
        id('description').textContent = target + ' · ' + action;
        id('approve').onclick = () =>
          intervene('/autorizar', 'autorizar', true, { target, action, id: request });
      }
      id('aula').hidden = !state.account;
      id('aula-actions').replaceChildren();
      choices(id('aula-actions'), ['estado'], '/aula', true);
      if (state.admin) choices(id('aula-actions'), ['revocar', 'suspender'], '/aula');
    }
  } catch (e) {
    report(e.message, true, e.login);
  } finally {
    busy = false;
  }
}
function drawRoles(row) {
  member = row;
  id('entry').hidden = false;
  id('detail').textContent = row.target + ' · ' + (row.disabled ? 'Suspendido' : 'Habilitado');
  const options = id('roles');
  options.replaceChildren(el('legend', 'Puestos habilitados'));
  for (const [role, label] of Object.entries(state.available)) {
    const box = el('input');
    box.type = 'checkbox';
    box.value = role;
    box.checked = row.roles.includes(role);
    const line = el('label');
    line.append(box, document.createTextNode(label));
    options.append(line);
  }
  options.disabled = row.disabled || row.scope === 'observador';
  id('assignRoles').hidden = options.disabled;
  id('block').textContent = row.disabled ? 'Habilitar' : 'Suspender';
}
function confirmAction(message) {
  return new Promise((resolve) => {
    id('request').textContent = message;
    const dialog = id('confirm');
    dialog.returnValue = 'cancel';
    dialog.onclose = () => resolve(dialog.returnValue === 'ok');
    dialog.showModal();
  });
}
async function intervene(path, operation, change, body = {}) {
  if (busy || !state) return;
  const participant =
    body.target || (path === '/aula' ? 'Cuenta de ejercicio' : 'Dominio de laboratorio');
  const details = body.roles?.map((key) => state.available[key]).join(', ');
  const action =
    operation === 'autorizar' ? 'Autorizar ' + body.action : labels[operation] || 'Consultar';
  if (change && !(await confirmAction([participant, action, details].filter(Boolean).join(' · '))))
    return;
  busy = true;
  report('Solicitud enviada. Esperando confirmación…');
  const controls = document.querySelectorAll('button:not(:disabled)');
  controls.forEach((c) => (c.disabled = true));
  let success = false;
  try {
    const event = await api(path, { operation, ...body });
    id('result').hidden = false;
    id('receipt').textContent = [action, iso(event.at), event.actor, event.run].join(' · ');
    values(id('values'), event.result);
    if (!path) drawRoles(event.result.after || event.result);
    if (path === '/autorizar') id('pending').hidden = true;
    report('Solicitud confirmada. Revisá el resultado y la hora de la operación.');
    id('result').scrollIntoView({ block: 'nearest' });
    success = true;
  } catch (e) {
    report(e.message, true, e.login);
    id('feedback').scrollIntoView({ block: 'nearest' });
  } finally {
    busy = false;
    controls.forEach((c) => (c.disabled = false));
    if (success && enterprise) refresh(true);
  }
}
id('consulta').onsubmit = (e) => {
  e.preventDefault();
  intervene('', 'consultar', false, { target: id('Target').value });
};
id('Target').oninput = () => {
  member = null;
  id('entry').hidden = true;
};
function apply(operation, extra = {}) {
  if (member)
    intervene('', operation, true, { target: member.target, revision: member.revision, ...extra });
}
id('assignRoles').onclick = () =>
  apply('asignar', {
    roles: Array.from(document.querySelectorAll('#roles input:checked'), (v) => v.value),
  });
id('withdraw').onclick = () => apply('revocar');
id('block').onclick = () => apply(member.disabled ? 'habilitar' : 'suspender');
id('refresh').onclick = () => refresh();
refresh();
