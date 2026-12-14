"""Pruebas aisladas. No registran distribuciones, inician servicios ni usan cuentas del sistema."""

import hashlib
import secrets
import subprocess
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, call, patch

from integraciones.continuidad import custodia, paquete
from integraciones.laboratorio import aceptacion, linux
from scripts import centro_aula as aula
from socl import __main__ as consola
from tests.temporales import TemporaryDirectory


class PreparacionTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.local = root / ".local"
        self.control = self.local / "preparacion-aula"
        self.control.mkdir(parents=True)
        self.enterContext(
            patch.multiple(
                aula,
                ROOT=root,
                LOCAL=self.local,
                CONTROL=self.control,
                STATE=self.control / "estado.dpapi",
                SCENARIO=self.local / "escenarios/etapa4",
                DISK=self.local / "etapa4/linux/ext4.vhdx",
            )
        )
        self.enterContext(patch.object(paquete, "BASE", self.local / "etapa5"))
        self.enterContext(patch.object(custodia, "private"))
        self.enterContext(patch.object(custodia, "protect", side_effect=lambda data, _: data))
        self.enterContext(patch.object(custodia, "recover", side_effect=lambda data, _: data))
        self.registered = self.enterContext(patch.object(aula, "registered", return_value=[]))
        self.agent = self.enterContext(patch("integraciones.tierra.entorno.agent"))
        self.command = self.enterContext(patch.object(aula, "command"))
        self.secret = Mock(return_value=secrets.token_urlsafe(20))
        self.messages = []

    def prepare(self):
        aula.execute(self.messages.append, self.secret)

    def install(self, module, *args):
        if args == ("instalar", "puente"):
            aula.DISK.parent.mkdir(parents=True)
            aula.DISK.touch()
            self.registered.return_value = [(aula.DISK.parent, 2)]
        if args[0] == "estado":
            return {
                "available": True,
                "services": {"server": True},
                "connected": args[1] == "wazuh",
                "gestionado": True,
                "disponible": True,
            }

    def dry(self):
        self.enterContext(patch.object(aula, "initial_checks"))
        self.capture = self.enterContext(patch.object(aula, "capture"))
        self.verify = self.enterContext(patch.object(aula, "verify_backup"))
        self.rescue = self.enterContext(patch.object(aula, "rescue"))
        self.diagnose = self.enterContext(patch.object(aula, "diagnose"))
        self.command.side_effect = self.install

    def test_reanudar_despues_del_respaldo_solo_reactiva_identidad(self):
        self.dry()
        self.prepare()
        self.assertEqual(aula.progress()[0], len(aula.STAGES))
        self.assertEqual(self.diagnose.call_count, 2)
        self.assertEqual(self.command.call_args_list[-3], call(aula.CENTRO, "detener"))
        self.command.reset_mock()
        self.prepare()
        self.assertEqual(
            self.command.call_args_list,
            [call(aula.CENTRO, "iniciar", "identidad"), call(aula.CENTRO, "estado", "identidad")],
        )
        self.verify.assert_called_once()
        self.rescue.assert_called_once()
        self.capture.assert_called_once()

    def test_pausa_sin_exponer_respuesta_y_reintento_en_la_fase_incompleta(self):
        self.dry()

        def interrupted(module, *args):
            if args == ("instalar", "wazuh"):
                raise subprocess.CalledProcessError(1, ["privado"])
            return self.install(module, *args)

        self.command.side_effect = interrupted
        with self.assertRaisesRegex(aula.Pausa, "Wazuh") as failure:
            self.prepare()
        self.assertNotIn("privado", str(failure.exception))
        self.assertEqual(aula.progress()[0], 4)
        self.rescue.assert_not_called()
        self.command.reset_mock()
        self.command.side_effect = self.install
        self.prepare()
        self.assertEqual(self.command.call_args_list[0], call(aula.CENTRO, "instalar", "wazuh"))
        self.capture.assert_called_once()

    def test_agente_comprobado_antes_de_instalar_wazuh(self):
        self.dry()
        self.agent.side_effect = ValueError("Huella incorrecta")
        with self.assertRaisesRegex(aula.Pausa, "Wazuh"):
            self.prepare()
        self.assertEqual(aula.progress()[0], 4)
        self.assertNotIn(call(aula.CENTRO, "instalar", "wazuh"), self.command.call_args_list)
        self.agent.side_effect = None
        self.prepare()
        self.assertEqual(self.agent.call_count, 2)
        self.assertEqual(aula.progress()[0], len(aula.STAGES))

    def test_rechaza_centro_anterior_y_misiones_ajenas(self):
        self.registered.return_value = [(self.local / "otro", 2)]
        with self.assertRaisesRegex(aula.Pausa, "SOCL-Lab"):
            self.prepare()
        self.registered.return_value = []
        (self.local / "escenarios/otro").mkdir(parents=True)
        with self.assertRaisesRegex(aula.Pausa, "otra práctica"):
            self.prepare()
        self.assertFalse(aula.STATE.exists())
        self.command.assert_not_called()

    def test_rechaza_registro_ajeno_wsl1_o_disco_reemplazado(self):
        self.dry()
        self.prepare()
        self.command.reset_mock()
        for bad in ([], [(self.local / "otro", 2)], [(aula.DISK.parent, 1)]):
            self.registered.return_value = bad
            with self.assertRaises(aula.Pausa):
                self.prepare()
        self.registered.return_value = [(aula.DISK.parent, 2)]
        aula.DISK.rename(aula.DISK.with_suffix(".conservado"))
        aula.DISK.touch()
        with self.assertRaisesRegex(aula.Pausa, "volumen"):
            self.prepare()
        self.command.assert_not_called()

    def test_no_ejecuta_comandos_en_una_distribucion_de_otra_ubicacion(self):
        aula.DISK.parent.mkdir(parents=True)
        aula.DISK.touch()
        with (
            patch.object(linux, "BASE", aula.DISK.parent.parent),
            patch.object(linux, "paths"),
            patch.object(linux, "distros", return_value=[linux.DISTRO]),
            patch.object(linux, "registered", return_value=[(self.local / "otra", 2)]),
            patch.object(linux, "check_guest") as guest,
            patch.object(linux.subprocess, "run") as run,
        ):
            with self.assertRaises(ValueError):
                linux.install()
            guest.assert_not_called()
            run.assert_not_called()

    def test_cancelar_el_alta_cierra_el_centro_y_no_inicia_el_corte(self):
        self.dry()
        self.rescue.side_effect = aula.Pausa("En pausa")
        with self.assertRaisesRegex(aula.Pausa, "En pausa"):
            self.prepare()
        self.command.assert_called_with(aula.CENTRO, "detener")
        self.capture.assert_not_called()
        self.assertEqual(aula.progress()[0], 7)

    def test_rechaza_estado_corrupto_antes_de_contactar_el_centro(self):
        aula.STATE.write_bytes(b"truncado")
        with self.assertRaisesRegex(aula.Pausa, "autenticar"):
            self.prepare()
        self.registered.assert_not_called()
        self.command.assert_not_called()

    def test_rechaza_recursos_insuficientes_antes_de_descargar(self):
        for memory, disk in ((7, 50), (12, 11)):
            with patch(
                "scripts.requisitos.platform",
                return_value={"ram_libre_gib": memory, "disco_libre_gib": disk},
            ):
                with self.assertRaisesRegex(aula.Pausa, "8 GiB"):
                    self.prepare()
            self.assertFalse(aula.STATE.exists())
        self.command.assert_not_called()

    def test_registro_se_rechaza_si_cambia_una_carpeta(self):
        self.dry()
        self.prepare()
        aula.SCENARIO.rename(self.local / "archivo")
        aula.SCENARIO.mkdir()
        with self.assertRaisesRegex(aula.Pausa, "carpeta del aula"):
            self.prepare()

    def test_no_respalda_sin_diagnostico_ni_avanza_si_falla_el_respaldo(self):
        self.dry()
        self.diagnose.side_effect = RuntimeError
        with self.assertRaises(aula.Pausa):
            self.prepare()
        self.capture.assert_not_called()
        self.assertEqual(aula.progress()[0], 8)
        self.diagnose.side_effect = None
        self.capture.side_effect = RuntimeError
        with self.assertRaises(aula.Pausa):
            self.prepare()
        self.rescue.assert_called_once()
        self.assertNotIn(call(aula.CENTRO, "detener"), self.command.call_args_list)

    def test_reintento_de_copia_conserva_preventiva(self):
        old = paquete.named("previos", aula.COPY)
        old.mkdir(parents=True)
        final = paquete.named("copias", aula.COPY)

        def backup(module, action, name):
            self.assertEqual((module, action), (aula.CONTINUIDAD, "respaldar"))
            self.assertNotEqual(name, aula.COPY)
            paquete.named("copias", name).mkdir(parents=True)

        self.command.side_effect = backup
        with patch.object(aula, "verify_backup") as check:
            aula.capture()
            aula.capture()
        self.assertEqual(check.call_count, 2)
        self.assertTrue(old.is_dir() and final.is_dir())
        self.command.assert_called_once()

    def test_copia_fria_vinculada_al_escenario(self):
        aula.SCENARIO.mkdir(parents=True)
        key = secrets.token_bytes(32)
        (aula.SCENARIO / "integrity.key").write_bytes(key)
        field = {"sha256": hashlib.sha256(key).hexdigest()}
        manifest = {
            "metadata": {"kind": "fria", "missions": {"escenarios/etapa4": {"tm": 31}}},
            "files": {"escenarios/etapa4/integrity.key": field},
        }
        with patch.object(paquete, "open_backup", return_value=manifest):
            aula.verify_backup(self.local)
            field["sha256"] = "0" * 64
            with self.assertRaises(aula.Pausa):
                aula.verify_backup(self.local)

    def test_diagnostico_espera_telemetria_real(self):
        samples = [
            {"tm_total": n, "yamcs": {"last_seq": s}} for n, s in [(0, 0), (31, 0), (31, 31)]
        ]
        with (
            patch.object(aceptacion, "wait_ready", side_effect=samples),
            patch.object(aula.time, "sleep") as sleep,
        ):
            aula.diagnose()
        self.assertEqual(sleep.call_count, 2)
        self.command.assert_called_once_with(aula.CENTRO, "diagnostico")

    def test_rescate_sintetico_no_duplica_cuentas_ni_reinicia_el_escenario(self):
        with patch.object(consola, "ROOT", aula.ROOT):
            with self.assertRaises(aula.Pausa):
                aula.rescue(lambda: None)
            aula.rescue(self.secret)
            aula.rescue(self.secret)
            self.secret.assert_called_once()
            with closing(consola.Archive(aula.SCENARIO)) as data:
                role, digest = data.account("operador")
                self.assertEqual(role, "operador")
                self.assertTrue(consola.PASSWORD.verify(digest, self.secret.return_value))
                self.assertEqual(data.read()["heads"]["tm"][0], 31)
                self.assertEqual(data.read()["rate"], 0)
                self.assertEqual(data.read()["rev"], 0)
                data.verify()
        self.command.assert_not_called()
