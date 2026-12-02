# -*- coding: utf-8 -*-
"""
Logica del bot: recibe un texto, devuelve un texto.
No sabe nada de webhooks ni de polling, asi sirve para las dos cosas.
"""

import re
import config
from futbol_db import METRICAS
from analisis_jugador import historial
from analisis_rival import reporte_rival
from analisis_cruce import informe as informe_cruce
from picks_consulta import responder_picks
from calidad_estadisticas import reporte_calidad

AYUDA = """<b>Estadísticas de fútbol</b>

<b>Selección automática</b>
<code>/picks</code> — candidatos del próximo calendario con filtros de calidad.
<code>/calidad</code> — cobertura verificable de las estadísticas.
La consistencia histórica NO es una probabilidad calibrada.

<b>Rankings</b>
/remates · /arco · /atajadas · /faltas

Se les puede agregar, en cualquier orden:
· liga: <code>ar en es it de fr</code>
· cantidad: un número
· <code>p90</code> para ordenar cada 90 minutos

Ejemplos:
<code>/arco es 15</code> — top 15 de LaLiga
<code>/atajadas ar</code> — arqueros argentinos
<code>/faltas p90</code> — faltas recibidas cada 90'

<b>Consultas</b>
<code>/jugador Messi</code>
<code>/equipo River</code>
/estado — qué hay cargado
/actualizar — buscar nueva base en GitHub

<b>Historial y líneas</b>
<code>/historial remates Ángel Correa 10</code>
<code>/historial atajadas Bernd Leno 5</code>
<code>/linea remates 3 Ángel Correa 10</code>
<code>/linea faltas 2 Jack Grealish 5</code>
Son frecuencias observadas, no predicciones.

<b>Análisis de rivales</b>
<code>/rival remates Instituto 5</code>
<code>/rival faltas River Plate 10</code>
Muestra lo registrado de adversarios y la cobertura de jugadores.

<b>Cruce descriptivo</b>
<code>/cruce remates 3 Ángel Correa vs Instituto 10</code>
Compara la frecuencia del jugador y lo registrado contra el rival, sin generar pronósticos."""


def esc(t):
    return (str(t).replace("&", "&amp;")
                  .replace("<", "&lt;")
                  .replace(">", "&gt;"))


def cortar(t, n):
    t = str(t)
    return t if len(t) <= n else t[:n - 1] + "."


def _opciones(args):
    liga_id, limite, por_90 = None, config.TOP_DEFAULT, False
    for a in args:
        a = a.lower()
        if a in ("p90", "90"):
            por_90 = True
        elif a.isdigit():
            limite = max(3, min(25, int(a)))
        else:
            for lid, cfg in config.LIGAS.items():
                if cfg["alias"] == a:
                    liga_id = lid
    return liga_id, limite, por_90


def _solo_pitch_sin_arco(db):
    """PitchAPI tiene tiros totales, pero no validamos tiros al arco."""
    total, pitch = db.con.execute(
        "SELECT COUNT(*), SUM(CASE WHEN fixture_id < 0 THEN 1 ELSE 0 END) "
        "FROM partidos WHERE procesado=1"
    ).fetchone()
    return total > 0 and total == (pitch or 0)


def _ranking(db, metrica, args):
    if metrica == "arco" and _solo_pitch_sin_arco(db):
        return ("Tiros al arco por jugador aún no disponibles con PitchAPI. "
                "No se reemplazan por remates totales ni por ceros.")
    liga_id, limite, por_90 = _opciones(args)
    titulo, filas = db.ranking(metrica, liga_id=liga_id, limite=limite,
                               minutos_minimos=config.MINUTOS_MINIMOS,
                               por_90=por_90)
    donde = config.LIGAS[liga_id]["nombre"] if liga_id else "todas las ligas"
    if not filas:
        return ("No hay jugadores con <b>{}</b> registrados y al menos "
                "<b>{} minutos</b> en {}. Probá otra liga o ampliá "
                "la cantidad de partidos; la base sí está conectada."
                .format(esc(titulo.lower()), config.MINUTOS_MINIMOS,
                        esc(donde)))

    lineas = ["{:>2} {:<16}{:>3}{:>5}{:>5}{:>6}".format(
        "#", "jugador", "PJ", "min", "tot", "x90")]
    for n, f in enumerate(filas, 1):
        lineas.append("{:>2} {:<16}{:>3}{:>5}{:>5}{:>6}".format(
            n, cortar(f["jugador"], 16), f["pj"], f["minutos"], f["total"],
            "{:.2f}".format(f["p90"] or 0)))
    muestra_corta = any(f["pj"] < 3 for f in filas)
    aviso = ("\n<i>⚠️ Muestra reducida: algunos jugadores tienen menos "
             "de 3 partidos. No es una estimación fiable de probabilidad.</i>"
             if muestra_corta else "")
    return "<b>{}</b> — {}{}\n<pre>{}</pre>\n<i>mín. {} minutos jugados</i>{}".format(
        esc(titulo), esc(donde), " (cada 90')" if por_90 else "",
        esc("\n".join(lineas)), config.MINUTOS_MINIMOS, aviso)


