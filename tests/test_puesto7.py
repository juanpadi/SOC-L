"""Comprobación del puesto y del proveedor Open MCT, sin servicios operativos."""

import json
import os
import secrets
import subprocess
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from flask import Flask, abort, request
from werkzeug.serving import WSGIRequestHandler, make_server

from integraciones.ingenieria.web import registrar
from scripts.requisitos import checked_node
from socl.avanzado import web
from socl.avanzado.archivo import ROOT, wall
from socl.avanzado.control import ZERO
from socl.centro.red import Red
from socl.centro.turno import Turno
from tests.temporales import TemporaryDirectory


class API(unittest.TestCase):
    def setUp(self):
        self.row = dict(seq=1, utc=ZERO, received=ZERO + 10, wall=ZERO + 500, geo={"el": 44.1})
        self.data = dict(
            run="aula",
            rows=[self.row],
            now=ZERO,
            context=dict(
                epoch=ZERO,
                now=dict(t=0, sites=[dict(visible=True)], private="privado"),
                tasks=["privado"],
                commands=[
                    dict(id="C0001", code="SYS_QUERY", actor="privado", args={"data": "privado"})
                ],
                centro=dict(
                    ground=dict(log="privado"),
                    services=dict(yamcs=dict(connected=True, token="privado")),
                ),
            ),
        )
        self.interval = Mock(return_value=dict(self.data, clipped=True))
        app = Flask(__name__)
        registrar(app, lambda: self.data, self.interval)
        self.client = app.test_client()

    def test_archivo_por_generacion(self):
        endpoint = "/api/ingenieria/intervalo"
        for params in (
            "",
            "run=aula&start=1&end=1",
            "run=aula&start=0&end=3",
            "run=aula&start=1&end=foo",
        ):
            self.assertEqual(self.client.get(endpoint + "?" + params).status_code, 400)
        self.interval.assert_not_called()
        bounds = f"&start={ZERO}&end={ZERO + 5000}"
        self.assertEqual(self.client.get(endpoint + "?run=otro" + bounds).status_code, 409)
        res = self.client.get(endpoint + "?run=aula" + bounds)
        self.interval.assert_called_with(ZERO, ZERO + 5000)
        self.assertTrue(res.json["clipped"])
        self.assertEqual(res.json["rows"], [self.row])
        self.assertNotIn("privado", res.text)

    def test_separacion_binario_y_contexto(self):
        res = self.client.get("/api/ingenieria/datos")
        self.assertNotIn("privado", res.text)
        self.assertTrue(res.json["context"]["visible"])
        self.assertEqual(res.json["rows"], [self.row])
        self.assertEqual(res.json["context"]["commands"][0], dict(id="C0001", code="SYS_QUERY"))
        with patch("integraciones.ingenieria.web.encode_tm", return_value=b"tm") as encode:
            self.assertEqual(self.client.get("/api/ingenieria/binario").data, b"tm")
        encode.assert_called_once_with({k: v for k, v in self.row.items() if k != "geo"})
        self.assertIn("geo", self.row)

    def test_sin_intervalo(self):
        app = Flask(__name__)
        registrar(app, lambda: dict(rows=[], now=ZERO, run="prueba"))
        client = app.test_client()
        self.assertFalse(client.get("/api/ingenieria/datos").json["history"])
        self.assertEqual(client.get("/api/ingenieria/intervalo").status_code, 404)


class _Sondas(Red):
    """Las pruebas de composición no dependen de Keycloak, Yamcs ni la VM."""

    def __init__(self):
        ground = Mock()
        ground.transita.side_effect = lambda packet: packet
        super().__init__(ground, Mock(), Mock(), validation=True)

    def status(self, s, total):
        self.run = s["run"]
        self.cursor = total
        self.last_ok = s["last"]["wall"]
        self.y = dict(available=True, run=self.run, seq=s["last"]["seq"], packets=total)
        self.ground.estado.return_value = dict(
            activo=True,
            sonda=wall() - 2000,
            validacion=True,
            servicio=True,
            proceso=True,
            enlace=True,
            recibidos=total,
            perdidos=0,
            ultimo=self.last_ok,
            wazuh=dict(
                agente=True, alerts=[dict(rule="101", level=4, description="Evento de prueba")]
            ),
            zabbix=dict(age_s=2, problem=False, value=1, valid=True, duration_ms=1.24),
        )
        return super().status(s, total)


class _SinRegistro(WSGIRequestHandler):
    def log_request(self, *args, **kwargs):
        pass


