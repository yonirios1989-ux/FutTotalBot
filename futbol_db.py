# -*- coding: utf-8 -*-
"""
Capa de base de datos. SQLite, sin dependencias externas.
Guarda partidos, estadisticas por jugador y el consumo de cuota.
"""

import sqlite3
import datetime

ESQUEMA = """
CREATE TABLE IF NOT EXISTS partidos (
    fixture_id       INTEGER PRIMARY KEY,
    liga_id          INTEGER NOT NULL,
    temporada        INTEGER,
    fecha            TEXT,
    local            TEXT,
    visitante        TEXT,
    goles_local      INTEGER,
    goles_visitante  INTEGER,
    estado           TEXT,
    procesado        INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS ix_partidos_pendientes
    ON partidos (procesado, liga_id);

CREATE TABLE IF NOT EXISTS stats_jugador (
    fixture_id        INTEGER NOT NULL,
    jugador_id        INTEGER NOT NULL,
    jugador           TEXT,
    equipo_id         INTEGER,
    equipo            TEXT,
    posicion          TEXT,
    minutos           INTEGER NOT NULL DEFAULT 0,
    remates           INTEGER NOT NULL DEFAULT 0,
    remates_arco      INTEGER NOT NULL DEFAULT 0,
    atajadas          INTEGER NOT NULL DEFAULT 0,
    goles_recibidos   INTEGER NOT NULL DEFAULT 0,
    faltas_recibidas  INTEGER NOT NULL DEFAULT 0,
    faltas_cometidas  INTEGER NOT NULL DEFAULT 0,
    goles             INTEGER NOT NULL DEFAULT 0,
    asistencias       INTEGER NOT NULL DEFAULT 0,
    rating            REAL,
    PRIMARY KEY (fixture_id, jugador_id)
);

CREATE INDEX IF NOT EXISTS ix_stats_jugador ON stats_jugador (jugador_id);
CREATE INDEX IF NOT EXISTS ix_stats_equipo  ON stats_jugador (equipo_id);

-- Cobertura comprobada por partido/jugador/métrica. Los valores ausentes NO son ceros.
CREATE TABLE IF NOT EXISTS cobertura_stats (
    fixture_id INTEGER NOT NULL,
    jugador_id INTEGER NOT NULL,
    metrica TEXT NOT NULL,
    PRIMARY KEY (fixture_id, jugador_id, metrica)
);
CREATE INDEX IF NOT EXISTS ix_cobertura_metrica ON cobertura_stats(metrica, jugador_id);

CREATE TABLE IF NOT EXISTS cuota (
    dia     TEXT PRIMARY KEY,
    usados  INTEGER NOT NULL DEFAULT 0
);
"""

# Metricas disponibles para rankear.
# clave -> (columna sql, titulo para mostrar)
METRICAS = {
    "remates":  ("remates",          "Remates"),
    "arco":     ("remates_arco",     "Remates al arco"),
    "atajadas": ("atajadas",         "Atajadas"),
    "faltas":   ("faltas_recibidas", "Faltas recibidas"),
    "cometidas":("faltas_cometidas", "Faltas cometidas"),
    "goles":    ("goles",            "Goles"),
}


def _hoy():
    return datetime.date.today().isoformat()


