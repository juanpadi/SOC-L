import http.client
import queue
import socket
import threading
import unittest
from contextlib import closing

from flask import Flask

from socl.avanzado.__main__ import serve_http


class Servicio(unittest.TestCase):
    def test_cierre_con_conexion_persistente_y_reintento(self):
        app = Flask("local")
        app.add_url_rule("/", "salud", lambda: "listo")
        for _ in range(3):
            started = queue.Queue()
            done = threading.Event()
            errors = []

            def run(done=done, started=started, errors=errors):
                try:
                    serve_http(app, "127.0.0.1", 0, done, lambda: False, started.put)
                except Exception as exc:
                    errors.append(exc)

            thread = threading.Thread(target=run, daemon=True)
            thread.start()
            try:
                port = int(started.get(timeout=5))
                with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=3)) as c:
                    c.request("GET", "/")
                    self.assertEqual(c.getresponse().read(), b"listo")
                    with self.assertRaises(OSError):
                        serve_http(
                            app, "127.0.0.1", port, threading.Event(), lambda: True, lambda _: None
                        )
                    done.set()
                    thread.join(3)
                    self.assertFalse(thread.is_alive())
                    self.assertEqual(errors, [])
            finally:
                done.set()
                thread.join(4)
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