def navegador():
    """Ejecución optativa con Chromium del laboratorio y un origen efímero."""
    tmp = ROOT / ".local/tmp"
    captures = ROOT / ".local/etapa7/puesto"
    tmp.mkdir(exist_ok=True, parents=True)
    captures.mkdir(exist_ok=True, parents=True)
    secret = secrets.token_hex(32)
    with TemporaryDirectory(dir=tmp) as folder:
        ctrl = Turno(Path(folder), _Sondas(), validation=True)
        try:
            for at, fault in [(15, "DUP"), (30, "DELAY"), (85, "GAP")]:
                ctrl.execute(
                    "docente",
                    ["instructor"],
                    ctrl.store.revision,
                    dict(action="inject", at=at, fault=fault),
                )
            ctrl.execute(
                "vuelo",
                ["planner"],
                ctrl.store.revision,
                dict(
                    action="plan",
                    items=[dict(at=210, code="PAY_ACQUIRE", args=dict(id="AULA", priority=2))],
                ),
            )
            ctrl.execute(
                "vuelo", ["controller"], ctrl.store.revision, dict(action="step", seconds=60)
            )
            access = Mock()
            access.provider.return_value.finish.side_effect = lambda params, cookie: (
                "ensayo-puesto",
                Mock(sub="docente" if params.get("docente") else "vuelo"),
            )
            access.resolve.side_effect = lambda sub, role: (
                sub,
                ["instructor"] if sub == "docente" else ["controller", "planner"],
            )
            app = web.create(ctrl, access, validation=True)
            app.config["TRUSTED_HOSTS"] = ["127.0.0.1"]

            @app.before_request
            def restrict():
                if not secrets.compare_digest(
                    request.headers.get("X-Ensayo", "").encode(), secret.encode()
                ):
                    abort(403)
                if request.method == "POST" and (
                    request.path != "/api/action"
                    or request.json.get("action") not in ("step", "finish", "grade", "exercise")
                ):
                    abort(400)
                if request.path == "/api/ingenieria/yamcs":
                    abort(403)

            with make_server(
                "127.0.0.1", 0, app, threaded=True, request_handler=_SinRegistro
            ) as http:
                origin = "http://127.0.0.1:" + str(http.server_port)
                # Un anillo corto obliga a contrastar lector en vivo y archivo del ciclo.
                with (
                    patch.object(web, "ORIGIN", origin),
                    patch("integraciones.ingenieria.web.LIMIT", 20),
                ):
                    task = threading.Thread(target=http.serve_forever, daemon=True)
                    task.start()
                    try:
                        run = subprocess.run(
                            [checked_node(), "-e", _GUI],
                            cwd=ROOT,
                            timeout=110,
                            input=json.dumps(
                                dict(origin=origin, secret=secret, out=str(captures), epoch=ZERO)
                            ).encode(),
                            env=dict(
                                os.environ,
                                TEMP=str(tmp),
                                TMP=str(tmp),
                                TMPDIR=str(tmp),
                                PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".local/browsers"),
                            ),
                        )
                        if run.returncode:
                            raise RuntimeError("Falló el recorrido del puesto efímero.")
                    finally:
                        http.shutdown()
                        task.join()
        finally:
            ctrl.close()


