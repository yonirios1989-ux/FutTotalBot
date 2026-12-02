import os
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from unittest.mock import patch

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

    def test_telegram_no_registra_sin_configuracion(self):
        with patch.object(app.config, "TELEGRAM_TOKEN", ""), patch.object(app.config, "PUBLIC_URL", ""):
            result = app.registrar_webhook()
            self.assertFalse(result["ok"])

    def test_panel_arranca_sin_token(self):
        class StopServer(Exception):
            pass

        class DummyServer:
            def __init__(self, *args, **kwargs):
                pass

            def serve_forever(self):
                raise StopServer()

        with patch.object(app.config, "TELEGRAM_TOKEN", ""), \
             patch.object(app.config, "PUBLIC_URL", ""), \
             patch.object(app.config, "DB_URL", ""), \
             patch.object(app, "ThreadingHTTPServer", DummyServer):
            with self.assertRaises(StopServer):
                app.main_webhook()

    def test_endpoint_privado_sin_clave(self):
        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        runner = threading.Thread(target=server.serve_forever, daemon=True)
        runner.start()
        try:
            with patch.object(app.config, "CLAVE_CRON", ""):
                url = "http://127.0.0.1:{}/refrescar?clave=".format(server.server_port)
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(url, timeout=5)
                self.assertEqual(error.exception.code, 403)
        finally:
            server.shutdown()
            server.server_close()
            runner.join(timeout=5)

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
