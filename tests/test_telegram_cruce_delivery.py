"""Pruebas de envío y respuesta real al comando /cruce."""
import os
import tempfile
import threading
import unittest
from unittest.mock import patch

import app
import config
from futbol_db import DB


class TelegramCruceDeliveryTests(unittest.TestCase):
    def test_cruce_responde_desde_thread_de_webhook(self):
        with tempfile.TemporaryDirectory() as folder:
            ruta = os.path.join(folder, "base.db")
            db = DB(ruta)
            try:
                db.guardar_partido(dict(fixture_id=-321, liga_id=128,
                    temporada=2026, fecha="2026-11-29",
                    local="River Plate", visitante="Instituto",
                    goles_local=2, goles_visitante=0, estado="FT"))
                db.guardar_stats([
                    (-321, -1, "Ángel Correa", -10, "River Plate", "F", 90,
                     8, 0, 0, 0, 1, 0, 0, 0, None),
                    (-321, -2, "Jugador rival", -20, "Instituto", "F", 90,
                     2, 0, 0, 0, 0, 0, 0, 0, None),
                ])
                db.guardar_cobertura([(-321, -1, "remates"),
                                     (-321, -2, "remates")])
                db.marcar_procesado(-321)
            finally:
                db.cerrar()
            mensajes = []
            with patch.object(config, "DB_PATH", ruta), \
                 patch.object(config, "DB_URL", ""), \
                 patch.object(app, "enviar", side_effect=lambda _, text: mensajes.append(text)):
                hilo = threading.Thread(target=app.procesar, args=({
                    "message": {"chat": {"id": 1234},
                                "text": "/cruce remates 3 Ángel Correa | Instituto 10"}
                },))
                hilo.start()
                hilo.join(timeout=5)
            self.assertFalse(hilo.is_alive())
            self.assertEqual(len(mensajes), 1)
            self.assertIn("Cruce: Ángel Correa vs. Instituto", mensajes[0])
            self.assertIn("8", mensajes[0])

    def test_html_fallido_intenta_texto_plano(self):
        llamadas = []
        def telegram(metodo, **params):
            llamadas.append((metodo, params))
            return {"ok": len(llamadas) == 2, "error": "Bad Request: can't parse entities"}
        with patch.object(app, "tg", side_effect=telegram):
            self.assertTrue(app.enviar(1234, "<b>Informe</b> de <i>cruce</i>"))
        self.assertEqual(len(llamadas), 2)
        self.assertEqual(llamadas[1][1]["text"], "Informe de cruce")
        self.assertNotIn("parse_mode", llamadas[1][1])


if __name__ == "__main__":
    unittest.main()
