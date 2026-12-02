# -*- coding: utf-8 -*-
"""
Servicio web del bot.

Dos modos:
    python app.py             webhook  (para el hosting)
    python app.py --polling   polling  (para probar en Colab o en la PC)

El bot solo LEE. La base la arma GitHub Actions una vez por dia y este
servicio se la baja ya hecha, asi que responder consultas no consume
nada de la cuota de API-Football.
"""

import io
import os
import sys
import json
import time
import threading
import sqlite3
import tempfile
import urllib.parse
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config
import bot_core
from futbol_db import DB

TG = "https://api.telegram.org/bot{}/{}"
SEGUNDOS_CACHE = 120

_db_lock = threading.Lock()
_bajada_en = 0.0
_info_base = ""


# ---------------------------------------------------------------
# Telegram
# ---------------------------------------------------------------

def tg(metodo, **params):
    datos = urllib.parse.urlencode(
        {k: v for k, v in params.items() if v is not None}).encode()
    req = urllib.request.Request(TG.format(config.TELEGRAM_TOKEN, metodo),
                                 data=datos)
    try:
        with urllib.request.urlopen(req, timeout=70) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8")[:300]
        print("Telegram {}: {}".format(e.code, detalle))
        return {"ok": False, "error": detalle}


def enviar(chat_id, texto):
    """Avisar de fallos de entrega y recuperar mensajes con HTML inválido."""
    respuesta = tg("sendMessage", chat_id=chat_id, text=texto,
                   parse_mode="HTML", disable_web_page_preview="true")
    if respuesta.get("ok"):
        return True
    print("Fallo enviando respuesta HTML a chat:", chat_id,
          str(respuesta.get("error", ""))[:240])
    import re
    import html
    plano = html.unescape(re.sub(r"<[^>]+>", "", texto))
    segundo = tg("sendMessage", chat_id=chat_id, text=plano[:4000],
                 disable_web_page_preview="true")
    if not segundo.get("ok"):
        print("Fallo enviando respuesta alternativa a chat:", chat_id,
              str(segundo.get("error", ""))[:240])
    return bool(segundo.get("ok"))


# ---------------------------------------------------------------
# Base de datos: se baja ya armada
# ---------------------------------------------------------------

