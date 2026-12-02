import os
import tempfile
import unittest
from unittest.mock import patch

import bot_core
import config
from futbol_db import DB


class RankingBasePequenaTests(unittest.TestCase):
    def test_remates_con_un_partido_y_advertencia(self):
        with tempfile.TemporaryDirectory() as folder:
            db = DB(os.path.join(folder, "prueba.db"))
            try:
                db.guardar_partido({
                    "fixture_id": -123, "liga_id": 39, "temporada": 2026,
                    "fecha": "2026-12-01", "local": "Equipo A",
                    "visitante": "Equipo B", "goles_local": 1,
                    "goles_visitante": 0, "estado": "FT"
                })
                db.guardar_stats([
                    (-123, -999, "Futbolista Prueba", -10, "Equipo A",
                     "F", 90, 3, 0, 0, 0, 1, 0, 0, 0, None),
                ])
                db.marcar_procesado(-123)
                with patch.object(config, "MINUTOS_MINIMOS", 45):
                    respuesta = bot_core.responder(db, 1, "/remates")
                self.assertIn("Futbolista Prueba", respuesta)
                self.assertIn("3", respuesta)
                self.assertIn("Muestra reducida", respuesta)
                self.assertIn("PJ", respuesta)
            finally:
                db.cerrar()

    def test_minimo_mayor_informa_umbral_real(self):
        with tempfile.TemporaryDirectory() as folder:
            db = DB(os.path.join(folder, "prueba.db"))
            try:
                with patch.object(config, "MINUTOS_MINIMOS", 270):
                    respuesta = bot_core.responder(db, 1, "/remates")
                self.assertIn("270 minutos", respuesta)
                self.assertNotIn("Todavía no corrió la ingesta", respuesta)
            finally:
                db.cerrar()


if __name__ == "__main__":
    unittest.main()
