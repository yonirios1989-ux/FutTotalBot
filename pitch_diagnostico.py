"""Diagnóstico seguro de PitchAPI: no imprime datos secretos ni cambia la base."""
import datetime
import json
import os
import urllib.request
import urllib.error

BASE = "https://api.pitchapi.dev/v1"

def consultar(ruta):
    solicitud = urllib.request.Request(BASE + ruta, headers={
        "X-API-KEY": os.environ["PITCH_API_KEY"],
        "Accept": "application/json"
    })
    try:
        with urllib.request.urlopen(solicitud, timeout=30) as respuesta:
            documento = json.loads(respuesta.read())
    except urllib.error.HTTPError as error:
        try:
            codigo = json.loads(error.read()).get("error", {}).get("code", "ERROR")
        except Exception:
            codigo = "ERROR"
        raise RuntimeError("PitchAPI HTTP {}: {}".format(error.code, codigo)) from None
    if "error" in documento:
        raise RuntimeError("PitchAPI: " + documento["error"].get("code", "ERROR"))
    return documento["data"]

def main():
    if not os.getenv("PITCH_API_KEY"):
        raise SystemExit("Falta el secreto PITCH_API_KEY en GitHub Actions")
    ligas = consultar("/leagues")
    catalogo = ligas.get("leagues", []) if isinstance(ligas, dict) else []
    print("Ligas disponibles:", len(catalogo))
    candidatas = [x for x in catalogo if "premier league" in x.get("name","").lower()]
    print("Ligas llamadas Premier League:", len(candidatas))
    for x in candidatas[:5]:
        print("Catalogo Premier:", {k: x.get(k) for k in ("id", "name", "country", "country_name", "country_code")})
    hoy = datetime.datetime.now(datetime.timezone.utc).date()
    partido = None
    for delta in range(7):
        fecha = (hoy - datetime.timedelta(days=delta)).isoformat()
        datos = consultar("/date/" + fecha)
        partidos = datos.get("matches", []) if isinstance(datos, dict) else []
        finalizados = [m for m in partidos if m.get("id") and m.get("status") == "finished"]
        print(fecha, "partidos:", len(partidos), "finalizados:", len(finalizados))
        for m in finalizados[:8]:
            liga = m.get("league")
            print("Partido liga:", liga, "claves de partido:", sorted(m))
        if finalizados:
            partido = finalizados[0]
            break
    if not partido:
        print("No hay partidos finalizados para comprobar esta semana")
        return
    jugadores = consultar("/matches/" + partido["id"] + "/players")
    if not isinstance(jugadores, list) or not jugadores:
        raise RuntimeError("Respuesta de jugadores vacía o con formato inesperado")
    print("Jugadores en partido de prueba:", len(jugadores))
    muestra = jugadores[0]
    print("Campos de jugador:", sorted(muestra))
    grupos = muestra.get("stats", {})
    print("Tipo de stats:", type(grupos).__name__)
    if isinstance(grupos, dict):
        for nombre, contenido in grupos.items():
            if isinstance(contenido, list):
                claves = [x.get("key") for x in contenido if isinstance(x, dict)]
            elif isinstance(contenido, dict):
                claves = list(contenido)
            else:
                claves = []
            print("Grupo:", nombre, "claves:", ",".join(str(k) for k in claves[:60]))
    elif isinstance(grupos, list):
        for grupo in grupos:
            if isinstance(grupo, dict):
                contenido = grupo.get("stats", [])
                claves = [x.get("key") for x in contenido if isinstance(x, dict)]
                print("Grupo:", grupo.get("key", "?"), "claves:", ",".join(str(k) for k in claves[:60]))
    # Imprime solo nombres de claves y tipos, nunca valores sensibles.
    for grupo in grupos if isinstance(grupos, list) else []:
        if not isinstance(grupo, dict):
            continue
        print("Estructura grupo", grupo.get("key", "?"), ":",
              {k: type(v).__name__ for k, v in grupo.items()})
        contenido = grupo.get("stats")
        if isinstance(contenido, dict):
            print("  metricas:", ",".join(sorted(contenido)))
            for metrica, valor in contenido.items():
                if isinstance(valor, dict):
                    print("  metrica", metrica, "campos:", ",".join(sorted(valor)))
        for clave, valor in grupo.items():
            if isinstance(valor, list) and valor:
                primera = valor[0]
                print("  lista", clave, "elemento:",
                      sorted(primera) if isinstance(primera, dict) else type(primera).__name__)
                if isinstance(primera, dict):
                    for subclave, subvalor in primera.items():
                        if isinstance(subvalor, (dict, list)):
                            print("    objeto", subclave, "claves:",
                                  sorted(subvalor) if isinstance(subvalor, dict)
                                  else type(subvalor[0]).__name__ if subvalor else "vacía")
    print("Diagnóstico terminado sin modificar la base actual.")

if __name__ == "__main__":
    main()
