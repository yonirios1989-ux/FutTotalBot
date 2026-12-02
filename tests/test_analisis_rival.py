import os
import tempfile
import unittest

import bot_core
from futbol_db import DB


class RivalTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = DB(os.path.join(self.temp.name, "db.sqlite"))
        for n, fecha, valores in [(1, "2026-12-01", (3, 5)),
                                  (2, "2026-11-25", (0, 4))]:
            fid = -n
            self.db.guardar_partido({
                "fixture_id": fid, "liga_id": 128, "temporada": 2026,
                "fecha": fecha, "local": "Instituto",
                "visitante": "Rival Ejemplo",
                "goles_local": 1, "goles_visitante": 2, "estado": "FT"})
            self.db.guardar_stats([
                (fid, -1, "Jugador Instituto", -10, "Instituto", "F",
                 90, 2, 0, 0, 0, 1, 0, 0, 0, None),
                (fid, -2, "Rival Uno", -20, "Rival Ejemplo", "F",
                 90, valores[0], 0, 0, 0, 0, 1, 0, 0, None),
                (fid, -3, "Rival Dos", -20, "Rival Ejemplo", "F",
                 90, valores[1], 0, 0, 0, 0, 1, 0, 0, None),
            ])
            self.db.marcar_procesado(fid)
        self.db.guardar_cobertura([
            (-1, -2, "remates"),  # -3 sin cobertura: no sumar 5
            (-2, -2, "remates"), (-2, -3, "remates"),
        ])

    def tearDown(self):
        self.db.cerrar()
        self.temp.cleanup()

    def test_no_inventa_total_en_cobertura_parcial(self):
        equipo, partidos = self.db.rivales_concedidos("Instituto", "remates", 5)
        self.assertEqual(equipo["nombre"], "Instituto")
        self.assertEqual([p["valor"] for p in partidos], [3, 4])
        self.assertEqual([(p["cubiertos"], p["participantes"])
                          for p in partidos], [(1, 2), (2, 2)])

    def test_comando_rival_indica_coverage_y_promedio(self):
        msg = bot_core.responder(self.db, 22, "/rival remates Instituto 5")
        self.assertIn("Instituto", msg)
        self.assertIn("3</b> · datos de 1/2", msg)
        self.assertIn("4</b> · datos de 2/2", msg)
        self.assertIn("Media registrada: <b>3.50</b>", msg)
        self.assertIn("Cobertura parcial", msg)
        self.assertIn("NO totales definitivos", msg)

    def test_faltas_recibidas_usa_clave_interna(self):
        self.db.guardar_cobertura([
            (-1, -2, "faltas_recibidas"),
            (-1, -3, "faltas_recibidas"),
        ])
        equipo, partidos = self.db.rivales_concedidos("Instituto", "faltas", 5)
        self.assertEqual(equipo["nombre"], "Instituto")
        self.assertEqual(len(partidos), 1)
        self.assertEqual(partidos[0]["valor"], 0)
        self.assertEqual(partidos[0]["cubiertos"], 2)
        respuesta = bot_core.responder(self.db, 22, "/rival faltas Instituto 5")
        self.assertIn("faltas recibidas", respuesta)
        self.assertIn("datos de 2/2 jugadores", respuesta)

    def test_faltas_cometidas_usa_clave_interna(self):
        self.db.guardar_cobertura([
            (-1, -2, "faltas_cometidas"),
            (-1, -3, "faltas_cometidas"),
        ])
        equipo, partidos = self.db.rivales_concedidos("Instituto", "cometidas", 5)
        self.assertEqual(equipo["nombre"], "Instituto")
        self.assertEqual(len(partidos), 1)
        self.assertEqual(partidos[0]["valor"], 2)
        respuesta = bot_core.responder(self.db, 22, "/rival cometidas Instituto 5")
        self.assertIn("faltas cometidas", respuesta)

    def test_arco_rechazado(self):
        self.assertIn("tiros al arco aún no tienen cobertura",
                      bot_core.responder(self.db, 22,
                                         "/rival arco Instituto 5"))

    def test_sin_equipo(self):
        self.assertIn("No encontré", bot_core.responder(
            self.db, 22, "/rival remates EquipoInexistente 5"))


if __name__ == "__main__":
    unittest.main()
