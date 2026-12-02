"""Análisis descriptivo de métricas registradas en adversarios de un equipo."""
import html

from futbol_db import METRICAS

ADMITIDAS = {"remates", "faltas", "cometidas"}


def reporte_rival(db, metrica, nombre, cantidad=5):
    if metrica not in ADMITIDAS:
        return ("Para rivales se admiten remates, faltas (recibidas) "
                "y cometidas; los tiros al arco aún no tienen cobertura.")
    if cantidad not in (5, 10):
        return "Elegí 5 o 10 partidos."
    equipo, partidos = db.rivales_concedidos(nombre, metrica, cantidad)
    if equipo is None:
        return "No encontré ese equipo en la base."
    nombre_equipo = html.escape(equipo["nombre"])
    titulo = html.escape(METRICAS[metrica][1].lower())
    if not partidos:
        return ("<b>{}</b>: todavía no hay partidos con {} "
                "de adversarios verificadas. No se cuentan ceros sin cobertura."
                .format(nombre_equipo, titulo))
    valores = [p["valor"] for p in partidos]
    lineas = [
        "<b>{}</b> — {} de adversarios registrados".format(nombre_equipo, titulo),
        "<i>{} encuentros con cobertura (solicitados: {})</i>".format(
            len(partidos), cantidad),
    ]
    for partido in partidos:
        lineas.append("• {} vs. {}: <b>{}</b> · datos de {}/{} jugadores".format(
            html.escape(partido["fecha"]),
            html.escape(partido["rival"] or "rival"),
            partido["valor"], partido["cubiertos"], partido["participantes"]))
    lineas.append("")
    lineas.append("Media registrada: <b>{:.2f}</b> por partido".format(
        sum(valores) / len(valores)))
    cobertura_completa = all(p["cubiertos"] == p["participantes"]
                             for p in partidos)
    if not cobertura_completa:
        lineas.append("<i>⚠️ Cobertura parcial de jugadores: estos valores "
                      "son mínimos registrados, NO totales definitivos "
                      "concedidos por el equipo.</i>")
    if len(partidos) < 5:
        lineas.append("<i>Muestra muy pequeña: no permite predecir "
                      "el próximo encuentro.</i>")
    else:
        lineas.append("<i>Datos descriptivos, no una estimación "
                      "de probabilidad de apuesta.</i>")
    return "\n".join(lineas)
