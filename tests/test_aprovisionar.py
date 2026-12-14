"""Orquestación simulada. Nunca ejecuta el centro, una descarga ni WSL."""

import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from integraciones.laboratorio import linux
from scripts import aprovisionar as aula


class Aula(unittest.TestCase):
    def setUp(self):
        self.output = self.enterContext(redirect_stdout(io.StringIO()))
        self.runner = self.enterContext(patch.object(subprocess, "run"))
        self.ask = self.enterContext(patch("builtins.input", return_value=""))
        self.tty = self.enterContext(patch.object(aula, "terminal", return_value=True))
        self.prepare = self.enterContext(patch.object(aula, "preflight"))
        self.enterContext(patch.object(linux, "distros", return_value=[]))
        self.enterContext(patch.object(aula.os.path, "lexists", return_value=False))

    def test_plan_sin_efectos(self):
        for args in ([], ["--plan"]):
            self.assertEqual(aula.main(args), 0)
        self.ask.assert_not_called()
        self.assertIn("cierre-01", self.output.getvalue())
        self.assertEqual(aula.main(["consultar"]), 0)
        self.ask.return_value = "APLICAR"
        self.assertEqual(aula.main(["consultar"]), 10)
        self.tty.return_value = False
        self.assertEqual(aula.main(["aplicar"]), 2)
        self.assertEqual(aula.main(["aplicar", "extra"]), 2)
        self.prepare.assert_not_called()
        self.runner.assert_not_called()
        linux.distros.assert_not_called()

    def test_rechaza_centro_previo_incluso_despues_de_java(self):
        linux.distros.return_value = ["socl-LAB"]
        with self.assertRaises(aula.Blocked):
            aula.check_new()
        self.assertEqual(aula.main(["aplicar"]), 1)
        self.assertEqual(self.steps(), [["java"]])
        with (
            patch.object(aula.os.path, "lexists", return_value=True),
            self.assertRaises(aula.Blocked),
        ):
            aula.check_new()

    def steps(self):
        return [call.args[0][4:] for call in self.runner.call_args_list]

    def simulate(self, *, ready=True, fail=None):
        def execute(command, **kwargs):
            self.assertTrue(kwargs["check"])
            self.assertFalse(kwargs.get("shell"))
            args = command[4:]
            if args[0] == fail:
                raise subprocess.CalledProcessError(1, ["privado"])
            if args[0] == "estado":
                who = args[1]
                result = {
                    "available": ready,
                    "services": {"motor": True},
                    "connected": who == "wazuh",
                    "gestionado": True,
                    "disponible": True,
                }
                return Mock(stdout=json.dumps({who: result}).encode())

        self.runner.side_effect = execute
        return aula.main(["aplicar"])

    def test_estado_fallido_no_registra_clientes(self):
        self.assertEqual(self.simulate(ready=False), 1)
        self.assertEqual(self.steps()[-1], ["estado", "zabbix"])

    def test_corte_requiere_confirmacion(self):
        self.assertEqual(self.simulate(), 2)
        self.assertEqual(self.steps()[-1], ["iniciar"])

    def test_diagnostico_fallido_no_hace_copia(self):
        self.ask.return_value = "CORTE"
        self.assertEqual(self.simulate(fail="diagnostico"), 1)
        self.assertEqual(self.steps()[-1], ["diagnostico"])
        self.assertNotIn("privado", self.output.getvalue())

    def test_copia_fallida_no_detiene_el_centro(self):
        self.ask.return_value = "CORTE"
        self.assertEqual(self.simulate(fail="verificar"), 1)
        self.assertEqual(self.steps()[-1], ["verificar", "cierre-01"])

    def test_recorrido(self):
        self.ask.return_value = "CORTE"
        self.assertEqual(self.simulate(), 0)
        self.assertEqual(
            self.steps()[-7:],
            [
                ["diagnostico"],
                ["respaldar", "cierre-01"],
                ["verificar", "cierre-01"],
                ["diagnostico"],
                ["detener"],
                ["iniciar", "identidad"],
                ["estado", "identidad"],
            ],
        )