_GUI = r"""
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {origin,secret,out,epoch}=JSON.parse(require('fs').readFileSync(0,'utf-8'));
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
 const context=await browser.newContext({viewport:{width:1536,height:960},locale:'es-AR',timezoneId:'America/Argentina/Buenos_Aires'});
 const errors=[];
 await context.route('**/*',route=>{
  const req=route.request();
  if(new URL(req.url()).origin!==origin) {errors.push('Solicitud externa');return route.abort();}
  return route.continue({headers:{...req.headers(),'X-Ensayo':secret}});
 });
 const page=await context.newPage();
 page.on('pageerror',error=>{console.error(error.message);errors.push(error.message)});
 page.on('response',res=>{if(res.status()>=400)console.error(res.status(),new URL(res.url()).pathname)});
 page.setDefaultTimeout(9000);
 const visible=async(selector)=>page.locator(selector).first().waitFor({state:'visible'});
 const take=async(name)=>{
   await page.evaluate(()=>document.fonts.ready);
   await page.screenshot({path:out+'/'+name+'.png',fullPage:true,animations:'disabled'});
 };
 const go=async(name)=>page.click('#nav [data-id='+name+']');
 const fits=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.goto(origin+'/auth/callback');
 await visible('#cadena [data-service=receiver]');
 assert.equal(await page.locator('#cadena [data-service]').count(),5);
 assert.equal(await page.locator('#enlaces7 [data-tool=escuela]').getAttribute('href'),'http://127.0.0.1:8765/');
 assert.equal(await page.locator('#enlaces7 [data-tool=yamcs]').getAttribute('href'),'http://127.0.0.9:18090/telemetry/parameter-lists?c=austral__realtime');
 assert.equal(await page.locator('#nav [data-id=instructor]').count(),0);
 await fits();
 await take('apertura');
 await page.setViewportSize({width:390,height:844});
 await fits();
 await take('movil');
 await page.setViewportSize({width:1536,height:960});
 await go('ground');
 assert.match(await page.innerText('#ground7'),/Zabbix/i);
 await go('security');
 assert.match(await page.innerText('#ground7'),/Evento de prueba/);
 await go('overview');
 await page.click('#clockbar [data-act=step][data-id="60"]');
 await visible('#pulse7');
 assert.match(await page.innerText('#pulse7'),/40 s de misión/);
 assert.doesNotMatch(await page.innerText('body'),/GAP/);
 await take('degradacion');
 await page.goto(origin+'/mct6?grupo=GENERAL');
 await visible('#tiempos #gen');
 await visible('.c-plot canvas');
 await page.waitForFunction(()=>document.body.innerText.includes('ANTIGUA'));
 assert(await page.locator('#archivo-yamcs').isVisible());
 assert.equal(await page.locator('#gen').getAttribute('datetime'),new Date(epoch+80000).toISOString());
 await page.goto(origin+'/#commands');
 await visible('#rango7');
 assert.equal(await page.locator('[href*="/commanding/send?c="]').count(),1);
 await page.click('#clockbar [data-act=step][data-id="60"]');
 await page.waitForFunction(()=>document.querySelector('#pulse7').hidden);
 await page.click('#rango7 button');
 await page.waitForFunction(()=>document.querySelector('#resultado7').innerText.includes('ausentes'));
 assert.match(await page.innerText('#resultado7'),/9 ausentes/);
 await take('intervalo');
 const url=await page.locator('#resultado7 a').first().getAttribute('href');
 const packets=new URL(await page.locator('#resultado7 a[href*="/telemetry/packets"]').getAttribute('href'));
 assert.equal(packets.searchParams.get('customStart'),new Date(epoch).toISOString());
 assert.equal(packets.searchParams.get('customStop'),new Date(epoch+180001).toISOString());
 await page.goto(origin+url);
 await visible('.c-plot canvas');
 const bounds=await page.evaluate(()=>window.openmct.time.getBounds());
 assert.equal(bounds.start,epoch);assert.equal(bounds.end,epoch+180000);
 assert.match(await page.getAttribute('#comparar','href'),/start=/);
 assert.equal(await page.getAttribute('#archivo-yamcs','href'),packets.href);
 const series=await page.evaluate(async()=>{
   const m=window.openmct;
   const result={};
   for (const key of ['registro','EPS_SOC','EARTH_LAT','agenda']) {
     const obj=await m.objects.get({namespace:'austral',key});
     result[key]=await m.telemetry.request(obj,m.time.getBounds());
   }
   return result;
 });
 assert.equal(series.registro.length,29);
 assert.equal(series.EPS_SOC.length,28);
 assert.equal(series.agenda.length,29);
 assert.equal(series.EARTH_LAT.length,28);
 assert.equal(series.EPS_SOC[0].utc,epoch);
 assert(series.registro.some(row=>row.received-row.utc>15000));
 assert(series.EPS_SOC.every(row=>row.utc<=epoch+80000||row.utc>=epoch+130000));
 assert(series.EARTH_LAT.every(row=>Math.abs(row.EARTH_LAT)<90));
 await page.waitForTimeout(300);
 await take('mct-general');
 for(const group of ['DINAMICA','PLAN','agenda','TCS']){
   await page.goto(origin+'/mct6?grupo='+group);
   await visible('#tiempos');
   if(group==='PLAN') {
     await visible('.c-plan');
     const plan=await page.evaluate(async()=>(await window.openmct.objects.get({namespace:'austral',key:'PLAN'})).selectFile.body);
     assert(plan.COR.length>0 && plan.Eclipse.length>0);
     assert.match(plan.Actividades[0].name,/PAY_ACQUIRE/);
   } else if(group==='agenda')await page.getByText('Generación',{exact:true}).first().waitFor();
   else await visible('.c-plot canvas');
   await page.waitForTimeout(300);
   await take('mct-'+group.toLowerCase());
 }
 await page.goto(origin+'/mct6?grupo=PLAN&run=ciclo-anterior');
 await page.waitForFunction(()=>document.body.innerText.includes('Cambió el ciclo'));
 assert.equal(await page.locator('#openmct-app').count(),0);
 await page.goto(origin+'/auth/callback?docente=1');
 await visible('#nav [data-id=instructor]');
 await go('instructor');
 page.on('dialog',dialog=>dialog.accept());
 await page.fill('form[data-form=finish] input[name=reason]','Fin de ensayo aislado');
 await page.click('form[data-form=finish] button');
 await page.fill('form[data-form=grade] textarea','Evidencia de prueba aislada');
 await page.click('form[data-form=grade] button');
 await page.selectOption('select[name=scenario]','escuela');
 assert.match(await page.inputValue('input[name=goal]'),/contacto/);
 await page.selectOption('select[name=mode]','guiado');
 await page.click('form[data-form=exercise] button');
 await visible('form[data-form=finish]');
 await go('apertura');
 assert.match(await page.innerText('#main'),/práctica guiada/i);
 assert.match(await page.innerText('#clockbar'),/T\+00:00:00/);
 assert.deepEqual(errors,[]);
 console.log('Puesto y vistas nativas de Open MCT verificados en un origen local efímero.');
 } finally { await browser.close() }
})().catch(err=>{console.error(err.message);process.exitCode=1});
"""
