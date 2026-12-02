"""Cruce descriptivo de rendimiento individual y datos rivales observados."""
import html

from futbol_db import METRICAS

ADMITIDAS = {"remates", "faltas", "cometidas"}


def informe(db, metrica, umbral, jugador_texto, rival_texto, ventana=10):
    if metrica not in ADMITIDAS:
        return ("Para el cruce se admiten remates, faltas recibidas y cometidas. "
                "Las atajadas y los tiros al arco requieren otra comparación.")
    if not 1 <= umbral <= 20:
        return "La línea debe estar entre 1 y 20."
    if ventana not in (5, 10):
        return "Elegí 5 o 10 partidos."
    jugador, actuaciones = db.partidos_jugador(jugador_texto, metrica, ventana)
    if jugador is None:
        return "No encontré al jugador. Probá con su nombre completo."
    equipo, rivales = db.rivales_concedidos(rival_texto, metrica, ventana)
    if equipo is None:
        return "No encontré al equipo rival."
    nombre_j = html.escape(jugador["nombre"])
    nombre_e = html.escape(equipo["nombre"])
    titulo = html.escape(METRICAS[metrica][1].lower())
    salida = [
        "<b>Cruce: {} vs. {}</b>".format(nombre_j, nombre_e),
        "<i>{} · línea {}+ · últimos {} solicitados</i>".format(
            titulo, umbral, ventana), "",
    ]
    if actuaciones:
        valores = [f["valor"] for f in actuaciones]
        aciertos = sum(v >= umbral for v in valores)
        salida.append("<b>Jugador</b>: {} partidos verificados".format(len(valores)))
        salida.append("• Media: {:.2f} por partido".format(sum(valores) / len(valores)))
        salida.append("• {}+: {}/{} ({:.0f}% observado)".format(
            umbral, aciertos, len(valores), aciertos * 100 / len(valores)))
        salida.append("• Serie reciente: {}".format(", ".join(str(v) for v in valores)))
    else:
        salida.append("<b>Jugador:</b> sin partidos con métrica verificada.")
    salida.append("")
    if rivales:
        cubiertos = sum(p["cubiertos"] for p in rivales)
        participantes = sum(p["participantes"] for p in rivales)
        ratio = 100 * cubiertos / participantes if participantes else 0
        media = sum(p["valor"] for p in rivales) / len(rivales)
        salida.append("<b>Rival: {}</b>".format(nombre_e))
        salida.append("• {} encuentros con cobertura".format(len(rivales)))
        salida.append("• Media mínima registrada por sus adversarios: {:.2f}".format(media))
        salida.append("• Cobertura de jugadores rivales: {}/{} ({:.0f}%)".format(
            cubiertos, participantes, ratio))
        salida.append("• Valores: {}".format(", ".join(str(p["valor"]) for p in rivales)))
        if cubiertos < participantes:
            salida.append("<i>⚠️ Cobertura incompleta: la media es un mínimo "
                          "registrado, no el total concedido.</i>")
    else:
        salida.append("<b>Rival:</b> no hay partidos con esa métrica verificable.")
    salida.extend([
        "",
        "<i>Control de calidad: datos insuficientes para estimar una "
        "probabilidad o ventaja sobre una cuota. Cruce descriptivo; "
        "no es un pronóstico.</i>"
    ])
    if actuaciones and len(actuaciones) < 5:
        salida.append("<i>⚠️ Menos de cinco actuaciones del jugador.</i>")
    return "\n".join(salida)
