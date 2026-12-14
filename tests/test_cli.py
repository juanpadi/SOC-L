"""CLI sobre misiones independientes en una raíz temporal local. Sin abrir puertos."""

import json
import secrets
import shutil
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from socl import __main__ as cli
from socl.archive import Archive, IntegrityFault
from socl.mission import Mission
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / ".local" / "tmp"
        self.assertTrue(en_unidad_local(root))
        root.mkdir(parents=True, exist_ok=True)
        tmp = TemporaryDirectory(dir=root)
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name) / ".local"
        self.main = self.local / "mission"
        self.scenarios = self.local / "escenarios"
        self.backups = self.local / "respaldos"
        self.enterContext(patch.object(cli, "ROOT", Path(tmp.name)))
        self.server = self.enterContext(patch.object(cli, "serve"))
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(redirect_stderr(StringIO()))

    def seed(self, directory):
        with cli.exclusive(directory), closing(Mission(Archive(directory))) as mission:
            mission.store.set_account("turno", "operador", "digest-de-prueba")
            mission.action("turno", "operador", "HEATER_FAULT", mission.store.read()["rev"])
            return mission.store.read()

    @staticmethod
    def files(directory):
        return {item.name: item.read_bytes() for item in directory.iterdir() if item.is_file()}

    def test_distinct_scenarios_use_their_own_accounts_and_keys(self):
        self.seed(self.main)
        original = self.files(self.main)
        password = secrets.token_hex(24)
        with patch.object(cli, "getpass", return_value=password):
            cli.main(["--escenario", "Turno_1", "--cuenta", "julia", "operador"])
        self.server.assert_not_called()
        other = self.scenarios / "Turno_1"
        with closing(Archive(other)) as archive:
            self.assertIsNone(archive.account("turno"))
            role, digest = archive.account("julia")
            self.assertEqual(role, "operador")
            self.assertTrue(cli.PASSWORD.verify(digest, password))
            self.assertIsNone(archive.read()["alarm"])
            self.assertNotEqual(archive.key, original["integrity.key"])
        with patch.object(cli, "make_app", wraps=cli.make_app) as factory:
            cli.main(["--escenario", "Turno_1"])
            self.assertEqual(factory.call_args.kwargs["scenario"], "Turno_1")
            self.assertEqual(self.files(self.main), original)
            cli.main([])
            self.assertEqual(factory.call_args.kwargs["scenario"], "principal")
        self.assertEqual(self.server.call_count, 2)
        self.assertTrue(
            all(call.kwargs["host"] == "127.0.0.1" for call in self.server.call_args_list)
        )

    def test_backup_and_recovery_preserve_originals_and_alarm(self):
        for source, options, name in (
            (self.main, [], "base-01"),
            (self.scenarios / "sector", ["--escenario", "sector"], "base-02"),
        ):
            with self.subTest(name=name):
                state = self.seed(source)
                original = self.files(source)
                cli.main([*options, "--respaldo", name])
                backup = self.backups / name
                saved = self.files(backup)
                self.assertEqual(saved, original)
                dest = name + "-rec"
                cli.main(["--recuperar", name, "--escenario", dest])
                cli.main(["--escenario", dest, "--verificar"])
                recovered = self.scenarios / dest
                self.assertEqual(self.files(recovered), original)
                with closing(Archive(recovered)) as archive:
                    self.assertEqual(archive.read(), state)
                    self.assertEqual(archive.account("turno"), ("operador", "digest-de-prueba"))
                self.assertEqual(self.files(backup), saved)
                self.assertEqual(self.files(source), original)
        self.server.assert_not_called()

    def test_no_overwrite_even_for_empty_target(self):
        self.seed(self.main)
        cli.main(["--respaldo", "anterior"])
        backup = self.files(self.backups / "anterior")
        target = self.scenarios / "ocupado"
        target.mkdir(parents=True)
        for args in (
            ["--respaldo", "anterior"],
            ["--recuperar", "anterior"],
            ["--recuperar", "anterior", "--escenario", "ocupado"],
        ):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                cli.main(args)
        self.assertEqual(self.files(self.backups / "anterior"), backup)
        self.assertEqual(list(target.iterdir()), [])
        self.server.assert_not_called()

    def test_source_must_exist_and_be_stopped(self):
        for args in (
            ["--verificar"],
            ["--respaldo", "copia"],
            ["--recuperar", "inexistente", "--escenario", "nuevo"],
        ):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                cli.main(args)
        self.assertFalse(self.local.exists())
        self.seed(self.main)
        with cli.exclusive(self.main):
            with self.assertRaisesRegex(SystemExit, "proceso"):
                cli.main(["--respaldo", "copia"])
        self.assertFalse(self.backups.exists())
        self.server.assert_not_called()

    def test_invalid_names_options_and_drive_are_rejected_before_creation(self):
        for value in (
            "",
            ".hidden",
            "..",
            "../abc",
            r"G:\otro",
            "COM1",
            "nul",
            "LPT0",
            "x:y",
            "con.",
            "taller 1",
            "A" * 33,
        ):
            for flag in ("--respaldo", "--escenario", "--recuperar", "--exportar"):
                with self.subTest(flag=flag, value=value), self.assertRaises(SystemExit) as exc:
                    cli.main([flag, value])
                self.assertEqual(exc.exception.code, 2)
        for args in (
            ["--escenario", "PRINCIPAL"],
            ["--verificar", "--respaldo", "otro"],
            ["--cuenta", "turno", "observador"],
        ):
            with self.assertRaises(SystemExit):
                cli.main(args)
        with patch.object(cli, "ROOT", Path(r"\\servidor\recurso\invalido")):
            with self.assertRaisesRegex(SystemExit, "unidad del proyecto"):
                cli.main(["--verificar"])
        self.assertFalse(self.local.exists())
        self.server.assert_not_called()

    def test_corrupt_source_or_incomplete_staged_copy_never_published(self):
        self.seed(self.main)
        original = self.files(self.main)
        copyfile = shutil.copyfile

        def damage_copy(source, destination):
            copyfile(source, destination)
            if source.name == "integrity.key":
                destination.write_bytes(b"copia incompleta")

        with patch.object(cli.shutil, "copyfile", side_effect=damage_copy):
            with self.assertRaises(IntegrityFault):
                cli.main(["--respaldo", "fallido"])
        self.assertEqual(list(self.backups.iterdir()), [])
        cli.main(["--respaldo", "prueba"])
        damaged = self.backups / "prueba"
        with closing(Archive(damaged)) as archive, archive.db:
            archive.db.execute("DELETE FROM accounts")
        with self.assertRaises(IntegrityFault):
            cli.main(["--recuperar", "prueba", "--escenario", "recuperado"])
        self.assertFalse(self.scenarios.exists())
        self.assertEqual(self.files(self.main), original)
        self.server.assert_not_called()

    def test_modular_cli_and_stopped_export_keep_primary_and_source_intact(self):
        self.seed(self.main)
        original = self.files(self.main)
        args = ["--escenario", "etapa2"]
        with (
            patch("builtins.input", return_value="turno"),
            patch.object(cli, "getpass", return_value=secrets.token_hex(20)),
        ):
            cli.main(["--modular", *args])
        self.server.assert_called_once()
        self.assertEqual(self.server.call_args.kwargs["host"], "127.0.0.1")
        scenario = self.scenarios / "etapa2"
        with closing(Archive(scenario)) as archive:
            run = archive.read()["tm"]["trace"]["run_id"]
        snapshot = self.files(scenario)
        export = [*args, "--exportar", "ejercicio"]
        with cli.exclusive(scenario), self.assertRaisesRegex(SystemExit, "proceso"):
            cli.main(export)
        cli.main(export)
        output = self.local / "exportaciones" / "ejercicio"
        events = [
            json.loads(line)
            for line in (output / "eventos.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual([e["run_id"] for e in events if e["kind"] == "SEGMENTO"], [run])
        with self.assertRaises(FileExistsError):
            cli.main(export)
        cli.main([*args, "--verificar"])
        self.assertEqual(self.files(scenario), snapshot)
        self.assertEqual(self.files(self.main), original)
        self.assertEqual(self.server.call_count, 1)

    def test_modular_requires_scenario_and_export_requires_existing_mission(self):
        for args in (
            ["--modular"],
            ["--modular", "--escenario", "principal"],
            ["--modular", "--escenario", "a", "--exportar", "b"],
            ["--modular", "--escenario", "a", "--verificar"],
            ["--exportar", "copia"],
        ):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                cli.main(args)
        self.assertFalse(self.local.exists())
        self.server.assert_not_called()
