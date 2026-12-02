"""El motor no inventa picks cuando faltan datos."""
import os
import tempfile
import unittest

from futbol_db import DB
from picks_engine import limite_inferior, obtener_partidos, seleccionar


class PicksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DB(os.path.join(self.tmp.name, "test.db"))
        # 10 partidos de jugador y adversario, con cobertura explícita.
        for n in range(1, 11):
            fixture = -n
            fecha = "2026-11-{:02d}".format(30 - n)
            self.db.guardar_partido({
                "fixture_id": fixture, "liga_id": 128,
                "temporada": 2026, "fecha": fecha,
                "local": "Equipo Sur", "visitante": "Equipo Norte",
                "goles_local": 1, "goles_visitante": 0, "estado": "FT"})
            self.db.guardar_stats([
                (fixture, -100, "Prueba Tirador", -10, "Equipo Sur", "F", 90,
                 3 if n <= 9 else 0, 0, 0, 0, 0, 0, 0, 0, None),
                (fixture, -101, "Rival Norte", -11, "Equipo Norte", "F", 90,
                 2, 0, 0, 0, 0, 0, 0, 0, None),
            ])
            self.db.guardar_cobertura([(fixture, -100, "remates"),
                                        (fixture, -101, "remates")])
            self.db.marcar_procesado(fixture)

    def tearDown(self):
        self.db.cerrar()
        self.tmp.cleanup()

    def partidos(self):
        return [{"liga_id": 128, "local": "Equipo Sur",
                 "visitante": "Equipo Norte", "nombre": "Equipo Sur vs. Equipo Norte",
                 "fecha": "2026-12-03", "hora_utc": "2026-12-03T15:00:00Z"}]

    def test_candidato_validado(self):
        candidatos, audit = seleccionar(self.db, self.partidos(), "2026-12-02")
        self.assertGreater(audit["evaluados"], 0)
        self.assertTrue(candidatos)
        nuestro = [p for p in candidatos if p["jugador"] == "Prueba Tirador"]
        self.assertTrue(nuestro)
        self.assertEqual(nuestro[0]["muestra"], 10)
        self.assertEqual(nuestro[0]["cumplidos"], 9)
        self.assertGreaterEqual(nuestro[0]["cobertura_rival"], 70)

    def test_rechaza_rival_sin_cobertura(self):
        self.db.con.execute("DELETE FROM cobertura_stats WHERE jugador_id=-100")
        self.db.con.commit()
        candidatos, _ = seleccionar(self.db, self.partidos(), "2026-12-02")
        self.assertFalse(any(p["jugador"] == "Prueba Tirador" for p in candidatos))

    def test_rechaza_jugador_muestra_corta(self):
        self.db.con.execute("DELETE FROM cobertura_stats WHERE jugador_id=-100 AND fixture_id<-4")
        self.db.con.commit()
        candidatos, _ = seleccionar(self.db, self.partidos(), "2026-12-02")
        self.assertFalse(any(p["jugador"] == "Prueba Tirador" for p in candidatos))

    def test_limite_inferior_no_es_tasa_bruta(self):
        self.assertLess(limite_inferior(8, 10), .8)
        self.assertEqual(limite_inferior(0, 0), 0)

    def test_solo_partidos_proximos_y_ligas_conocidas(self):
        class FakeCliente:
            def pedir(self, ruta):
                if ruta == "/leagues":
                    return {"leagues": [{"id": "l_arg", "name": "Liga Profesional",
                                         "country_code": "ARG"}]}
                if "status=upcoming" in ruta:
                    return {"matches": [{"id": "m_123456", "status": "not_started",
                        "league": {"id": "l_arg"},
                        "home_team": {"name": "Equipo Sur", "id": "t_foo"},
                        "away_team": {"name": "Equipo Norte", "id": "t_bar"},
                        "time_utc": "2026-12-03T15:00:00Z"}]}
                raise AssertionError(ruta)
        res = obtener_partidos(FakeCliente(), "2026-12-02", dias=1)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["nombre"], "Equipo Sur vs. Equipo Norte")


if __name__ == "__main__":
    unittest.main()
