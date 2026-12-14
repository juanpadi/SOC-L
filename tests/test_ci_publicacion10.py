"""La CI consulta OSV sólo en el repositorio público. Aquí todo se resuelve en memoria."""

import os
import unittest
from unittest.mock import patch

from scripts import ci_publicacion as ci


class Controles(unittest.TestCase):
    def test_enlaces_relativos_desde_manual_y_fuera(self):
        data = "[ok](../README.md#inicio)\n[mal](falta.md)\n[fuera](../../archivo)\n[web](https://example.org/)\n"
        self.assertEqual(ci.links("docs/guia.md", data, {"README.md"}), [2, 3])

    def test_consulta_solo_paquetes_bloqueados(self):
        rows = ci.packages()
        self.assertTrue(all(set(r) == {"package", "version"} for r in rows))
        self.assertEqual({r["package"]["ecosystem"] for r in rows}, {"npm", "PyPI"})
        self.assertTrue(all(set(r["package"]) == {"ecosystem", "name"} for r in rows))

    def test_osv_desactivado_fuera_de_ci_publica(self):
        with (
            patch.dict(os.environ, {"SOC_L_PUBLIC": "false", "GITHUB_ACTIONS": "true"}),
            patch.object(ci.urllib.request, "build_opener") as network,
            self.assertRaises(ValueError),
        ):
            ci.vulnerabilities()
        network.assert_not_called()

    def test_respuesta_incompleta_o_aviso_impiden_aprobar(self):
        queries = ci.packages()[:1]
        ci.review(queries, [{}])
        for result in (
            [],
            [{"next_page_token": "x"}],
            [{"error": "no disponible"}],
            [{"vulns": [{"id": "OSV-TEST-1"}]}],
        ):
            with self.assertRaises(ValueError), patch("builtins.print"):
                ci.review(queries, result)
