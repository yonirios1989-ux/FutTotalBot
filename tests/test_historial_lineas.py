"""Validación end-to-end de historiales con cobertura estadística por partido."""
import os
import tempfile
import unittest

from futbol_db import DB
import bot_core


class HistorialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DB(os.path.join(self.tmp.name, "stats.db"))
        for n, fecha, valor in [(1, "2026-11-30", 3),
                               (2, "2026-11-29", 0),
                               (3, "2026-11-28", 6)]:
            self.db.guardar_partido(dict(fixture_id=-n, liga_id=39,
                temporada=2026, fecha=fecha, local="Club Uno", visitante="Club Dos",
                goles_local=1, goles_visitante=0, estado="FT"))
            self.db.guardar_stats([(-n, -55, "Jugador Test", -8,
                "Club Uno", "F", 90, valor, 0, 0, 0, 1, 0, 0, 0, None)])
            self.db.marcar_procesado(-n)
        # 2 partidos con remates conocidos, incluyendo un cero real.
        # El tercer partido tiene 6 en la columna pero cobertura desconocida.
        self.db.guardar_cobertura([(-1, -55, "remates"),
                                   (-2, -55, "remates"),
                                   (-1, -55, "faltas_recibidas")])

    def tearDown(self):
        self.db.cerrar()
        self.tmp.cleanup()

    def test_historial_no_inventa_ausencias(self):
        respuesta = bot_core.responder(
            self.db, 123, "/historial remates Jugador Test 10")
        self.assertIn("Últimos 2 partidos", respuesta)
        self.assertIn("1+: <b>1/2</b> (50%)", respuesta)
        self.assertIn("3+: <b>1/2</b> (50%)", respuesta)
        self.assertNotIn("2026-11-28", respuesta)
        self.assertIn("Muestra muy pequeña", respuesta)
        self.assertIn("vs. Club Dos: <b>3</b> (90 min)", respuesta)
        self.assertNotIn("<pre>", respuesta)

    def test_linea_es_mayor_o_igual(self):
        respuesta = bot_core.responder(
            self.db, 123, "/linea remates 3 Jugador Test 5")
        self.assertIn("Línea 3+", respuesta)
        self.assertIn("1/2 (50%)", respuesta)

    def test_seleccion_de_metrica_y_sin_cobertura(self):
        respuesta = bot_core.responder(
            self.db, 123, "/historial atajadas Jugador Test 5")
        self.assertIn("Sin partidos con esta métrica verificada", respuesta)
        self.assertIn("no se contabilizan como cero", respuesta)

    def test_cero_con_cobertura_es_fallo_de_linea(self):
        jugador, filas = self.db.partidos_jugador("Jugador Test", "remates", 10)
        self.assertEqual([f["valor"] for f in filas], [3, 0])
        self.assertEqual(jugador["nombre"], "Jugador Test")

    def test_arco_no_disponible(self):
        respuesta = bot_core.responder(
            self.db, 123, "/historial arco Jugador Test 5")
        self.assertIn("Métrica no disponible", respuesta)


if __name__ == "__main__":
    unittest.main()
