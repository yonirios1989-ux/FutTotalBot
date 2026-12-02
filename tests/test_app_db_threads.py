import os
import tempfile
import threading
import unittest
from unittest.mock import patch

import app
import config
from futbol_db import DB


class AppDbThreadTests(unittest.TestCase):
    def test_no_comparte_conexion_de_sqlite_entre_hilos(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "futbol.db")
            db = DB(ruta)
            try:
                db.guardar_partido(dict(fixture_id=123, liga_id=39, temporada=2026,
                    fecha="2026-12-02", local="Local", visitante="Visita",
                    goles_local=1, goles_visitante=0, estado="FT"))
            finally:
                db.cerrar()
            problemas = []
            with patch.object(config, "DB_PATH", ruta), patch.object(config, "DB_URL", ""):
                def worker():
                    try:
                        conexion = app.obtener_db()
                        self.assertEqual(conexion.estado()["partidos"], 1)
                        conexion.cerrar()
                    except Exception as error:
                        problemas.append(error)
                hilo = threading.Thread(target=worker)
                hilo.start()
                hilo.join(timeout=5)
                self.assertFalse(hilo.is_alive())
            self.assertEqual(problemas, [])

    def test_telegram_estado_responde(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "futbol.db")
            db = DB(ruta)
            try:
                db.guardar_partido(dict(fixture_id=321, liga_id=39, temporada=2026,
                    fecha="2026-12-01", local="Equipo A", visitante="Equipo B",
                    goles_local=0, goles_visitante=0, estado="FT"))
            finally:
                db.cerrar()
            mensajes = []
            with patch.object(config, "DB_PATH", ruta), patch.object(config, "DB_URL", ""), \
                 patch.object(app, "enviar", side_effect=lambda chat, msg: mensajes.append(msg)):
                hilo = threading.Thread(target=app.procesar, args=({
                    "message": {"chat": {"id": 1234}, "text": "/estado"}
                },))
                hilo.start()
                hilo.join(timeout=5)
            self.assertEqual(len(mensajes), 1)
            self.assertIn("partidos en base", mensajes[0])
            self.assertNotIn("Se me complicó", mensajes[0])


if __name__ == "__main__":
    unittest.main()