def bajar_base(forzar=False):
    """Descarga la SQLite validada sin compartir conexiones entre threads.

    Cada solicitud de Telegram abre su propia conexión. La descarga se escribe
    en un temporal y se reemplaza de forma atómica para que ningún lector
    encuentre un archivo incompleto.
    """
    global _bajada_en, _info_base
    with _db_lock:
        existe = os.path.exists(config.DB_PATH)
        fresca = (time.time() - _bajada_en) < SEGUNDOS_CACHE
        if existe and fresca and not forzar:
            return True

        if not config.DB_URL:
            return existe

        temp_path = None
        try:
            req = urllib.request.Request(
                config.DB_URL,
                headers={"Cache-Control": "no-cache", "User-Agent": "futbolbot"})
            if config.GITHUB_TOKEN:
                req.add_header("Authorization", "Bearer " + config.GITHUB_TOKEN)
                req.add_header("Accept", "application/vnd.github.raw")
            with urllib.request.urlopen(req, timeout=60) as response:
                contenido = response.read()
            if not contenido.startswith(b"SQLite format 3\x00"):
                raise ValueError("La URL no devolvió un archivo SQLite válido")
            carpeta = os.path.dirname(os.path.abspath(config.DB_PATH))
            with tempfile.NamedTemporaryFile(dir=carpeta, suffix=".db", delete=False) as tmp:
                temp_path = tmp.name
                tmp.write(contenido)
            con = sqlite3.connect(temp_path)
            try:
                if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("La base descargada no supera integrity_check")
                if con.execute("SELECT COUNT(*) FROM stats_jugador").fetchone()[0] <= 0:
                    raise ValueError("La base descargada no contiene jugadores")
            finally:
                con.close()
            os.replace(temp_path, config.DB_PATH)
            temp_path = None
            _bajada_en = time.time()
            _info_base = "\n<i>última sincronización completada ({} KB)</i>".format(
                len(contenido) // 1024)
            print("Base bajada y validada: {} KB".format(len(contenido) // 1024))
        except Exception as error:
            print("No pude actualizar la base:", error)
            _info_base = "\n<i>no pude actualizar la base; se conserva la anterior si existe</i>"
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)
        return os.path.exists(config.DB_PATH)


def obtener_db():
    """La conexión debe abrirse en el mismo hilo que la consulta."""
    if not bajar_base():
        return None
    return DB(config.DB_PATH)


# ---------------------------------------------------------------
# Procesar un update
# ---------------------------------------------------------------

def procesar(update):
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]
    texto = msg.get("text") or ""
    db = None
    try:
        comando = texto.strip().split()[0].lower().split("@")[0] if texto.strip() else ""
        if (comando == "/actualizar" and
                (not config.CHATS_PERMITIDOS or chat_id in config.CHATS_PERMITIDOS)):
            # Forzar solo cuando no se descargó en el último minuto.
            # El bloqueo de bajar_base evita descargas concurrentes.
            bajar_base(forzar=(time.time() - _bajada_en >= 60))
        db = obtener_db()
        respuesta = bot_core.responder(db, chat_id, texto, _info_base)
    except Exception as e:
        print("Error procesando:", type(e).__name__, str(e)[:250])
        respuesta = "Se me complicó con eso. Probá /ayuda"
    finally:
        if db is not None:
            db.cerrar()
    if respuesta:
        try:
            enviar(chat_id, respuesta)
        except Exception as error:
            print("Error enviando Telegram:", type(error).__name__, str(error)[:250])


# ---------------------------------------------------------------
# Modo webhook
# ---------------------------------------------------------------

RUTA_TG = "/tg/" + config.CLAVE_CRON


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # menos ruido en los logs del hosting

    def _responder(self, codigo, texto):
        cuerpo = texto.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        ruta = urllib.parse.urlparse(self.path).path
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

        if ruta in ("/scout", "/analyzer"):
            try:
                with open(os.path.join(os.path.dirname(__file__), "scout_panel.html"), "rb") as archivo:
                    cuerpo = archivo.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
            except OSError:
                self._responder(503, "Panel no disponible")
        elif ruta == "/":
            self._responder(200, "FutTotalBot en linea. Panel: /scout. Telegram sujeto a configuracion.")
        elif ruta == "/refrescar":
            if not config.CLAVE_CRON or params.get("clave", [""])[0] != config.CLAVE_CRON:
                self._responder(403, "clave incorrecta")
                return
            db = bajar_base(forzar=True)
            self._responder(200, "base disponible" if db else "sin base")
        elif ruta == "/webhook":
            if not config.CLAVE_CRON or params.get("clave", [""])[0] != config.CLAVE_CRON:
                self._responder(403, "clave incorrecta")
                return
            self._responder(200, json.dumps(registrar_webhook()))
        else:
            self._responder(404, "no existe")

    def do_POST(self):
        if not config.CLAVE_CRON or urllib.parse.urlparse(self.path).path != RUTA_TG:
            self._responder(404, "no existe")
            return
        largo = int(self.headers.get("Content-Length") or 0)
        crudo = self.rfile.read(largo)
        # contestarle a Telegram enseguida y procesar despues
        self._responder(200, "ok")
        try:
            update = json.loads(crudo.decode("utf-8"))
        except Exception:
            return
        threading.Thread(target=procesar, args=(update,), daemon=True).start()


def registrar_webhook():
    if not config.TELEGRAM_TOKEN or not config.CLAVE_CRON:
        return {"ok": False, "motivo": "faltan credenciales de Telegram o clave de webhook"}
    if not config.PUBLIC_URL:
        print("Sin PUBLIC_URL: no registro webhook.")
        return {"ok": False, "motivo": "falta PUBLIC_URL"}
    url = config.PUBLIC_URL + RUTA_TG
    r = tg("setWebhook", url=url, drop_pending_updates="false",
           allowed_updates=json.dumps(["message"]))
    print("setWebhook ->", r.get("ok"), r.get("description", ""))
    return r


def main_webhook():
    # Panel en modo independiente: permite probar la web sin secretos.
    if config.DB_URL or os.path.exists(config.DB_PATH):
        threading.Thread(target=bajar_base, daemon=True).start()
    if config.TELEGRAM_TOKEN and config.CLAVE_CRON and config.PUBLIC_URL:
        registrar_webhook()
    else:
        print("Modo panel: webhook de Telegram sin configurar")
    srv = ThreadingHTTPServer(("0.0.0.0", config.PORT), Handler)
    print("Escuchando en el puerto {}".format(config.PORT))
    srv.serve_forever()
    return 0


# ---------------------------------------------------------------
# Modo polling (Colab / PC)
# ---------------------------------------------------------------

def main_polling():
    if not config.TELEGRAM_TOKEN:
        print("Falta la variable TELEGRAM_TOKEN")
        return 1
    tg("deleteWebhook", drop_pending_updates="true")
    bajar_base()
    print("Bot escuchando. Mandale /start desde Telegram.")
    offset = None
    while True:
        try:
            r = tg("getUpdates", offset=offset, timeout=50)
        except Exception as e:
            print("Reintento en 15s:", e)
            time.sleep(15)
            continue
        for upd in r.get("result", []):
            offset = upd["update_id"] + 1
            procesar(upd)


if __name__ == "__main__":
    if "--polling" in sys.argv:
        raise SystemExit(main_polling())
    raise SystemExit(main_webhook())