def _jugador(db, args):
    if not args:
        return "Usá: <code>/jugador Messi</code>"
    filas = db.buscar_jugador(" ".join(args))
    if not filas:
        return "No encontré a nadie con ese nombre."
    partes = []
    for f in filas:
        m = f["minutos"] or 0
        p90 = lambda v: (v or 0) * 90.0 / m if m else 0
        partes.append(
            "<b>{}</b> — {}\n<pre>{} partidos · {} min\n"
            "remates          {:>4}  ({:.2f} x90)\n"
            "remates al arco  {:>4}  ({:.2f} x90)\n"
            "faltas recibidas {:>4}  ({:.2f} x90)\n"
            "faltas cometidas {:>4}\n"
            "atajadas         {:>4}\n"
            "goles            {:>4}\n"
            "rating promedio  {:>4}</pre>".format(
                esc(f["jugador"]), esc(f["equipo"]), f["pj"], m,
                f["remates"], p90(f["remates"]),
                f["remates_arco"], p90(f["remates_arco"]),
                f["faltas_recibidas"], p90(f["faltas_recibidas"]),
                f["faltas_cometidas"], f["atajadas"], f["goles"],
                "{:.2f}".format(f["rating"]) if f["rating"] else "-"))
    aviso = ("\n\n<i>Nota: tiros al arco sin cobertura validada en PitchAPI; "
             "los ceros de ese campo no deben interpretarse como resultados.</i>"
             if _solo_pitch_sin_arco(db) else "")
    return "\n\n".join(partes) + aviso


def _equipo(db, args):
    if not args:
        return "Usá: <code>/equipo River</code>"
    f = db.resumen_equipo(" ".join(args))
    if not f:
        return "No encontré ese equipo."
    pj = f["pj"] or 1
    return ("<b>{}</b>\n<pre>{} partidos cargados\n"
            "remates          {:>4}  ({:.1f} por partido)\n"
            "remates al arco  {:>4}  ({:.1f} por partido)\n"
            "faltas recibidas {:>4}  ({:.1f} por partido)\n"
            "faltas cometidas {:>4}  ({:.1f} por partido)\n"
            "atajadas         {:>4}</pre>".format(
                esc(f["equipo"]), f["pj"],
                f["remates"], f["remates"] / pj,
                f["remates_arco"], f["remates_arco"] / pj,
                f["faltas_recibidas"], f["faltas_recibidas"] / pj,
                f["faltas_cometidas"], f["faltas_cometidas"] / pj,
                f["atajadas"])) + ("\n<i>Tiros al arco no disponibles con esta fuente.</i>"
                                  if _solo_pitch_sin_arco(db) else "")


def _estado(db, extra=""):
    e = db.estado()
    return ("<pre>partidos en base   {}\n"
            "con estadísticas   {}\n"
            "jugadores          {}\n"
            "último partido     {}</pre>{}".format(
                e["partidos"], e["con_stats"], e["jugadores"],
                e["ultimo"] or "-", extra))


