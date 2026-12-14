'use strict';
// El navegador sólo recibe el acceso de un lector y escribe imágenes de datos de prueba.
const assert = require('node:assert/strict');
const path = require('node:path');
const crypto = require('node:crypto');

exports.visit = async function (page, kind, directory, denied) {
  const views = {};
  const result = { views, ok: false };
  let step = 'entrada';
  const reach = async (name, patterns) => {
    step = name;
    await page.waitForFunction(
      (need) => need.every((value) => document.body?.innerText.includes(value)),
      patterns
    );
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(600);
    await page.mouse.move(2, 2);
    const text = await page.locator('body').innerText();
    assert(
      !/Could not locate that|No permissions for|Unauthorized|Error fetching|Acceso denegado/i.test(text)
    );
    const snapshot = await page.screenshot({
      path: path.join(directory, kind + '-' + name + '.png'),
      animations: 'disabled',
    });
    views[name] = crypto.createHash('sha256').update(snapshot).digest('hex');
  };
  const origin = new URL(page.url()).origin;
  const z = kind === 'zabbix';
  const link = (label) => page.getByRole('link', { name: label, exact: true });
  page.setDefaultTimeout(22000);
  try {
    assert.equal(
      path.dirname(path.resolve(directory)),
      path.resolve(__dirname, '..', '..', '.local', 'etapa8', 'tierra')
    );
    assert(/^[0-9a-f]{32}$/.test(path.basename(directory)));
    if (z) {
      await reach('tablero', ['Ground Segment Operations', 'Paquetes transportados', 'Tiempo TCP']);
      await page.getByText('Monitorización', { exact: true }).first().click();
      await link('Problemas').first().click();
      await page.waitForURL('**/zabbix.php?action=problem.view*');
      await reach('problemas', ['Problemas recientes', 'Gravedad', 'Histórico']);
      await link('Equipos').first().click();
      await page.waitForURL('**/zabbix.php?action=host.view*');
      await reach('equipos', ['SOCL-Aula', '192.0.2.2', 'Activado']);
      await page
        .getByRole('row')
        .filter({ hasText: 'SOCL-Aula' })
        .getByRole('link', { name: /Datos más recientes/ })
        .click();
      await page.waitForURL('**/zabbix.php?action=latest.view*');
      await reach('ultimos', ['SOCL-Aula', 'Último valor', 'Paquetes transportados']);
      step = 'grafico';
      await page
        .getByRole('row')
        .filter({ hasText: 'Paquetes transportados' })
        .getByRole('link', { name: 'Gráficas' })
        .click();
      await page.waitForFunction(() =>
        Array.from(document.images).some((i) => i.src.includes('/chart') && i.naturalWidth > 200)
      );
      await reach('grafico', ['SOCL-Aula: Paquetes transportados', 'Mostrar como']);
      await page.locator('#filter-view-as').click();
      await page.getByText('Valores', { exact: true }).last().click();
      await page.waitForFunction(() =>
        Array.from(document.querySelectorAll('tr')).some(
          (row) => /\d\d:\d\d:\d\d/.test(row.innerText) && /\s3(\.00)?\s*$/.test(row.innerText)
        )
      );
      await reach('historial', ['SOCL-Aula: Paquetes transportados', 'Como texto sin formato']);
    } else {
      await reach('discover', ['terminal-aula', '550', 'presentacion.txt']);
      step = 'busqueda';
      const query = page.locator('[data-test-subj="queryInput"]').first();
      await query.fill('rule.id: 550 AND agent.name: "terminal-aula"');
      await query.press('Enter');
      await page.waitForFunction(
        () =>
          document.body?.innerText.includes('550') &&
          !document.body?.innerText.includes('File added to the system.')
      );
      await reach('busqueda', ['Integrity checksum changed.', 'presentacion.txt']);
      for (const [route, name, title, graph] of [
        ['threat-hunting', 'amenazas', 'Threat Hunting', 'Top 10 Alert level evolution'],
        [
          'file-integrity-monitoring',
          'integridad',
          'File Integrity Monitoring',
          'Alerts by action over time',
        ],
      ]) {
        step = name;
        await page.goto(origin + '/app/' + route);
        await reach(name, [title, graph, 'terminal-aula', 'socl-prueba']);
        await page.getByText('Events', { exact: true }).first().click();
        await reach(name + '-eventos', ['550', 'terminal-aula', 'Integrity checksum changed.']);
      }
      await page.goto(origin + '/app/endpoints-summary');
      await reach('agentes', ['001', 'terminal-aula', 'Active (1)', '192.0.2.2', 'active']);
      await page.getByText('terminal-aula', { exact: true }).first().click();
      await page.waitForTimeout(4500);
      await reach('ficha', ['terminal-aula (001)', 'Registration date', 'Last keep alive', 'active']);
    }
    step = 'autorizacion';
    const cases = z
      ? {
          usuario: ['/zabbix.php?action=user.create', {}],
          tablero: ['/zabbix.php?action=dashboard.update', {}],
          equipo: ['/zabbix.php?action=host.edit'],
          api: ['/api_jsonrpc.php', {}],
        }
      : {
          regla: [
            '/api/request',
            { id: 'default', method: 'PUT', path: '/rules/files/control.xml', body: {} },
          ],
          usuario: [
            '/api/request',
            { id: 'default', method: 'POST', path: '/security/users', body: {} },
          ],
          configuracion: [
            '/api/request',
            { id: 'default', method: 'PUT', path: '/manager/configuration', body: {} },
          ],
          alerta: ['/api/request', { id: 'default', method: 'DELETE', path: '/agents/999', body: {} }],
          patron: ['/api/saved_objects/index-pattern/control', {}],
          consola: ['/app/server-apis'],
          carga: ['/indexer/sampledata/security', {}],
        };
    result.other_denials = Array.from(denied);
    result.denials = await page.evaluate(async (cases) => {
      const statuses = {};
      for (const [name, [url, body]] of Object.entries(cases)) {
        const opts = body
          ? {
              method: 'POST',
              body: JSON.stringify(body),
              headers: { 'Content-Type': 'application/json' },
            }
          : {};
        statuses[name] = (await fetch(url, opts)).status;
      }
      return statuses;
    }, cases);
    result.ok = Object.values(result.denials).every((x) => x === 403) && !result.other_denials.length;
  } catch (error) {
    result.step = step;
    result.error = error.name;
    result.kind = [
      'locator.click',
      'waitForFunction',
      'waitForURL',
      'execution context',
      'query.fill',
      'timeout',
      'document',
      'strict mode',
      'AssertionError',
    ].find((k) => String(error.message).toLowerCase().includes(k.toLowerCase()));
    await page.screenshot({ path: path.join(directory, kind + '-incompleto.png') }).catch(() => {});
  }
  return result;
};
