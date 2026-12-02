"""Selección automática CONSERVADORA de candidatos, no probabilidades calibradas.

No recomienda apuestas si la muestra o cobertura del rival es insuficiente.
Las cuotas y alineaciones deben comprobarse antes de apostar.
"""
import argparse
import datetime as dt
import json
import math
import os
import unicodedata
from collections import defaultdict

from futbol_db import DB
from pitch_ingesta import Cliente, catalogar_ligas, liga_local


def normalizar(nombre):
    texto = unicodedata.normalize("NFKD", str(nombre or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join("".join(c if c.isalnum() else " " for c in texto.lower()).split())


def limite_inferior(aciertos, total, z=1.281551565545):
    """Cota inferior de Wilson unilateral ~90%; NO es predicción calibrada."""
    if not total:
        return 0.0
    p = aciertos / total
    z2 = z * z
    return max(0.0, (p + z2 / (2 * total)
                     - z * math.sqrt((p * (1 - p) + z2 / (4 * total)) / total))
               / (1 + z2 / total))


def indexar_jugadores(db, hoy):
    """Liga/equipo actuales según su última actuación disponible.

    La métrica es válida solo si aparece explícitamente en cobertura_stats.
    """
    filas = db.con.execute("""
        SELECT s.jugador_id, s.jugador, s.equipo, p.liga_id, p.fecha,
               s.minutos, s.remates,
               EXISTS (SELECT 1 FROM cobertura_stats c
                       WHERE c.fixture_id=s.fixture_id
                         AND c.jugador_id=s.jugador_id
                         AND c.metrica='remates') AS valido
        FROM stats_jugador s
        JOIN partidos p ON p.fixture_id=s.fixture_id
        WHERE p.fecha <= ?
        ORDER BY p.fecha DESC, p.fixture_id DESC
    """, (hoy,)).fetchall()
    jugadores = {}
    for r in filas:
        ident = r["jugador_id"]
        if ident not in jugadores:
            jugadores[ident] = {
                "nombre": r["jugador"], "equipo": normalizar(r["equipo"]),
                "liga": r["liga_id"], "ultimo": r["fecha"], "valores": [],
                "minutos": 0,
            }
        jugador = jugadores[ident]
        if (jugador["equipo"] != normalizar(r["equipo"])
                or jugador["liga"] != r["liga_id"]):
            continue
        if r["valido"] and r["minutos"] >= 45 and len(jugador["valores"]) < 10:
            jugador["valores"].append(r["remates"])
            jugador["minutos"] += r["minutos"]
    index = defaultdict(list)
    for ident, jugador in jugadores.items():
        index[(jugador["liga"], jugador["equipo"])].append(jugador)
    return index


def seleccionar(db, partidos, hoy, max_picks=5):
    """Seleccionar solo candidatos con historial y adversario suficientemente cubiertos."""
    index = indexar_jugadores(db, hoy)
    candidatos = []
    evaluados = 0
    motivos = defaultdict(int)
    memoria_rivales = {}
    for partido in partidos:
        liga_id = partido["liga_id"]
        for equipo, rival in ((partido["local"], partido["visitante"]),
                              (partido["visitante"], partido["local"])):
            jugadores = index.get((liga_id, normalizar(equipo)), [])
            if not jugadores:
                motivos["equipo_sin_historial"] += 1
                continue
            clave = (liga_id, normalizar(rival))
            if clave not in memoria_rivales:
                rival_db, encuentros = db.rivales_concedidos(rival, "remates", 5)
                if rival_db is None or normalizar(rival_db["nombre"]) != normalizar(rival):
                    encuentros = []
                memoria_rivales[clave] = encuentros
            encuentros = memoria_rivales[clave]
            total = sum(e["participantes"] for e in encuentros)
            cubiertos = sum(e["cubiertos"] for e in encuentros)
            cobertura = cubiertos / total if total else 0
            rival_valido = len(encuentros) >= 3 and cobertura >= 0.70
            for jugador in jugadores:
                evaluados += 1
                n = len(jugador["valores"])
                if n < 8 or jugador["minutos"] < 600:
                    motivos["muestra_jugador"] += 1
                    continue
                if (dt.date.fromisoformat(hoy)
                        - dt.date.fromisoformat(jugador["ultimo"])).days > 35:
                    motivos["jugador_desactualizado"] += 1
                    continue
                if not rival_valido:
                    motivos["rival_cobertura_insuficiente"] += 1
                    continue
                valores = jugador["valores"]
                for linea in (1, 2, 3, 4):
                    exitos = sum(v >= linea for v in valores)
                    tasa = exitos / n
                    cota = limite_inferior(exitos, n)
                    if tasa < 0.75 or cota < 0.55:
                        continue
                    candidatos.append({
                        "partido": partido["nombre"], "fecha": partido["fecha"],
                        "hora_utc": partido.get("hora_utc"),
                        "jugador": jugador["nombre"], "equipo": equipo, "rival": rival,
                        "mercado": "remates totales", "linea": linea,
                        "cumplidos": exitos, "muestra": n,
                        "frecuencia": round(100 * tasa, 1),
                        "indice_conservador": round(100 * cota, 1),
                        "cobertura_rival": round(100 * cobertura, 1),
                        "partidos_rival": len(encuentros),
                        "nota": "Sujeto a titularidad, disponibilidad de línea y cuota.",
                    })
    candidatos.sort(key=lambda c: (-c["indice_conservador"],
                                    -c["muestra"], c["fecha"], c["jugador"]))
    salida = []
    partidos_por = defaultdict(int)
    nombres_usados = set()
    for candidato in candidatos:
        clave = (candidato["fecha"], candidato["jugador"])
        if clave in nombres_usados or partidos_por[candidato["partido"]] >= 2:
            continue
        nombres_usados.add(clave)
        partidos_por[candidato["partido"]] += 1
        salida.append(candidato)
        if len(salida) >= max_picks:
            break
    return salida, {"evaluados": evaluados, "descartes": dict(motivos)}


def obtener_partidos(cliente, hoy, dias=3):
    catalogo = cliente.pedir("/leagues")
    ligas = catalogar_ligas(catalogo.get("leagues", []))
    if not ligas:
        raise RuntimeError("Sin competiciones verificadas")
    partidos = []
    for avance in range(dias):
        fecha = (dt.date.fromisoformat(hoy) + dt.timedelta(days=avance)).isoformat()
        respuesta = cliente.pedir("/date/" + fecha + "?status=upcoming")
        for p in respuesta.get("matches", []):
            liga_id = liga_local(p, ligas)
            home = (p.get("home_team") or {}).get("name")
            away = (p.get("away_team") or {}).get("name")
            if (not liga_id or p.get("status") != "not_started"
                    or not home or not away or not p.get("time_utc")):
                continue
            partidos.append({
                "liga_id": liga_id, "local": home, "visitante": away,
                "nombre": home + " vs. " + away,
                "fecha": fecha, "hora_utc": p["time_utc"],
            })
    return partidos


def construir(db, cliente, hoy):
    partidos = obtener_partidos(cliente, hoy)
    picks, auditoria = seleccionar(db, partidos, hoy)
    return {
        "fecha_utc": hoy, "ventana_dias": 3,
        "partidos_proximos": len(partidos),
        "candidatos": picks,
        "auditoria": auditoria,
        "aviso": ("Ranking de consistencia descriptiva, NO probabilidad estimada "
                  "ni recomendación de rentabilidad. Sin cuotas verificadas, "
                  "alineaciones confirmadas o validación retrospectiva."),
    }


def mensaje(informe):
    fecha = informe["fecha_utc"]
    picks = informe.get("candidatos", [])
    cabecera = "📊 FutTotalBot · selección estadística " + fecha
    if not picks:
        return (cabecera + "\n\nHoy no hay picks que cumplan los filtros mínimos. "
                "No se inventan oportunidades para llenar el ranking.\n"
                "Partidos próximos revisados: {}.\n"
                "Una ausencia de picks NO significa que no haya partidos."
                .format(informe.get("partidos_proximos", 0)))
    lineas = [cabecera, "Candidatos sujetos a verificación (NO apuestas seguras):"]
    for i, p in enumerate(picks, 1):
        lineas.extend([
            "",
            "{}. {} — {} {}+".format(i, p["jugador"], p["mercado"], p["linea"]),
            "{} · {}".format(p["partido"], p["fecha"]),
            "Últimos {}: {}/{} ({:.0f}% observado)".format(
                p["muestra"], p["cumplidos"], p["muestra"], p["frecuencia"]),
            "Índice conservador: {:.0f}% (NO probabilidad predictiva)".format(
                p["indice_conservador"]),
            "Cobertura rival: {:.0f}% ({} partidos)".format(
                p["cobertura_rival"], p["partidos_rival"]),
        ])
    lineas.extend(["", "⚠️ Confirmar titularidad, línea y cuota antes de apostar.",
                    "No se han calculado probabilidades calibradas ni valor esperado."])
    return "\n".join(lineas)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="picks.json")
    parser.add_argument("--fecha", default=dt.datetime.now(dt.timezone.utc).date().isoformat())
    args = parser.parse_args()
    clave = os.environ.get("PITCH_API_KEY")
    if not clave:
        raise SystemExit("Falta PITCH_API_KEY")
    import config
    db = DB(config.DB_PATH)
    try:
        informe = construir(db, Cliente(clave), args.fecha)
    finally:
        db.cerrar()
    with open(args.salida, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Evaluados:", informe["auditoria"])
    print(mensaje(informe))


if __name__ == "__main__":
    main()
