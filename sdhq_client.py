import json
import os
import urllib.request
import urllib.error
import re

class ProviderError(RuntimeError): pass

def request(sport, endpoint, payload=None):
    if sport not in ("nba","soccer") or not re.fullmatch(r"[a-z][a-z0-9_]*",endpoint):
        raise ValueError("Invalid endpoint")
    key=os.environ.get("SDHQ_API_KEY","").strip()
    if not key: raise ProviderError("Missing SDHQ_API_KEY")
    req=urllib.request.Request("https://api.sportsdatahq.com/v1/"+sport+"/"+endpoint,
        data=json.dumps(payload or {}).encode(),
        headers={"x-api-key":key,"content-type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=20) as response:
            body=json.load(response)
            credits=response.headers.get("x-credits-used")
    except urllib.error.HTTPError as exc:
        raise ProviderError("Provider HTTP "+str(exc.code)) from None
    if not isinstance(body,dict) or "data" not in body:
        raise ProviderError("Unexpected response schema")
    return {"data":body["data"],"credits_used":credits}

if __name__=="__main__":
    for sport in ("nba","soccer"):
        result=request(sport,"get_standings")
        if not result["data"]: raise ProviderError("Empty standings")
        print(sport,"OK",result["credits_used"])
