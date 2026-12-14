"""Pruebas sin servicios, respaldos reales ni ejecución privilegiada."""

import gzip
import hashlib
import io
import json
import subprocess
import unittest
from pathlib import PurePosixPath
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from integraciones.tierra import entorno
from integraciones.tierra import linux_arranque as inicio


def exigir(ok):
    if not ok:
        raise RuntimeError("no confirmado")


class Operations(unittest.TestCase):
    def cargar(self, recepcion, profesional, cyber, valido=True):
        # Sólo se simula la frontera de apertura de la copia y el canal a Linux.
        contenido = gzip.compress(b"archivo de ensayo")
        firma = hashlib.sha256(contenido).hexdigest() if valido else "0" * 64
        source = MagicMock()
        source.open.side_effect = lambda *_: io.BytesIO(contenido)
        source.stat.return_value.st_size = len(contenido)
        manifest = {"files": {"linux.tar.gz": {"sha256": firma}}}
        out = io.BytesIO()
        handle = SimpleNamespace(
            stdin=out, stdout=io.BytesIO(), poll=lambda: 0, wait=Mock(), returncode=0
        )
        with (
            patch.object(entorno, "private"),
            patch.object(entorno, "safe"),
            patch.object(entorno, "agent", return_value=source),
            patch.object(entorno.paquete, "temp"),
            patch.object(entorno.paquete, "named"),
            patch.object(entorno.paquete, "open_backup", return_value=manifest),
            patch.object(entorno.linux, "_path", return_value=source),
            patch.object(entorno, "Channel"),
            patch.object(entorno.subprocess, "CREATE_NO_WINDOW", 0, create=True),
            patch.object(entorno.subprocess, "Popen", return_value=handle) as launch,
        ):

            def abrir():
                with entorno.aula(
                    "ensayo", recepcion=recepcion, profesional=profesional, cyber=cyber
                ):
                    pass

            if not valido:
                with self.assertRaisesRegex(ValueError, "Linux sin verificar"):
                    abrir()
                launch.assert_not_called()
                return
            abrir()
            launch.assert_called_once()
            cabecera, datos = out.getvalue().split(b"\n", 1)
            self.assertTrue(datos.endswith(contenido))
            return json.loads(cabecera)

    def test_solo_operations_selecciona_la_extraccion_reducida(self):
        for rx, pro, cyber in (
            (True, True, False),
            (True, True, True),
            (True, False, False),
            (False, False, True),
        ):
            with self.subTest(rx=rx, pro=pro, cyber=cyber):
                args = self.cargar(rx, pro, cyber)
                self.assertEqual(bool(args["arranque"]), rx and pro and not cyber)
                self.assertEqual(bool(args["panel"]), pro and cyber)
                self.assertEqual(args["cyber"], cyber or not pro)
                self.assertEqual(bool(args["deb"][0]), cyber or not pro)

    def test_firma_del_componente_exigida_antes_de_iniciar(self):
        self.cargar(True, True, False, False)

    def test_extraccion_conserva_destino_atributos_y_permisos(self):
        work = PurePosixPath("/var/tmp/socl-recuperar.ensayo")
        pedido = (
            "tar",
            "-xzpf",
            "-",
            "--numeric-owner",
            "--acls",
            "--xattrs",
            "-C",
            work / "sistema",
        )
        run = Mock()
        iso = SimpleNamespace(require=exigir, run=run)
        source = object()
        fake = SimpleNamespace(geteuid=lambda: 0, getpid=lambda: 1, path=Mock())
        fake.path.lexists.return_value = False
        with patch.object(inicio, "os", fake):
            iso.isolate = lambda _: iso.run(*pedido, stdin=source)
            inicio.aislar(iso, work)
            self.assertIs(iso.run, run)
            self.assertEqual(run.call_args.args[-5:], pedido[3:])
            self.assertIs(run.call_args.kwargs["stdin"], source)
            self.assertEqual(
                {v for v in run.call_args.args if str(v).startswith("--exclude=")},
                {
                    "--exclude=var/ossec",
                    "--exclude=var/lib/wazuh-indexer",
                    "--exclude=var/lib/filebeat",
                },
            )
            fake.path.lexists.return_value = True
            with self.assertRaises(RuntimeError):
                inicio.aislar(iso, work)
            run.reset_mock()
            iso.isolate = lambda _: iso.run(*pedido[:-2], stdin=source)
            with self.assertRaises(RuntimeError):
                inicio.aislar(iso, work)
            run.assert_not_called()
            self.assertIs(iso.run, run)

    def test_espera_con_hijo_y_restitucion(self):
        wait = Mock(return_value="espera normal")
        iso = SimpleNamespace(require=exigir, wait=wait, subprocess=subprocess)
        child = Mock()
        child.poll.return_value = None

        def abrir():
            self.assertEqual(iso.wait(Mock(side_effect=[None, "muestra"])), "muestra")
            wait.assert_not_called()
            self.assertTrue(iso.wait(Mock(side_effect=[OSError(), False, True]), child))
            child.poll.return_value = 1
            iso.wait(Mock(return_value=True), child)

        with patch.object(inicio.time, "sleep") as sleep, self.assertRaises(RuntimeError):
            inicio.iniciar(iso, abrir)
        self.assertEqual([v.args[0] for v in sleep.call_args_list], [0.225, 0.04, 0.08])
        self.assertIs(iso.wait, wait)

    def test_api_y_validacion_preceden_al_servidor(self):
        trace = []
        start = Mock(side_effect=lambda name, *args: trace.append(name))
        iso = SimpleNamespace(require=exigir, start=start)
        args = ("zabbix_server", "-f", "-c", "/etc/zabbix/zabbix_server.conf")

        def verificacion():
            iso.start("nginx")
            trace.append("cuentas y series")
            iso.stage = "zabbix_servidor"
            iso.start("zabbix_agentd")
            iso.start(*args)
            trace.append("puertos")

        iso.zabbix = verificacion
        inicio.zabbix(iso, lambda: trace.append("alta"))
        self.assertIs(iso.start, start)
        self.assertEqual(
            trace,
            ["nginx", "cuentas y series", "zabbix_agentd", "alta", "zabbix_server", "puertos"],
        )

        # Si faltan verificaciones, cambia la orden o falla el alta, no se
        # acepta la copia. Un fallo posterior al alta también es vinculante.
        for case in ("sin verificacion", "orden", "ausente", "alta", "doble", "puertos"):

            def invalid(case=case):
                iso.stage = "zabbix_series" if case == "sin verificacion" else "zabbix_servidor"
                if case == "ausente":
                    return
                iso.start(*(args[:-1] if case == "orden" else args))
                if case == "doble":
                    iso.start(*args)
                if case == "puertos":
                    raise RuntimeError()

            start.reset_mock()
            iso.zabbix = invalid
            setup = Mock(side_effect=RuntimeError() if case == "alta" else None)
            with self.subTest(case=case), self.assertRaises(RuntimeError):
                inicio.zabbix(iso, setup)
            self.assertIs(iso.start, start)
            self.assertEqual(start.call_count, int(case in ("doble", "puertos")))

    def test_panel_requiere_ambas_confirmaciones(self):
        for falla in ("sonda", "lector", "ninguna"):
            lab = SimpleNamespace(
                pro=None, observe=Mock(), inspect=Mock(return_value={"link": False})
            )
            send, frontend = Mock(), Mock()
            if falla == "ninguna":
                inicio.confirmar(lab, frontend, send)
                self.assertIs(lab.pro, frontend.return_value)
                send.assert_called_once_with({"enlace": False})
            else:
                (lab.observe if falla == "sonda" else frontend).side_effect = RuntimeError()
                with self.assertRaises(RuntimeError):
                    inicio.confirmar(lab, frontend, send)
                self.assertIsNone(lab.pro)
            lab.observe.assert_called_once_with(1, 0)
