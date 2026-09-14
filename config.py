# -*- coding: utf-8 -*-
"""
Configuracion. En la nube todo viene por variables de entorno,
asi las claves nunca quedan escritas en el repositorio.

Variables que hay que cargar en el hosting:
    TELEGRAM_TOKEN    token de @BotFather              (bot)
    API_KEY           clave de API-Football            (solo ingesta)
    PUBLIC_URL        https://tu-app.koyeb.app         (bot, para el webhook)
    DB_URL            de donde bajar la base ya armada (bot)
    CHATS_PERMITIDOS  tu chat_id, separado por comas   (opcional)
"""

import os


def _env(nombre, defecto=""):
    return os.environ.get(nombre, defecto).strip()


TELEGRAM_TOKEN = _env("TELEGRAM_TOKEN")
API_KEY = _env("API_KEY")
PUBLIC_URL = _env("PUBLIC_URL").rstrip("/")

# URL de descarga de futbol.db (la arma GitHub Actions).
# Ejemplo: https://raw.githubusercontent.com/USUARIO/REPO/main/futbol.db
DB_URL = _env("DB_URL")

# Token de GitHub. Solo hace falta si el repositorio es privado.
GITHUB_TOKEN = _env("GITHUB_TOKEN")

# Clave para proteger el endpoint que dispara la ingesta a mano.
CLAVE_CRON = _env("CLAVE_CRON", "cambiame")

DB_PATH = _env("DB_PATH", "futbol.db")
PORT = int(_env("PORT", "8000"))

CHATS_PERMITIDOS = [
    int(x) for x in _env("CHATS_PERMITIDOS").replace(" ", "").split(",") if x
]

LIMITE_DIARIO = int(_env("LIMITE_DIARIO", "100"))
RESERVA = int(_env("RESERVA", "5"))
SEGUNDOS_ENTRE_LLAMADAS = float(_env("SEGUNDOS_ENTRE_LLAMADAS", "6.5"))

MINUTOS_MINIMOS = int(_env("MINUTOS_MINIMOS", "270"))
TOP_DEFAULT = int(_env("TOP_DEFAULT", "10"))

LIGAS = {
    128: {"alias": "ar", "nombre": "Liga Profesional (ARG)", "temporada": "calendario"},
     39: {"alias": "en", "nombre": "Premier League",         "temporada": "europea"},
    140: {"alias": "es", "nombre": "LaLiga",                 "temporada": "europea"},
    135: {"alias": "it", "nombre": "Serie A",                "temporada": "europea"},
     78: {"alias": "de", "nombre": "Bundesliga",             "temporada": "europea"},
     61: {"alias": "fr", "nombre": "Ligue 1",                "temporada": "europea"},
}
