"""Independent connectivity diagnostics; no credentials in output."""
import json
import os
import time
import urllib.request
import urllib.error

def probe(url, validate, headers=None):
    for attempt in range(2):
        try:
            request = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.load(response)
            return {"status": "ok", "records": validate(data)}
        except urllib.error.HTTPError as exc:
            if exc.code not in (500, 502, 503, 504):
                return {"status": "failed", "http": exc.code}
            error = {"status": "failed", "http": exc.code}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            error = {"status": "failed", "error": type(exc).__name__}
        if attempt == 0:
            time.sleep(3)
    return error

def boxscore(data):
    game = data["game"]
    if game["gameId"] != "0022000181" or game["gameStatus"] != 3:
        raise ValueError("Unexpected game")
    players = game["homeTeam"]["players"] + game["awayTeam"]["players"]
    valid = [p for p in players if p.get("played") == "1" and
             isinstance(p.get("statistics", {}).get("points"), (int, float))]
    if not valid:
        raise ValueError("No valid players")
    return len(valid)

def bdl(data):
    records = data["data"]
    if not isinstance(records, list) or not records:
        raise ValueError("Empty data")
    return len(records)

if __name__ == "__main__":
    results = {"nba_cdn": probe(
        "https://cdn.nba.com/static/json/liveData/boxscore/boxscore_0022000181.json",
        boxscore)}
    key = os.environ.get("BALLDONTLIE_API_KEY")
    results["balldontlie"] = probe(
        "https://api.balldontlie.io/v1/box_scores?date=2024-02-07",
        bdl, {"Authorization": key}) if key else {"status": "missing_key"}
    print(json.dumps(results, indent=2))
    if not any(r["status"] == "ok" for r in results.values()):
        raise SystemExit(1)
