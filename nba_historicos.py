"""NBA historical statistics, descriptive only. Optional nba_api dependency."""
import argparse
import datetime as dt
import json
import math
import statistics
import time

METRICS = {"puntos": ("PTS",), "rebotes": ("REB",), "asistencias": ("AST",),
           "triples": ("FG3M",), "tiros_libres": ("FTM",), "robos": ("STL",),
           "tapones": ("BLK",), "pra": ("PTS", "REB", "AST"),
           "perdidas": ("TOV",), "faltas": ("PF",)}

def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) and n >= 0 else None
    except (TypeError, ValueError):
        return None

def game_date(value):
    for fmt in ("%b %d, %Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(str(value), fmt).date()
        except ValueError:
            pass
    raise ValueError("Fecha de partido no reconocida")

def summarize(rows, metric, threshold, cutoff, side="over"):
    if metric not in METRICS or side not in ("over", "under") or number(threshold) is None:
        raise ValueError("Mercado, linea o direccion invalida")
    threshold = float(threshold)
    unique = {}
    for row in rows:
        date = game_date(row["GAME_DATE"])
        if date >= cutoff:
            continue
        game_id = str(row["Game_ID"])
        if game_id in unique and unique[game_id][1] != row:
            raise ValueError("Partido duplicado con datos contradictorios")
        unique[game_id] = (date, row)
    ordered = sorted(unique.values(), key=lambda item: item[0], reverse=True)
    report = {}
    for window in (5, 10, 20, 50):
        sample = ordered[:window]
        values, minutes = [], []
        for _, row in sample:
            m = number(row.get("MIN"))
            parts = [number(row.get(k)) for k in METRICS[metric]]
            if m is None or m == 0 or any(p is None for p in parts):
                continue
            values.append(sum(parts))
            minutes.append(m)
        hits = sum(v > threshold if side == "over" else v < threshold for v in values)
        pushes = sum(v == threshold for v in values)
        settled = len(values) - pushes
        report[str(window)] = {
            "requested": window, "available": len(sample), "valid": len(values),
            "missing": len(sample)-len(values), "hits": hits, "pushes": pushes,
            "frequency": hits/settled if settled else None,
            "mean": statistics.mean(values) if values else None,
            "mean_minutes": statistics.mean(minutes) if minutes else None,
            "values_newest_first": values,
        }
    return report

def fetch(player_id, seasons):
    from nba_api.stats.endpoints.playergamelog import PlayerGameLog
    rows = []
    for season in dict.fromkeys(seasons):
        # Retry transient network failures only; never return partial seasons.
        from requests.exceptions import Timeout, ConnectionError
        for attempt in range(3):
            try:
                data = PlayerGameLog(player_id=player_id, season=season,
                                     season_type_all_star="Regular Season", timeout=30)
                break
            except (Timeout, ConnectionError) as exc:
                if attempt == 2:
                    raise RuntimeError("Proveedor NBA no disponible; no se generan estadisticas") from exc
                time.sleep(2 ** attempt)
        frames = data.get_data_frames()
        season_rows = frames[0].to_dict("records") if frames else []
        if not season_rows:
            raise RuntimeError(f"Proveedor sin registros para {season}; historial incompleto")
        rows.extend(season_rows)
    if not rows:
        raise RuntimeError("Proveedor sin registros; no se generan estadisticas")
    return rows

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--player-id", type=int, required=True)
    p.add_argument("--season", action="append", required=True)
    p.add_argument("--metric", choices=METRICS, required=True)
    p.add_argument("--line", type=float, required=True)
    p.add_argument("--side", choices=("over", "under"), default="over")
    p.add_argument("--cutoff", type=dt.date.fromisoformat, required=True)
    a = p.parse_args()
    report = summarize(fetch(a.player_id, a.season), a.metric, a.line, a.cutoff, a.side)
    print(json.dumps({"source":"nba_api/PlayerGameLog", "player_id":a.player_id,
                      "metric":a.metric, "line":a.line, "side":a.side,
                      "cutoff":str(a.cutoff), "windows":report,
                      "warning":"Frecuencias descriptivas, no probabilidades predictivas"},
                     ensure_ascii=False, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
