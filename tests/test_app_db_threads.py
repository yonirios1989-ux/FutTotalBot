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

    def test_descarga_sqlite_autentica_y_salto_de_linea(self):
        import io
        import sqlite3
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "futbol.db")
            fuente = os.path.join(carpeta, "origen.db")
            db = DB(fuente)
            try:
                db.guardar_partido(dict(fixture_id=123, liga_id=39, temporada=2026,
                    fecha="2026-12-01", local="Local", visitante="Visita",
                    goles_local=1, goles_visitante=0, estado="FT"))
                db.guardar_stats([(123, 321, "Jugador", 10, "Local", "F", 90,
                    1, 0, 0, 0, 0, 1, 0, 0, None)])
                db.marcar_procesado(123)
            finally:
                db.cerrar()
            with open(fuente, "rb") as archivo:
                contenido = archivo.read()
            self.assertTrue(contenido.startswith(b"SQLite format 3\x00"))
            with patch.object(config, "DB_PATH", ruta), \
                 patch.object(config, "DB_URL", "https://example.test/futbol.db"), \
                 patch("app.urllib.request.urlopen", return_value=io.BytesIO(contenido)):
                self.assertTrue(app.bajar_base(forzar=True))
                self.assertTrue(os.path.exists(ruta))
                self.assertTrue(app._info_base.startswith("\n<i>última sincronización completada"))
                con = sqlite3.connect(ruta)
                try:
                    self.assertEqual(con.execute("SELECT COUNT(*) FROM stats_jugador").fetchone()[0], 1)
                finally:
                    con.close()

    def test_actualizar_fuerza_descarga_y_responde_estado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "futbol.db")
            db = DB(ruta)
            db.guardar_partido(dict(fixture_id=123, liga_id=39, temporada=2026,
                fecha="2026-12-01", local="Club Local", visitante="Club Visita",
                goles_local=1, goles_visitante=1, estado="FT"))
            db.cerrar()
            mensajes = []
            llamadas = []
            with patch.object(config, "DB_PATH", ruta), \
                 patch.object(config, "DB_URL", ""), \
                 patch.object(app, "_bajada_en", 0.0), \
                 patch.object(app, "bajar_base", side_effect=lambda forzar=False: llamadas.append(forzar) or True), \
                 patch.object(app, "enviar", side_effect=lambda chat, msg: mensajes.append(msg)):
                app.procesar({"message": {"chat": {"id": 1234}, "text": "/actualizar"}})
            self.assertIn(True, llamadas)
            self.assertIn("partidos en base", mensajes[0])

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
