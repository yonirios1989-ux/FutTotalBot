"""BALLDONTLIE catalog client. No paid endpoints or secret logging."""
import os
import json
import urllib.request
import urllib.parse

BASE = "https://api.balldontlie.io/v1/"

def catalog(resource, params=None, max_pages=10):
    if resource not in ("teams", "players", "games"):
        raise ValueError("Unsupported catalog")
    if not 1 <= max_pages <= 100:
        raise ValueError("Invalid page limit")
    key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Missing API key")
    query = dict(params or {})
    query.setdefault("per_page", 25)
    rows = []
    seen = set()
    for _ in range(max_pages):
        url = BASE + resource + "?" + urllib.parse.urlencode(query, doseq=True)
        request = urllib.request.Request(url, headers={"Authorization": key})
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.load(response)
        data = payload["data"]
        if not isinstance(data, list):
            raise ValueError("Invalid response")
        rows.extend(data)
        cursor = payload.get("meta", {}).get("next_cursor")
        if cursor is None:
            return {"data": rows, "complete": True}
        if cursor in seen:
            raise ValueError("Repeated pagination cursor")
        seen.add(cursor)
        query["cursor"] = cursor
    return {"data": rows, "complete": False}

if __name__ == "__main__":
    for resource in ("teams", "players", "games"):
        result = catalog(resource, {"per_page": 1}, max_pages=1)
        print(resource, len(result["data"]), "complete:", result["complete"])
        if not result["data"]:
            raise SystemExit(1)
