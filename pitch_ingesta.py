"""Carga incremental conservadora de PitchAPI a futbol.db.

Solo se guardan filas con minutos y datos válidos. No se inventan tiros al arco.
PitchAPI usa IDs opacos: se transforman a enteros negativos deterministas para
mantener compatibilidad con el esquema SQLite de FutTotalBot sin colisionar
con los IDs positivos de API-Football.
"""
import argparse
import datetime as dt
import hashlib
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import json

import config
from futbol_db import DB

BASE = "https://api.pitchapi.dev/v1"
# Códigos internos que FutTotalBot ya usa para filtrar ligas.
# Claves exactas del catálogo (/leagues): nombre + código ISO-3 de país.
LIGAS = {
    ("premier league", "ENG"): 39,
    ("laliga", "ESP"): 140,
    ("la liga", "ESP"): 140,
    ("primera division", "ESP"): 140,
    ("serie a", "ITA"): 135,
    ("bundesliga", "DEU"): 78,
    ("ligue 1", "FRA"): 61,
    ("liga profesional", "ARG"): 128,
    ("liga profesional de futbol", "ARG"): 128,
}

METRICAS = {
    "Minutes played": "minutos",
    "Total shots": "remates",
    "Saves": "atajadas",
    "Was fouled": "faltas_recibidas",
    "Fouls committed": "faltas_cometidas",
    "Goals": "goles",
    "Assists": "asistencias",
}


def id_local(valor, prefijo):
    if not isinstance(valor, str) or not valor.startswith(prefijo + "_"):
        raise ValueError("ID PitchAPI inválido para " + prefijo)
    digest = hashlib.sha256((prefijo + ":" + valor).encode()).digest()
    return -int.from_bytes(digest[:7], "big") - 1


def numero(valor):
    """Extraer SOLO enteros verificables. Ningún dato ausente se inventa."""
    if not isinstance(valor, dict):
        return None
    tipo = valor.get("type")
    if tipo not in ("integer", "double"):
        return None
    contenido = valor.get("value")
    if isinstance(contenido, bool) or contenido is None:
        return None
    try:
        n = float(contenido)
    except (TypeError, ValueError):
        return None
    if not (n >= 0 and n < 100000 and n.is_integer()):
        return None
    return int(n)


def metricas_grupos(grupos):
    salida = {}
    for grupo in grupos if isinstance(grupos, list) else []:
        for etiqueta, objeto in (grupo.get("stats") or {}).items():
            if etiqueta not in METRICAS or not isinstance(objeto, dict):
                continue
            # El identificador estable existe en key; la etiqueta ha sido
            # verificada en la ejecución real y se acepta sólo esa lista.
            campo = METRICAS[etiqueta]
            valor = numero(objeto.get("stat"))
            if valor is not None:
                salida[campo] = valor
    return salida


def normalizar_jugadores(fixture_id, jugadores, equipos):
    filas = []
    for item in jugadores if isinstance(jugadores, list) else []:
        jug = item.get("player") or {}
        ident = jug.get("id")
        equipo_id = item.get("team_id")
        if not ident or not equipo_id:
            continue
        valores = metricas_grupos(item.get("stats"))
        minutos = valores.get("minutos")
        if not minutos or minutos > 130:
            continue
        info = equipos.get(equipo_id)
        if info is None:
            continue
        jid = id_local(ident, "p")
        tid = id_local(equipo_id, "t")
        nombre = jug.get("name")
        if not isinstance(nombre, str) or not nombre.strip():
            continue
        filas.append((fixture_id, jid, nombre.strip(), tid, info,
                      jug.get("position"), minutos, valores.get("remates", 0),
                      0, valores.get("atajadas", 0), 0,
                      valores.get("faltas_recibidas", 0),
                      valores.get("faltas_cometidas", 0),
                      valores.get("goles", 0), valores.get("asistencias", 0),
                      None))
    return filas


