# -*- coding: utf-8 -*-
"""
Ingesta de datos. Se corre una vez por dia (tarea programada / cron).

Uso:
    python ingesta.py                     # ultimos 3 dias, todas las ligas
    python ingesta.py --dias 7            # ultima semana
    python ingesta.py --liga ar           # solo Argentina
    python ingesta.py --verificar         # chequea cobertura de cada liga
    python ingesta.py --buscar-liga "Copa Argentina"

Nunca pide dos veces el mismo partido: si ya esta en la base con
procesado=1, no gasta request. Ahi esta la diferencia entre vivir
con el plan gratis o no.
"""

import sys
import datetime

import config
from futbol_db import DB
from futbol_api import ApiFootball, CuotaAgotada, ErrorApi, temporada_de


def liga_por_alias(texto):
    texto = texto.lower().strip()
    for lid, cfg in config.LIGAS.items():
        if cfg["alias"] == texto or str(lid) == texto:
            return lid
    return None


def log(msg):
    print("[{}] {}".format(datetime.datetime.now().strftime("%H:%M:%S"), msg))


def verificar(api):
    log("Verificando cobertura de cada liga...")
    print()
    for lid, cfg in config.LIGAS.items():
        try:
            c = api.cobertura_liga(lid)
        except (ErrorApi, CuotaAgotada) as e:
            print("  {:>5}  {:<28} ERROR: {}".format(lid, cfg["nombre"], e))
            continue
        if not c:
            print("  {:>5}  {:<28} no encontrada".format(lid, cfg["nombre"]))
            continue
        ok = "SI" if c["estadisticas_jugadores"] else "NO"
        print("  {:>5}  {:<28} temporada {}  stats por jugador: {}".format(
            lid, c["nombre"], c["temporada"], ok))
        if not c["estadisticas_jugadores"]:
            print("         ^ esta liga NO trae atajadas ni faltas recibidas "
                  "por jugador")
    print()


def buscar(api, nombre):
    for x in api.buscar_liga(nombre):
        print("  {:>5}  {:<40} {} ({})".format(
            x["id"], x["nombre"], x["pais"], x["tipo"]))


def main(argv):
    dias = 3
    liga_filtro = None
    modo = "ingesta"
    termino = None

    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--dias" and i + 1 < len(argv):
            dias = int(argv[i + 1]); i += 1
        elif a == "--liga" and i + 1 < len(argv):
            liga_filtro = liga_por_alias(argv[i + 1]); i += 1
            if liga_filtro is None:
                print("Liga desconocida. Alias validos: " + ", ".join(
                    c["alias"] for c in config.LIGAS.values()))
                return 1
        elif a == "--verificar":
            modo = "verificar"
        elif a == "--buscar-liga" and i + 1 < len(argv):
            modo = "buscar"; termino = argv[i + 1]; i += 1
        else:
            print("Argumento no reconocido: " + a)
            return 1
        i += 1

    if not config.API_KEY:
        print("Falta la variable de entorno API_KEY")
        return 1

    db = DB(config.DB_PATH)
    api = ApiFootball(config.API_KEY, db,
                      limite_diario=config.LIMITE_DIARIO,
                      reserva=config.RESERVA,
                      espera=config.SEGUNDOS_ENTRE_LLAMADAS)

    try:
        if modo == "verificar":
            verificar(api); return 0
        if modo == "buscar":
            buscar(api, termino); return 0

        hoy = datetime.date.today()
        desde = (hoy - datetime.timedelta(days=dias)).isoformat()
        hasta = hoy.isoformat()
        ligas = {liga_filtro: config.LIGAS[liga_filtro]} if liga_filtro \
            else config.LIGAS

        log("Requests disponibles hoy: {}".format(api.disponibles()))
        log("Buscando partidos terminados del {} al {}".format(desde, hasta))

        # --- paso 1: listado de fixtures (1 request por liga) ---
        nuevos = 0
        for lid, cfg in ligas.items():
            temporada = temporada_de(cfg)
            try:
                partidos = api.fixtures_terminados(lid, temporada, desde, hasta)
            except CuotaAgotada as e:
                log("Cuota: {}".format(e)); break
            except ErrorApi as e:
                log("{}: {}".format(cfg["nombre"], e)); continue
            for p in partidos:
                db.guardar_partido(p)
            nuevos += len(partidos)
            log("  {:<28} {} partidos".format(cfg["nombre"], len(partidos)))

        # --- paso 2: stats por jugador de los que faltan ---
        pendientes = db.pendientes(liga_id=liga_filtro)
        log("Partidos sin estadisticas cargadas: {}".format(len(pendientes)))

        cargados = 0
        for p in pendientes:
            if api.disponibles() <= 0:
                log("Me quedo sin cuota. Los {} restantes quedan para "
                    "la proxima corrida.".format(len(pendientes) - cargados))
                break
            try:
                filas = api.stats_de_partido(p["fixture_id"])
            except CuotaAgotada:
                log("Cuota agotada."); break
            except ErrorApi as e:
                log("  fixture {}: {}".format(p["fixture_id"], e)); continue

            if filas:
                db.guardar_stats(filas)
                db.marcar_procesado(p["fixture_id"])
                cargados += 1
                log("  {} {} {}-{} {}  ({} jugadores)".format(
                    p["fecha"], p["local"], p["goles_local"],
                    p["goles_visitante"], p["visitante"], len(filas)))
            else:
                # liga sin cobertura de jugadores: lo marco igual
                # para no volver a gastar un request en el mismo partido
                db.marcar_procesado(p["fixture_id"])
                log("  fixture {}: sin stats por jugador (cobertura)".format(
                    p["fixture_id"]))

        est = db.estado()
        log("Listo. {} partidos con stats, {} jugadores en base, "
            "{} requests usados hoy.".format(
                est["con_stats"], est["jugadores"], est["usados_hoy"]))
        return 0
    finally:
        db.cerrar()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
