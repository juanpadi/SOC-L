"""Pruebas con los dos hijos reales y una misión descartable en la unidad del proyecto."""

import hashlib
import hmac
import os
import secrets
import unittest
from contextlib import closing
from multiprocessing import active_children
from pathlib import Path
from unittest.mock import patch

from socl.archive import Archive
from socl.ipc import MAX_FRAME, SegmentFault, pack, unpack
from socl.mission import Mission, Rejected
from socl.paquete import encode_tm
from socl.ubicacion import en_unidad_local
from socl.web import PASSWORD, make_app
from tests.temporales import TemporaryDirectory
from tests.test_referencia import REFERENCE, TMP, checkpoints


class ProtocolTests(unittest.TestCase):
    def test_key_direction_session_step_and_canonical_encoding(self):
        key = secrets.token_bytes(32)
        run = secrets.token_hex(16)
        packet = pack(key, run, "state", 5, {"temp": 23})
        self.assertEqual(unpack(key, run, "state", 5, packet), {"temp": 23})
        for frame in (
            pack(secrets.token_bytes(32), run, "state", 5, {}),
            pack(key, run, "packet", 5, {}),
            pack(key, "otro", "state", 5, {}),
            pack(key, run, "state", 4, {}),
            pack(key, run, "state", 6, {}),
            packet[:-1] + b"!",
            packet[:-1],
            b"",
            b"0" * (MAX_FRAME + 1),
        ):
            with self.assertRaises(SegmentFault):
                unpack(key, run, "state", 5, frame)
        for payload in ('{"x":1,"x":1}', "NaN", "[] ", "1e500"):
            body = f'["socl.ipc.v1","{run}","state",5,{payload}]'.encode()
            with self.assertRaises(SegmentFault):
                unpack(key, run, "state", 5, hmac.digest(key, body, "sha256") + body)
        with self.assertRaises(SegmentFault):
            pack(key, run, "state", 6, "z" * MAX_FRAME)


class SegmentTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(en_unidad_local(TMP))
        TMP.mkdir(parents=True, exist_ok=True)
        self.folder = Path(self.enterContext(TemporaryDirectory(dir=TMP)))

    def open(self):
        return Mission(Archive(self.folder), modular=True)

    def test_processes_reference_packet_trace_and_clean_shutdown(self):
        with closing(self.open()) as mission:
            workers = mission.segment.workers
            ids = {worker.pid for worker in workers.values()}
            self.assertEqual(len(ids | {os.getpid()}), 3)
            self.assertEqual(set(workers), {"nandu", "enlace"})
            self.assertTrue(all(w.is_alive() for w in workers.values()))
            self.assertEqual(list(checkpoints(mission)), REFERENCE)
            rows = mission.store.rows("tm", 1000)[::-1]
            step = 0
            for row in rows:
                trace = row.pop("trace")
                self.assertEqual(trace["run_id"], mission.run_id)
                self.assertGreater(trace["step"], step)
                step = trace["step"]
                self.assertEqual(trace["packet_sha256"], hashlib.sha256(encode_tm(row)).hexdigest())
            self.assertGreater(step, 180)  # El modelo sigue avanzando sin contacto.
            events = mission.store.rows("events", 100)
            self.assertEqual({e["run_id"] for e in events}, {mission.run_id})
            confirmed = [e for e in reversed(events) if e["kind"] == "TC VERIFICADO"]
            self.assertEqual([e["tm_seq"] for e in confirmed], [63, 94])
            self.assertEqual(len({e["tc_id"] for e in confirmed}), 2)
            for event in confirmed:
                self.assertEqual(event["run_id"], mission.run_id)
                self.assertTrue(
                    any(
                        e.get("tc_id") == event["tc_id"] and e["kind"] == "TC ACEPTADO"
                        for e in events
                    )
                )
            mission.store.verify()
        self.assertFalse(ids & {child.pid for child in active_children()})

    def test_bad_link_response_rolls_back_whole_step_and_new_run_recovers(self):
        with closing(self.open()) as mission:
            run = mission.run_id
            rev = mission.action("op", "operador", "X60", 0)
            before = mission.store.read()
            channel = mission.segment.channels["enlace"]
            read = channel.read

            def stale(*args):
                packet = read(*args)
                if mission.segment.step == 38:
                    # Paquete válido con un contador anterior y su CRC correcto.
                    return encode_tm({k: v for k, v in before["tm"].items() if k != "trace"}).hex()
                return packet

            with patch.object(channel, "read", side_effect=stale), self.assertRaises(SegmentFault):
                mission.action("op", "operador", "STEP60", rev)
            after = mission.store.read()
            self.assertTrue(mission.fault)
            for field in ("t", "rev", "wh", "temp", "tm", "alarm"):
                self.assertEqual(after[field], before[field])
            self.assertEqual(after["rate"], 0)
            self.assertEqual(after["heads"]["events"][0], before["heads"]["events"][0] + 1)
            self.assertEqual(mission.store.rows("events", 1)[0]["kind"], "FALLO IPC")
            with self.assertRaises(Rejected):
                mission.action("op", "operador", "SAFE", rev)
            mission.store.verify()
        with closing(self.open()) as mission:
            self.assertNotEqual(run, mission.run_id)
            self.assertEqual(mission.store.read()["tm"], before["tm"])
            mission.action("op", "operador", "STEP60", rev + 1)
            self.assertEqual(mission.store.read()["tm"]["trace"]["run_id"], mission.run_id)

    def test_link_exit_http_error_and_read_only_history(self):
        with closing(self.open()) as mission:
            password = secrets.token_hex(16)
            mission.store.set_account("turno", "operador", PASSWORD.hash(password))
            client = make_app(mission).test_client()
            base = "http://127.0.0.1:8765"
            headers = {"Origin": base}
            login = client.post(
                "/api/login",
                base_url=base,
                headers=headers,
                json={"name": "turno", "password": password},
            )
            self.assertEqual(login.status_code, 200)
            user = client.get("/api/state", base_url=base).json["user"]
            worker = mission.segment.workers["enlace"]
            worker.terminate()
            worker.join(3)
            response = client.post(
                "/api/action",
                base_url=base,
                headers={**headers, "X-CSRF": user["csrf"]},
                json={"code": "SAFE", "rev": 0},
            )
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json["error"], mission.fault)
            self.assertEqual(client.get("/api/history", base_url=base).json["rows"][-1]["seq"], 31)
            self.assertFalse(mission.store.read()["safe"])
            mission.store.verify()

    def test_clock_detects_simulator_exit_even_while_paused(self):
        with closing(self.open()) as mission:
            worker = mission.segment.workers["nandu"]
            worker.terminate()
            worker.join(3)
            mission.start()
            mission.thread.join(4)
            self.assertFalse(mission.thread.is_alive())
            self.assertIn("nandu", mission.fault)
            self.assertEqual(mission.store.read()["rate"], 0)
            self.assertEqual(mission.store.rows("events", 1)[0]["severity"], "critical")

    def test_timeout_and_no_implicit_fallback(self):
        with closing(self.open()) as mission:
            channel = mission.segment.channels["nandu"]
            with (
                patch.object(channel.pipe, "poll", return_value=False),
                self.assertRaisesRegex(SegmentFault, "agotado"),
            ):
                mission.action("op", "operador", "HEATER_FAULT", 0)
            self.assertEqual(mission.store.read()["tm"]["mode"], "NOMINAL")
            self.assertIsNone(mission.store.read()["alarm"])
            self.assertTrue(mission.fault)
            mission.store.verify()

    def test_uncommanded_heater_change_during_gap_rolls_back_jump(self):
        with closing(self.open()) as mission:
            for rev in range(5):
                mission.action("op", "operador", "STEP60", rev)
            before = mission.store.read()
            self.assertIsNone(before["link"])
            channel = mission.segment.channels["nandu"]
            read = channel.read

            def changed_state(*args):
                return dict(read(*args), heater=True)

            with (
                patch.object(channel, "read", side_effect=changed_state),
                self.assertRaises(SegmentFault),
            ):
                mission.action("op", "operador", "NEXT_PASS", 5)
            after = mission.store.read()
            self.assertEqual(after["t"], before["t"])
            self.assertFalse(after["heater"])
            self.assertEqual(after["tm"], before["tm"])
            mission.store.verify()

    def test_failed_startup_leaves_no_orphan_or_partial_telemetry(self):
        before = {child.pid for child in active_children()}
        with patch("socl.segmento.Channel.read", side_effect=SegmentFault("Ensayo")):
            with self.assertRaises(SegmentFault):
                self.open()
        self.assertEqual({child.pid for child in active_children()}, before)
        with closing(Archive(self.folder)) as store:
            self.assertNotIn("t", store.read())
            self.assertFalse(store.rows("tm", 1))
        with closing(self.open()) as mission:
            self.assertEqual(mission.store.read()["tm"]["seq"], 31)
