import os
import tempfile
import unittest

import bot_core
from futbol_db import DB


class CruceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DB(os.path.join(self.tmp.name, "test.db"))
        for n, fecha, shots in [(1, "2026-11-29", 3), (2, "2026-11-22", 1)]:
            fid = -n
            self.db.guardar_partido({
                "fixture_id": fid, "liga_id": 128, "temporada": 2026,
                "fecha": fecha, "local": "River Plate", "visitante": "Instituto",
                "goles_local": 0, "goles_visitante": 1, "estado": "FT"})
            self.db.guardar_stats([
                (fid, -11, "Jugador Prueba", -22, "River Plate", "F",
                 90, shots, 0, 0, 0, 1, 0, 0, 0, None),
                (fid, -12, "Otro Jugador", -22, "River Plate", "F",
                 90, 9, 0, 0, 0, 0, 1, 0, 0, None),
                (fid, -13, "Jugador Instituto", -23, "Instituto", "F",
                 90, 0, 0, 0, 0, 0, 0, 0, 0, None),
            ])
            self.db.marcar_procesado(fid)
        self.db.guardar_cobertura([
            (-1, -11, "remates"), (-2, -11, "remates"),
            (-2, -12, "remates"),
        ])

    def tearDown(self):
        self.db.cerrar()
        self.tmp.cleanup()

    def test_cruce_con_cobertura_incompleta(self):
        msg = bot_core.responder(
            self.db, 5, "/cruce remates 3 Jugador Prueba | Instituto 10")
        self.assertIn("Cruce: Jugador Prueba vs. Instituto", msg)
        self.assertIn("3+: 1/2 (50% observado)", msg)
        self.assertIn("Cobertura de jugadores rivales: 3/4 (75%)", msg)
        self.assertIn("Cobertura incompleta", msg)
        self.assertIn("no es un pronóstico", msg)

    def test_cruce_con_vs_sin_barra(self):
        msg = bot_core.responder(
            self.db, 5, "/cruce remates 3 Jugador Prueba vs Instituto 10")
        self.assertIn("Cruce: Jugador Prueba vs. Instituto", msg)
        self.assertIn("3+: 1/2 (50% observado)", msg)

    def test_cruce_con_vs_mayusculas(self):
        msg = bot_core.responder(
            self.db, 5, "/cruce remates 3 Jugador Prueba VS Instituto 10")
        self.assertIn("Cruce: Jugador Prueba vs. Instituto", msg)

    def test_sin_separador(self):
        self.assertIn("Separá jugador y rival", bot_core.responder(
            self.db, 5, "/cruce remates 3 Jugador Prueba Instituto 10"))

    def test_arco_no_disponible(self):
        self.assertIn("otra comparación", bot_core.responder(
            self.db, 5, "/cruce arco 2 Jugador Prueba | Instituto 10"))

    def test_sin_equipo_rival(self):
        self.assertIn("Falta el nombre del rival", bot_core.responder(
            self.db, 5, "/cruce remates 3 Jugador Prueba |"))


if __name__ == "__main__":
    unittest.main()
