"""Auditoría de datos ausentes; nunca confunde nulos con ceros reales."""
import html


def reporte_calidad(db):
    total = db.con.execute("""
        SELECT COUNT(*) FROM stats_jugador WHERE minutos > 0
    """).fetchone()[0]
    partidos = db.con.execute(
        "SELECT COUNT(*) FROM partidos WHERE procesado=1").fetchone()[0]
    if not total:
        return "Todavía no hay actuaciones con minutos registrados."
    etiquetas = (
        ("remates", "Remates totales"),
        ("faltas_recibidas", "Faltas recibidas"),
        ("faltas_cometidas", "Faltas cometidas"),
        ("atajadas", "Atajadas*"),
    )
    lineas = ["<b>Auditoría de cobertura estadística</b>",
              "{} partidos · {} actuaciones con minutos".format(partidos, total),
              ""]
    for clave, titulo in etiquetas:
        cubiertos = db.con.execute("""
            SELECT COUNT(*) FROM cobertura_stats c
            JOIN stats_jugador s ON s.fixture_id=c.fixture_id
                                  AND s.jugador_id=c.jugador_id
            WHERE c.metrica=? AND s.minutos>0
        """, (clave,)).fetchone()[0]
        lineas.append("• {}: {}/{} ({:.1f}%)".format(
            html.escape(titulo), cubiertos, total, 100 * cubiertos / total))
    lineas.extend([
        "",
        "<i>*Atajadas solo es aplicable a arqueros: su porcentaje "
        "sobre todos los jugadores no es una medida de calidad comparable.</i>",
        "<i>Sin cobertura verificada NO significa valor cero. "
        "Los picks automáticos exigen historia y datos del rival suficientes.</i>",
    ])
    return "\n".join(lineas)