def cobertura_jugadores(fixture_id, jugadores, filas):
    """Marcar únicamente métricas presentes en los datos crudos de PitchAPI."""
    permitidos = {(fila[1], fila[3]) for fila in filas}
    cobertura = []
    for item in jugadores if isinstance(jugadores, list) else []:
        player = item.get("player") or {}
        pid, team = player.get("id"), item.get("team_id")
        if not pid or not team:
            continue
        jugador_id, equipo_id = id_local(pid, "p"), id_local(team, "t")
        if (jugador_id, equipo_id) not in permitidos:
            continue
        for metrica in metricas_grupos(item.get("stats")):
            if metrica in ("remates", "atajadas", "faltas_recibidas",
                           "faltas_cometidas", "goles", "asistencias"):
                cobertura.append((fixture_id, jugador_id, metrica))
    return cobertura


class Cliente:
    def __init__(self, clave):
        self.clave = clave

    def pedir(self, ruta):
        req = urllib.request.Request(BASE + ruta, headers={
            "X-API-KEY": self.clave,
            "Accept": "application/json",
        })
        for intento in range(3):
            try:
                with urllib.request.urlopen(req, timeout=35) as respuesta:
                    documento = json.loads(respuesta.read())
                if documento.get("error"):
                    raise RuntimeError("PitchAPI devolvió error: " +
                                       str(documento["error"].get("code", "ERROR")))
                if "data" not in documento:
                    raise RuntimeError("Respuesta sin data en " + ruta)
                return documento["data"]
            except urllib.error.HTTPError as e:
                if e.code == 429 and intento < 2:
                    time.sleep(5 * (intento + 1))
                    continue
                raise RuntimeError("PitchAPI HTTP {} en {}".format(e.code, ruta)) from None
        raise RuntimeError("Reintentos agotados")


def catalogar_ligas(catalogo):
    """Asociar identificador opaco PitchAPI a liga conocida, sin adivinar país."""
    ids = {}
    for entrada in catalogo:
        if not isinstance(entrada, dict):
            continue
        nombre = str(entrada.get("name") or "").strip().lower()
        pais = str(entrada.get("country_code") or "").strip().upper()
        liga = LIGAS.get((nombre, pais))
        identificador = entrada.get("id")
        if liga and isinstance(identificador, str) and identificador.startswith("l_"):
            ids[identificador] = liga
    return ids


def liga_local(partido, ids_ligas):
    liga = partido.get("league") or {}
    if not isinstance(liga, dict):
        return None
    return ids_ligas.get(liga.get("id"))


def nombre_equipo(obj):
    if isinstance(obj, dict):
        return obj.get("name") or ""
    return ""


def temporada(liga_id, fecha):
    d = dt.date.fromisoformat(fecha)
    return d.year if liga_id == 128 or d.month >= 7 else d.year - 1


