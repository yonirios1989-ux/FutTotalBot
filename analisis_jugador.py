"""Consultas descriptivas de últimas actuaciones; no pronostica probabilidades."""
import html

from futbol_db import METRICAS

ANALIZABLES = {"remates", "atajadas", "faltas", "cometidas"}


def historial(db, metrica, nombre, cantidad=10, linea=None):
    if metrica not in ANALIZABLES:
        return ("Métrica no disponible. Usá remates, atajadas, faltas "
                "(recibidas) o cometidas.")
    if cantidad not in (5, 10):
        return "Elegí una ventana de 5 o 10 partidos."
    if linea is not None and not 1 <= linea <= 20:
        return "La línea debe estar entre 1 y 20 eventos."
    jugador, filas = db.partidos_jugador(nombre, metrica, cantidad)
    if jugador is None:
        return "No encontré a ese jugador. Probá con nombre y apellido."
    titulo = METRICAS[metrica][1]
    nombre_jugador = html.escape(jugador["nombre"] or nombre)
    if not filas:
        return ("<b>{}</b> — {}\nSin partidos con esta métrica verificada. "
                "La base histórica se está ampliando; los valores ausentes "
                "no se contabilizan como cero.").format(nombre_jugador, titulo)
    valores = [f["valor"] for f in filas]
    total = sum(valores)
    minutos = sum(f["minutos"] for f in filas)
    promedio = total / len(filas)
    por_90 = total * 90 / minutos if minutos else 0
    lineas = [
        "<b>{}</b> — {}".format(nombre_jugador, html.escape(titulo)),
        "<i>Últimos {} partidos con dato verificado (solicitados: {})</i>".format(
            len(filas), cantidad),
    ]
    for f in filas:
        rival = f["visitante"] if f["equipo"] == f["local"] else f["local"]
        linea_partido = ("• <b>{}</b> vs. {}: <b>{}</b> ({} min)").format(
            html.escape(f["fecha"]), html.escape(rival or "?"),
            f["valor"], f["minutos"])
        lineas.append(linea_partido)
    lineas.append("")
    lineas.append("Media: <b>{:.2f}</b> por partido · <b>{:.2f}</b> por 90'".format(
        promedio, por_90))
    if linea is None:
        lineas.append("Frecuencia por línea (al menos N):")
        for umbral in (1, 2, 3, 4, 5):
            aciertos = sum(v >= umbral for v in valores)
            lineas.append("  {}+: <b>{}/{}</b> ({:.0f}%)".format(
                umbral, aciertos, len(filas), aciertos * 100 / len(filas)))
    else:
        aciertos = sum(v >= linea for v in valores)
        lineas.append("<b>Línea {}+:</b> {}/{} ({:.0f}%)".format(
            linea, aciertos, len(filas), aciertos * 100 / len(filas)))
    if len(filas) < cantidad:
        lineas.append("<i>Hay menos de {} partidos con cobertura "
                      "estadística. No se imputan resultados faltantes.</i>".format(
                          cantidad))
    if len(filas) < 5:
        lineas.append("<i>⚠️ Muestra muy pequeña: frecuencia histórica "
                      "descriptiva, no probabilidad estimada de la próxima apuesta.</i>")
    else:
        lineas.append("<i>Frecuencia observada, no garantía ni probabilidad "
                      "predictiva.</i>")
    return "\n".join(lineas)
