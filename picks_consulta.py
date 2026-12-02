"""Consultar informe diario ya generado sin consumir la API desde Render."""
import datetime as dt
import html
import json
import urllib.error
import urllib.request

import config
from picks_engine import mensaje


def obtener_informe():
    if not config.DB_URL or not config.DB_URL.startswith("https://"):
        return None, "No está configurada una URL HTTPS de la base."
    url = config.DB_URL.rsplit("/", 1)[0] + "/picks.json"
    try:
        req = urllib.request.Request(url, headers={
            "Cache-Control": "no-cache", "User-Agent": "FutTotalBot"})
        if config.GITHUB_TOKEN:
            req.add_header("Authorization", "Bearer " + config.GITHUB_TOKEN)
            req.add_header("Accept", "application/vnd.github.raw")
        with urllib.request.urlopen(req, timeout=20) as res:
            contenido = res.read(256000)
        info = json.loads(contenido)
        if not isinstance(info, dict) or not isinstance(info.get("candidatos"), list):
            raise ValueError("Informe sin candidatos")
        fecha = dt.date.fromisoformat(info["fecha_utc"])
        hoy = dt.datetime.now(dt.timezone.utc).date()
        if not (dt.timedelta(days=0) <= hoy - fecha <= dt.timedelta(days=1)):
            return None, "El análisis disponible está vencido; no se muestran picks antiguos."
        return info, None
    except (urllib.error.URLError, ValueError, KeyError, TypeError, OSError) as e:
        return None, "Todavía no hay informe diario verificado. " + type(e).__name__


def responder_picks():
    informe, error = obtener_informe()
    if error:
        return ("<b>Selección automática</b>\n"
                + html.escape(error) +
                "\nLa generación diaria se realiza en GitHub Actions.")
    return html.escape(mensaje(informe))