class DB:
    def __init__(self, path):
        self.con = sqlite3.connect(path, timeout=30)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.executescript(ESQUEMA)
        self.con.commit()

    def cerrar(self):
        # deja el WAL adentro del archivo, asi el .db que se commitea
        # a git ya trae todo y no depende de los archivos -wal / -shm
        try:
            self.con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass
        self.con.close()

    # ---------------- cuota ----------------

    def usados_hoy(self):
        fila = self.con.execute(
            "SELECT usados FROM cuota WHERE dia = ?", (_hoy(),)
        ).fetchone()
        return fila["usados"] if fila else 0

    def sumar_request(self, n=1):
        self.con.execute(
            "INSERT INTO cuota (dia, usados) VALUES (?, ?) "
            "ON CONFLICT(dia) DO UPDATE SET usados = usados + ?",
            (_hoy(), n, n),
        )
        self.con.commit()

    # ---------------- partidos ----------------

    def guardar_partido(self, p):
        """p: dict con las claves del esquema. No pisa 'procesado'."""
        self.con.execute(
            """INSERT INTO partidos
               (fixture_id, liga_id, temporada, fecha, local, visitante,
                goles_local, goles_visitante, estado)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(fixture_id) DO UPDATE SET
                 goles_local     = excluded.goles_local,
                 goles_visitante = excluded.goles_visitante,
                 estado          = excluded.estado""",
            (p["fixture_id"], p["liga_id"], p["temporada"], p["fecha"],
             p["local"], p["visitante"], p["goles_local"],
             p["goles_visitante"], p["estado"]),
        )
        self.con.commit()

    def pendientes(self, liga_id=None, limite=None):
        sql = "SELECT * FROM partidos WHERE procesado = 0"
        args = []
        if liga_id:
            sql += " AND liga_id = ?"
            args.append(liga_id)
        sql += " ORDER BY fecha DESC"
        if limite:
            sql += " LIMIT ?"
            args.append(limite)
        return self.con.execute(sql, args).fetchall()

    def marcar_procesado(self, fixture_id):
        self.con.execute(
            "UPDATE partidos SET procesado = 1 WHERE fixture_id = ?",
            (fixture_id,),
        )
        self.con.commit()

    # ---------------- stats ----------------

    def guardar_stats(self, filas):
        self.con.executemany(
            """INSERT INTO stats_jugador
               (fixture_id, jugador_id, jugador, equipo_id, equipo, posicion,
                minutos, remates, remates_arco, atajadas, goles_recibidos,
                faltas_recibidas, faltas_cometidas, goles, asistencias, rating)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(fixture_id, jugador_id) DO UPDATE SET
                 minutos          = excluded.minutos,
                 remates          = excluded.remates,
                 remates_arco     = excluded.remates_arco,
                 atajadas         = excluded.atajadas,
                 goles_recibidos  = excluded.goles_recibidos,
                 faltas_recibidas = excluded.faltas_recibidas,
                 faltas_cometidas = excluded.faltas_cometidas,
                 goles            = excluded.goles,
                 asistencias      = excluded.asistencias,
                 rating           = excluded.rating""",
            filas,
        )
        self.con.commit()

    def guardar_cobertura(self, filas):
        """(fixture_id, jugador_id, metrica); solo valores realmente presentes."""
        self.con.executemany(
            "INSERT OR IGNORE INTO cobertura_stats "
            "(fixture_id, jugador_id, metrica) VALUES (?,?,?)", filas)
        self.con.commit()

    def tiene_cobertura(self, fixture_id):
        return self.con.execute(
            "SELECT 1 FROM cobertura_stats WHERE fixture_id=? LIMIT 1",
            (fixture_id,)).fetchone() is not None

    def partidos_jugador(self, nombre, metrica, limite=10):
        """Partidos con la métrica verificada, ordenados por fecha real.

        No convierte métricas ausentes en cero. Descarta participaciones de
        menos de 1 minuto. La identidad se resuelve por jugador_id.
        """
        if metrica not in METRICAS or metrica == "arco":
            raise ValueError("Métrica sin cobertura verificada")
        columna = METRICAS[metrica][0]
        jugador = self.con.execute("""
            SELECT jugador_id, MAX(jugador) AS nombre, SUM(minutos) AS minutos
              FROM stats_jugador
             WHERE jugador LIKE ?
             GROUP BY jugador_id ORDER BY minutos DESC LIMIT 1
        """, ("%" + nombre + "%",)).fetchone()
        if jugador is None:
            return None, []
        filas = self.con.execute("""
            SELECT p.fecha, p.local, p.visitante, p.liga_id, s.equipo,
                   s.minutos, s.{col} AS valor
              FROM stats_jugador s
              JOIN partidos p ON p.fixture_id=s.fixture_id
              JOIN cobertura_stats c ON c.fixture_id=s.fixture_id
                AND c.jugador_id=s.jugador_id AND c.metrica=?
             WHERE s.jugador_id=? AND s.minutos > 0
             ORDER BY p.fecha DESC, p.fixture_id DESC LIMIT ?
        """.format(col=columna),
            (metrica, jugador["jugador_id"], limite)).fetchall()
        return jugador, filas

    def rivales_concedidos(self, equipo_texto, metrica, limite=5):
        """Estadísticas del equipo contrario en partidos del equipo solicitado.

        El denominador de cobertura son los jugadores del rival con minutos;
        no se consideran ceros los campos ausentes. La suma de estadísticas
        cubiertas puede ser parcial si la API omitió datos individuales.
        """
        if metrica not in ("remates", "faltas", "cometidas"):
            raise ValueError("Métrica de rival no admitida")
        if limite not in (5, 10):
            raise ValueError("Cantidad de partidos no admitida")
        equipo = self.con.execute("""
            SELECT equipo_id, MAX(equipo) AS nombre, COUNT(DISTINCT fixture_id) AS pj
              FROM stats_jugador WHERE equipo LIKE ?
             GROUP BY equipo_id ORDER BY pj DESC LIMIT 1
        """, ("%" + equipo_texto + "%",)).fetchone()
        if equipo is None:
            return None, []
        columna = METRICAS[metrica][0]
        # La cobertura de PitchAPI se guarda por nombre de columna SQL,
        # no por el alias del comando /rival.
        clave_cobertura = columna
        partidos = self.con.execute("""
            SELECT p.fixture_id, p.fecha, p.local, p.visitante
              FROM partidos p
              JOIN stats_jugador local ON local.fixture_id=p.fixture_id
             WHERE local.equipo_id=?
             GROUP BY p.fixture_id
             ORDER BY p.fecha DESC, p.fixture_id DESC
        """, (equipo["equipo_id"],)).fetchall()
        disponibles = []
        for p in partidos:
            resultado = self.con.execute("""
                SELECT COUNT(*) AS participantes,
                       SUM(CASE WHEN c.metrica IS NOT NULL THEN 1 ELSE 0 END) AS cubiertos,
                       SUM(CASE WHEN c.metrica IS NOT NULL THEN s.{col}
                                ELSE 0 END) AS valor
                  FROM stats_jugador s
                  LEFT JOIN cobertura_stats c
                    ON c.fixture_id=s.fixture_id AND c.jugador_id=s.jugador_id
                   AND c.metrica=?
                 WHERE s.fixture_id=? AND s.equipo_id<>? AND s.minutos>0
            """.format(col=columna), (clave_cobertura, p["fixture_id"],
                                     equipo["equipo_id"])).fetchone()
            if not resultado or not resultado["cubiertos"]:
                continue
            nombre = equipo["nombre"]
            rival = p["visitante"] if p["local"] == nombre else p["local"]
            disponibles.append({
                "fecha": p["fecha"], "rival": rival,
                "valor": resultado["valor"],
                "cubiertos": resultado["cubiertos"],
                "participantes": resultado["participantes"],
            })
            if len(disponibles) >= limite:
                break
        return equipo, disponibles

    # ---------------- consultas ----------------

    def ranking(self, metrica, liga_id=None, limite=10,
                minutos_minimos=270, por_90=False):
        """Devuelve el top de jugadores para una metrica."""
        col, titulo = METRICAS[metrica]
        orden = ("SUM(s.{0}) * 90.0 / NULLIF(SUM(s.minutos), 0)".format(col)
                 if por_90 else "SUM(s.{0})".format(col))

        sql = """
            SELECT s.jugador                AS jugador,
                   s.equipo                 AS equipo,
                   COUNT(DISTINCT s.fixture_id) AS pj,
                   SUM(s.minutos)           AS minutos,
                   SUM(s.{col})             AS total,
                   SUM(s.{col}) * 90.0 / NULLIF(SUM(s.minutos), 0) AS p90
            FROM stats_jugador s
            JOIN partidos p ON p.fixture_id = s.fixture_id
            WHERE 1 = 1
        """.format(col=col)
        args = []
        if liga_id:
            sql += " AND p.liga_id = ?"
            args.append(liga_id)
        sql += """
            GROUP BY s.jugador_id
            HAVING SUM(s.minutos) >= ? AND SUM(s.{col}) > 0
            ORDER BY {orden} DESC
            LIMIT ?
        """.format(col=col, orden=orden)
        args.extend([minutos_minimos, limite])
        return titulo, self.con.execute(sql, args).fetchall()

    def buscar_jugador(self, texto, limite=3):
        return self.con.execute(
            """SELECT s.jugador_id, s.jugador,
                      MAX(s.equipo) AS equipo,
                      COUNT(DISTINCT s.fixture_id) AS pj,
                      SUM(s.minutos) AS minutos,
                      SUM(s.remates) AS remates,
                      SUM(s.remates_arco) AS remates_arco,
                      SUM(s.atajadas) AS atajadas,
                      SUM(s.faltas_recibidas) AS faltas_recibidas,
                      SUM(s.faltas_cometidas) AS faltas_cometidas,
                      SUM(s.goles) AS goles,
                      AVG(s.rating) AS rating
               FROM stats_jugador s
               WHERE s.jugador LIKE ?
               GROUP BY s.jugador_id
               ORDER BY SUM(s.minutos) DESC
               LIMIT ?""",
            ("%" + texto + "%", limite),
        ).fetchall()

    def resumen_equipo(self, texto):
        return self.con.execute(
            """SELECT MAX(s.equipo) AS equipo,
                      COUNT(DISTINCT s.fixture_id) AS pj,
                      SUM(s.remates) AS remates,
                      SUM(s.remates_arco) AS remates_arco,
                      SUM(s.atajadas) AS atajadas,
                      SUM(s.faltas_recibidas) AS faltas_recibidas,
                      SUM(s.faltas_cometidas) AS faltas_cometidas
               FROM stats_jugador s
               WHERE s.equipo LIKE ?
               GROUP BY s.equipo_id
               ORDER BY pj DESC
               LIMIT 1""",
            ("%" + texto + "%",),
        ).fetchone()

    def estado(self):
        fila = self.con.execute(
            """SELECT COUNT(*) AS total,
                      SUM(procesado) AS con_stats,
                      MAX(fecha) AS ultimo
               FROM partidos"""
        ).fetchone()
        jugadores = self.con.execute(
            "SELECT COUNT(DISTINCT jugador_id) AS n FROM stats_jugador"
        ).fetchone()["n"]
        return {
            "partidos": fila["total"] or 0,
            "con_stats": fila["con_stats"] or 0,
            "ultimo": fila["ultimo"],
            "jugadores": jugadores or 0,
            "usados_hoy": self.usados_hoy(),
        }