def ejecutar(dias, liga_alias, max_partidos, cliente, db, hoy=None, offset_dias=0):
    hoy = hoy or dt.datetime.now(dt.timezone.utc).date()
    destino = {cfg["alias"]: lid for lid, cfg in config.LIGAS.items()}
    liga_elegida = destino.get(liga_alias) if liga_alias != "todas" else None
    catalogo = cliente.pedir("/leagues")
    items = catalogo.get("leagues") if isinstance(catalogo, dict) else None
    if not isinstance(items, list):
        raise RuntimeError("Catálogo de ligas PitchAPI sin formato válido")
    ids_ligas = catalogar_ligas(items)
    print("Competiciones verificadas por país:", len(ids_ligas))
    if not ids_ligas:
        raise RuntimeError("No hay ligas verificadas en el catálogo PitchAPI")
    procesados = 0
    vistos = 0
    errores = 0
    for offset in range(offset_dias, offset_dias + dias):
        fecha = (hoy - dt.timedelta(days=offset)).isoformat()
        datos = cliente.pedir("/date/" + fecha + "?status=played")
        partidos = datos.get("matches") if isinstance(datos, dict) else None
        if not isinstance(partidos, list):
            raise RuntimeError("Formato de listado inesperado")
        for partido in partidos:
            lid = liga_local(partido, ids_ligas)
            if not lid or (liga_elegida and lid != liga_elegida):
                continue
            if any(nombre_equipo(partido.get(c)) in ("Home", "Away", "Local", "Visitante")
                   for c in ("home_team", "away_team")):
                continue
            if partido.get("status") != "finished":
                continue
            mid = partido.get("id")
            if not mid:
                continue
            fixture = id_local(mid, "m")
            registro = db.con.execute(
                "SELECT procesado FROM partidos WHERE fixture_id=?", (fixture,)
            ).fetchone()
            if registro and registro[0] == 1 and db.tiene_cobertura(fixture):
                continue
            home = partido.get("home_team") or {}
            away = partido.get("away_team") or {}
            nombre_h = nombre_equipo(home)
            nombre_a = nombre_equipo(away)
            try:
                if not nombre_h or not nombre_a or not home.get("id") or not away.get("id"):
                    # El detalle del partido puede traer nombres ausentes del índice.
                    partido = cliente.pedir("/matches/" + urllib.parse.quote(mid))
                    home = partido.get("home_team") or {}
                    away = partido.get("away_team") or {}
                    nombre_h, nombre_a = nombre_equipo(home), nombre_equipo(away)
                if not nombre_h or not nombre_a:
                    raise ValueError("Nombres de equipos ausentes")
                equipos = {home["id"]: nombre_h, away["id"]: nombre_a}
                jugadores = cliente.pedir("/matches/" + urllib.parse.quote(mid) + "/players")
                filas = normalizar_jugadores(fixture, jugadores, equipos)
                if not filas:
                    raise ValueError("Sin jugadores con minutos y campos verificables")
                db.guardar_partido({
                    "fixture_id": fixture, "liga_id": lid,
                    "temporada": temporada(lid, fecha), "fecha": fecha,
                    "local": nombre_h, "visitante": nombre_a,
                    "goles_local": int(partido.get("score_home") or 0),
                    "goles_visitante": int(partido.get("score_away") or 0),
                    "estado": "FT",
                })
                db.guardar_stats(filas)
                db.guardar_cobertura(cobertura_jugadores(fixture, jugadores, filas))
                db.marcar_procesado(fixture)
                procesados += 1
                print(fecha, nombre_h, "vs", nombre_a, "jugadores:", len(filas))
            except (ValueError, TypeError, KeyError, RuntimeError) as e:
                errores += 1
                print("No se cargó", mid, ":", str(e)[:160])
            vistos += 1
            if vistos >= max_partidos:
                print("Límite de partidos de esta ejecución alcanzado")
                return procesados, errores
    return procesados, errores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dias", type=int, default=7, choices=[1, 3, 7, 14, 30, 60, 90])
    parser.add_argument("--offset-dias", type=int, default=0,
                        help="Empezar N días antes de hoy para recuperar historia antigua")
    parser.add_argument("--liga", default="en", choices=["todas", "en", "es", "it", "de", "fr", "ar"])
    parser.add_argument("--max-partidos", type=int, default=60)
    parser.add_argument("--reiniciar-pitch", action="store_true",
                        help="Borrar solo registros PitchAPI (IDs negativos) y volver a cargarlos")
    args = parser.parse_args()
    if not 1 <= args.max_partidos <= 500:
        parser.error("max-partidos debe estar entre 1 y 500")
    if not 0 <= args.offset_dias <= 365:
        parser.error("offset-dias debe estar entre 0 y 365")
    token = os.environ.get("PITCH_API_KEY")
    if not token:
        raise SystemExit("Falta PITCH_API_KEY")
    db = DB(config.DB_PATH)
    try:
        if args.reiniciar_pitch:
            with db.con:
                db.con.execute("DELETE FROM cobertura_stats WHERE fixture_id < 0")
                db.con.execute("DELETE FROM stats_jugador WHERE fixture_id < 0")
                db.con.execute("DELETE FROM partidos WHERE fixture_id < 0")
            print("Registros PitchAPI anteriores retirados para reclasificación")
        cargados, fallos = ejecutar(args.dias, args.liga, args.max_partidos,
                                   Cliente(token), db, offset_dias=args.offset_dias)
        estado = db.estado()
        print("Base:", estado["con_stats"], "partidos procesados y",
              estado["jugadores"], "jugadores únicos")
        if not estado["con_stats"] or not estado["jugadores"]:
            raise SystemExit("Sin estadísticas válidas. No publicar.")
        print("Carga completada:", cargados, "nuevos;", fallos, "no cargados")
    finally:
        db.cerrar()


if __name__ == "__main__":
    main()
