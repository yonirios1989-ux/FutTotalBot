import os
import tempfile
import threading
import unittest
import urllib.request

import app
import bot_core
import futbol_api
import ingesta
from futbol_db import DB


class IntegracionTests(unittest.TestCase):
    def test_importaciones(self):
        self.assertTrue(callable(bot_core.responder))
        self.assertTrue(callable(futbol_api.parsear_stats))
        self.assertTrue(callable(ingesta.main))

    def test_base_datos_y_consulta(self):
        with tempfile.TemporaryDirectory() as folder:
            db = DB(os.path.join(folder, "test.db"))
            try:
                estado = db.estado()
                self.assertEqual(estado["partidos"], 0)
                self.assertIn("partidos en base", bot_core.responder(db, 1, "/estado"))
            finally:
                db.cerrar()

    def test_panel_http(self):
        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        runner = threading.Thread(target=server.serve_forever, daemon=True)
        runner.start()
        try:
            url = "http://127.0.0.1:{}".format(server.server_port)
            with urllib.request.urlopen(url + "/scout", timeout=5) as response:
                html = response.read().decode("utf-8")
                self.assertEqual(response.status, 200)
                self.assertIn("Scout Analyzer", html)
                self.assertIn("FutTotalBot", html)
            with urllib.request.urlopen(url + "/", timeout=5) as response:
                self.assertEqual(response.status, 200)
        finally:
            server.shutdown()
            server.server_close()
            runner.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
