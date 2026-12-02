# -*- coding: utf-8 -*-
"""
Cliente de API-Football (api-sports.io).
Solo libreria estandar: urllib.
"""

import json
import time
import datetime
import urllib.parse
import urllib.request
import urllib.error

BASE = "https://v3.football.api-sports.io"


class CuotaAgotada(Exception):
    pass


class ErrorApi(Exception):
    pass


def _i(valor):
    """Convierte a int. La API devuelve None en vez de 0 muy seguido."""
    try:
        return int(valor)
    except (TypeError, ValueError):
        return 0


def _f(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


class ApiFootball:
    def __init__(self, api_key, db, limite_diario=100, reserva=0, espera=6.5):
        self.api_key = api_key
        self.db = db
        self.limite = limite_diario
        self.reserva = reserva
        self.espera = espera
        self._ultima_llamada = 0.0
        self.restantes = None  # lo informa la propia API

    def disponibles(self):
        return self.limite - self.reserva - self.db.usados_hoy()

    def get(self, path, **params):
        if self.disponibles() <= 0:
            raise CuotaAgotada(
                "Cuota diaria agotada ({} de {} usados)".format(
                    self.db.usados_hoy(), self.limite))

        # respetar el limite por minuto
        desde_ultima = time.time() - self._ultima_llamada
        if desde_ultima < self.espera:
            time.sleep(self.espera - desde_ultima)

        url = BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(
            url, headers={"x-apisports-key": self.api_key})

        for intento in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    cabeceras = r.headers
                    cuerpo = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and intento < 2:
                    time.sleep(20)
                    continue
                raise ErrorApi("HTTP {} en {}".format(e.code, path))
            except urllib.error.URLError as e:
                if intento < 2:
                    time.sleep(5)
                    continue
                raise ErrorApi("Sin conexion: {}".format(e.reason))
        else:
            raise ErrorApi("No se pudo completar la llamada a " + path)

        self._ultima_llamada = time.time()
        self.db.sumar_request()

        restantes = cabeceras.get("x-ratelimit-requests-remaining")
        if restantes is not None:
            self.restantes = _i(restantes)

        errores = cuerpo.get("errors")
        if errores:
            if isinstance(errores, dict) and errores:
                raise ErrorApi("; ".join(
                    "{}: {}".format(k, v) for k, v in errores.items()))
            if isinstance(errores, list) and errores:
                raise ErrorApi("; ".join(str(x) for x in errores))

        return cuerpo.get("response", [])

    # ------------------------------------------------------------------
    # endpoints
    # ------------------------------------------------------------------

    def cobertura_liga(self, liga_id):
        """Verifica si la liga trae estadisticas por jugador."""
        resp = self.get("/leagues", id=liga_id)
        if not resp:
            return None
        info = resp[0]
        temporadas = info.get("seasons") or []
        actual = next((s for s in temporadas if s.get("current")),
                      temporadas[-1] if temporadas else {})
        cob = (actual.get("coverage") or {}).get("fixtures", {})
        jug = (actual.get("coverage") or {}).get("players", False)
        return {
            "nombre": info["league"]["name"],
            "pais": info["country"]["name"],
            "temporada": actual.get("year"),
            "estadisticas_jugadores": bool(
                (actual.get("coverage") or {}).get("statistics_players", False)),
            "estadisticas_equipos": bool(
                (actual.get("coverage") or {}).get("statistics_fixtures", False)),
            "formaciones": bool(cob.get("lineups", False)),
            "jugadores": bool(jug),
        }

    def buscar_liga(self, nombre):
        resp = self.get("/leagues", search=nombre)
        return [{"id": x["league"]["id"],
                 "nombre": x["league"]["name"],
                 "pais": x["country"]["name"],
                 "tipo": x["league"]["type"]} for x in resp]

    def fixtures_terminados(self, liga_id, temporada, desde, hasta):
        """Partidos finalizados de una liga en un rango de fechas."""
        resp = self.get("/fixtures", league=liga_id, season=temporada,
                        **{"from": desde, "to": hasta, "status": "FT-AET-PEN"})
        salida = []
        for x in resp:
            salida.append({
                "fixture_id": x["fixture"]["id"],
                "liga_id": liga_id,
                "temporada": temporada,
                "fecha": (x["fixture"]["date"] or "")[:10],
                "local": x["teams"]["home"]["name"],
                "visitante": x["teams"]["away"]["name"],
                "goles_local": _i(x["goals"]["home"]),
                "goles_visitante": _i(x["goals"]["away"]),
                "estado": x["fixture"]["status"]["short"],
            })
        return salida

    def stats_de_partido(self, fixture_id):
        """
        Devuelve las filas listas para guardar en stats_jugador.
        Aca salen las cuatro metricas que interesan:
          shots.total -> remates        shots.on    -> remates al arco
          goals.saves -> atajadas       fouls.drawn -> faltas recibidas
        """
        resp = self.get("/fixtures/players", fixture=fixture_id)
        return parsear_stats(fixture_id, resp)


def parsear_stats(fixture_id, resp):
    """Separado de la clase para poder testearlo sin red."""
    filas = []
    for bloque in resp:
        equipo = bloque.get("team") or {}
        for item in bloque.get("players") or []:
            jug = item.get("player") or {}
            lista = item.get("statistics") or []
            if not lista:
                continue
            st = lista[0] or {}
            juegos = st.get("games") or {}
            remates = st.get("shots") or {}
            goles = st.get("goals") or {}
            faltas = st.get("fouls") or {}

            minutos = _i(juegos.get("minutes"))
            if minutos <= 0:
                continue  # no entro a la cancha

            filas.append((
                fixture_id,
                _i(jug.get("id")),
                jug.get("name") or "?",
                _i(equipo.get("id")),
                equipo.get("name") or "?",
                juegos.get("position"),
                minutos,
                _i(remates.get("total")),
                _i(remates.get("on")),
                _i(goles.get("saves")),
                _i(goles.get("conceded")),
                _i(faltas.get("drawn")),
                _i(faltas.get("committed")),
                _i(goles.get("total")),
                _i(goles.get("assists")),
                _f(juegos.get("rating")),
            ))
    return filas


def temporada_de(liga_cfg, hoy=None):
    """Argentina numera por anio calendario; Europa por anio de arranque."""
    hoy = hoy or datetime.date.today()
    if liga_cfg.get("temporada") == "calendario":
        return hoy.year
    return hoy.year if hoy.month >= 7 else hoy.year - 1
