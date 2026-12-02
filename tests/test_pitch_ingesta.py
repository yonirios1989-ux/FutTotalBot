import os
import tempfile
import unittest
from pathlib import Path

from futbol_db import DB
from pitch_ingesta import id_local, numero, metricas_grupos, normalizar_jugadores, ejecutar, catalogar_ligas


class PitchIngestaTests(unittest.TestCase):
    def test_no_confundir_ligas_de_distintos_paises(self):
        from pitch_ingesta import liga_local
        entradas = [
            {"id": "l_eng", "name": "Premier League", "country_code": "ENG"},
            {"id": "l_rus", "name": "Premier League", "country_code": "RUS"},
            {"id": "l_ita", "name": "Serie A", "country_code": "ITA"},
            {"id": "l_bra", "name": "Serie A", "country_code": "BRA"},
            {"id": "l_spa", "name": "La Liga", "country_code": "ESP"},
        ]
        ids = catalogar_ligas(entradas)
        self.assertEqual(liga_local({"league": {"id": "l_eng"}}, ids), 39)
        self.assertEqual(liga_local({"league": {"id": "l_ita"}}, ids), 135)
        self.assertEqual(liga_local({"league": {"id": "l_spa"}}, ids), 140)
        self.assertIsNone(liga_local({"league": {"id": "l_rus"}}, ids))
        self.assertIsNone(liga_local({"league": {"id": "l_bra"}}, ids))
        self.assertIsNone(liga_local({"league": {"name": "Premier League"}}, ids))

    def test_opaque_ids_stable_and_separate(self):
        self.assertEqual(id_local("m_demo", "m"), id_local("m_demo", "m"))
        self.assertLess(id_local("m_demo", "m"), 0)
        self.assertNotEqual(id_local("m_demo", "m"), id_local("p_demo", "p"))

    def test_stats_only_known_numeric_fields(self):
        grupos = [
            {"key": "top_stats", "stats": {
                "Minutes played": {"key": "minutesPlayed", "stat": {"type": "integer", "value": 85}},
                "Total shots": {"key": "totalShots", "stat": {"type": "integer", "value": 3}},
                "Saves": {"key": "saves", "stat": {"type": "integer", "value": 4}},
            }},
            {"key": "duels", "stats": {
                "Fouls committed": {"key": "fouls", "stat": {"type": "integer", "value": 2}},
                "Was fouled": {"key": "wasFouled", "stat": {"type": "integer", "value": 1}},
            }},
        ]
        x = metricas_grupos(grupos)
        self.assertEqual(x["minutos"], 85)
        self.assertEqual(x["remates"], 3)
        self.assertEqual(x["atajadas"], 4)
        self.assertEqual(x["faltas_cometidas"], 2)
        self.assertEqual(x["faltas_recibidas"], 1)
        self.assertIsNone(numero({"type": "boolean", "value": True}))

    def test_rows_and_db(self):
        grupos = [{"key": "top_stats", "stats": {
            "Minutes played": {"key": "minutesPlayed", "stat": {"type": "integer", "value": 90}},
            "Total shots": {"key": "shots", "stat": {"type": "integer", "value": 2}},
        }}]
        jugadores = [{"player": {"id": "p_test", "name": "Jugador Prueba"},
                     "team_id": "t_home", "stats": grupos}]
        mid = id_local("m_test", "m")
        filas = normalizar_jugadores(mid, jugadores, {"t_home": "Equipo Local"})
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0][7], 2)
        self.assertEqual(filas[0][8], 0)  # tiros al arco aún no validados
        with tempfile.TemporaryDirectory() as path:
            db = DB(os.path.join(path, "test.db"))
            try:
                db.guardar_partido(dict(fixture_id=mid, liga_id=39,
                                       temporada=2026, fecha="2026-12-01",
                                       local="Equipo Local", visitante="Visitante",
                                       goles_local=1, goles_visitante=0, estado="FT"))
                db.guardar_stats(filas)
                db.marcar_procesado(mid)
                self.assertEqual(db.estado()["jugadores"], 1)
                self.assertEqual(db.estado()["con_stats"], 1)
            finally:
                db.cerrar()

    def test_historical_offset_uses_older_dates(self):
        import datetime
        class Fechas:
            def __init__(self):
                self.dias = []
            def pedir(self, ruta):
                if ruta == "/leagues":
                    return {"leagues": [{"id": "l_eng", "name": "Premier League",
                                         "country_code": "ENG"}]}
                if ruta.startswith("/date/"):
                    self.dias.append(ruta.split("/")[2].split("?")[0])
                    return {"matches": []}
                raise AssertionError(ruta)
        with tempfile.TemporaryDirectory() as path:
            db = DB(os.path.join(path, "test.db"))
            try:
                cliente = Fechas()
                resultado = ejecutar(3, "todas", 20, cliente, db,
                                    datetime.date(2026, 12, 2), offset_dias=20)
                self.assertEqual(resultado, (0, 0))
                self.assertEqual(cliente.dias,
                                 ["2026-11-12", "2026-11-11", "2026-11-10"])
            finally:
                db.cerrar()

    def test_mocked_ingesta_and_repeat(self):
        class FakeClient:
            def pedir(self, ruta):
                if ruta == "/leagues":
                    return {"leagues": [{"id": "l_eng", "name": "Premier League", "country_code": "ENG"}]}
                if ruta.startswith("/date/"):
                    return {"matches": [{
                        "id": "m_one", "status": "finished",
                        "league": {"id": "l_eng", "name": "Premier League"},
                        "home_team": {"id": "t_h", "name": "Club Ejemplo"},
                        "away_team": {"id": "t_a", "name": "Club Ensayo"},
                        "score_home": 1, "score_away": 2,
                    }]}
                if ruta.endswith("/players"):
                    return [{"player": {"id": "p_1", "name": "Nombre"},
                             "team_id": "t_h", "stats": [
                         {"key": "top_stats", "stats": {
                            "Minutes played": {"key": "min", "stat": {"type": "integer", "value": 90}},
                            "Total shots": {"key": "shot", "stat": {"type": "integer", "value": 1}}
                         }}
                    ]}]
                raise RuntimeError("endpoint inesperado")
        with tempfile.TemporaryDirectory() as path:
            db = DB(os.path.join(path, "test.db"))
            try:
                date = __import__("datetime").date(2026, 12, 2)
                self.assertEqual(ejecutar(1, "en", 5, FakeClient(), db, date), (1, 0))
                self.assertEqual(ejecutar(1, "en", 5, FakeClient(), db, date), (0, 0))
                self.assertEqual(db.estado()["con_stats"], 1)
            finally:
                db.cerrar()


if __name__ == "__main__":
    unittest.main()