def responder(db, chat_id, texto, info_base=""):
    """Devuelve el texto de respuesta, o None si no hay que contestar."""
    texto = (texto or "").strip()
    if not texto.startswith("/"):
        return None

    if config.CHATS_PERMITIDOS and chat_id not in config.CHATS_PERMITIDOS:
        return "Bot privado. Tu chat_id es <code>{}</code>".format(chat_id)

    partes = re.split(r"\s+", texto)
    cmd = partes[0].lower().split("@")[0].lstrip("/")
    args = partes[1:]

    if cmd in ("start", "ayuda", "help"):
        extra = ""
        if not config.CHATS_PERMITIDOS:
            extra = ("\n\n<i>Tu chat_id: <code>{}</code> — cargalo en la "
                     "variable CHATS_PERMITIDOS para dejar el bot privado.</i>"
                     .format(chat_id))
        panel = ("\n\n<b>Scout Analyzer:</b> " + config.PUBLIC_URL + "/scout") if config.PUBLIC_URL else ""
        return AYUDA + extra + panel

    if db is None:
        return ("Todavía no hay base de datos cargada.\n"
                "Corré el workflow <b>ingesta</b> en GitHub y probá de nuevo "
                "en unos minutos.")

    if cmd == "calidad":
        return reporte_calidad(db)

    if cmd in ("picks", "pronosticos"):
        return responder_picks()

    if cmd == "cruce":
        # /cruce remates 3 Ángel Correa | Instituto 10
        entrada = " ".join(args)
        # Se puede separar con | o con "vs", más fácil de teclear en móvil.
        if "|" in entrada:
            izquierda, derecha = entrada.split("|", 1)
        else:
            partes_vs = re.split(r"\s+vs\.?\s+", entrada, maxsplit=1,
                                  flags=re.IGNORECASE)
            if len(partes_vs) != 2:
                return ("Usá <code>/cruce remates 3 Ángel Correa vs Instituto 10</code>. "
                        "Separá jugador y rival con la palabra vs")
            izquierda, derecha = partes_vs
        tokens = izquierda.strip().split()
        if len(tokens) < 3 or not tokens[1].isdigit():
            return "Indicá una métrica, una línea numérica y el jugador antes de |"
        metrica, umbral = tokens[0].lower(), int(tokens[1])
        jugador = " ".join(tokens[2:])
        derecha = derecha.strip().split()
        ventana = 10
        if derecha and derecha[-1] in ("5", "10"):
            ventana = int(derecha.pop())
        rival = " ".join(derecha)
        if not rival:
            return "Falta el nombre del rival después de |"
        return informe_cruce(db, metrica, umbral, jugador, rival, ventana)

    if cmd == "rival":
        if not args:
            return "Usá <code>/rival remates Instituto 5</code>"
        metrica = args[0].lower()
        restantes = args[1:]
        cantidad = 5
        if restantes and restantes[-1] in ("5", "10"):
            cantidad = int(restantes.pop())
        equipo = " ".join(restantes).strip()
        if not equipo:
            return "Falta el nombre del equipo. Ejemplo: /rival remates Instituto 5"
        return reporte_rival(db, metrica, equipo, cantidad)

    if cmd in ("historial", "linea"):
        # /historial remates Ángel Correa 10
        # /linea remates 3 Ángel Correa 10
        if not args:
            return ("Usá <code>/historial remates Ángel Correa 10</code> "
                    "o <code>/linea remates 3 Ángel Correa 10</code>")
        metrica = args[0].lower()
        restantes = args[1:]
        umbral = None
        if cmd == "linea":
            if not restantes or not restantes[0].isdigit():
                return "Indicá un número para la línea. Ejemplo: /linea remates 3 Ángel Correa 10"
            umbral = int(restantes.pop(0))
        cantidad = 10
        if restantes and restantes[-1] in ("5", "10"):
            cantidad = int(restantes.pop())
        nombre = " ".join(restantes).strip()
        if not nombre:
            return "Falta el nombre del jugador."
        return historial(db, metrica, nombre, cantidad, umbral)

    if cmd in METRICAS:
        return _ranking(db, cmd, args)
    if cmd == "jugador":
        return _jugador(db, args)
    if cmd == "equipo":
        return _equipo(db, args)
    if cmd in ("estado", "actualizar"):
        return _estado(db, info_base)
    return "No conozco ese comando. Probá /ayuda"
