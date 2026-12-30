"""Descarga de Polar Flow lo que Strava no da: sueño, recuperación, pulso, actividad diaria y tolerancia.

Uso: python src/polar.py

La API solo da los últimos días, así que cada noche se guarda en data/raw/polar/ y se va
acumulando. Los entrenos siguen saliendo de Strava: de los de Polar solo se usa el esfuerzo.
"""

import json
import os
import secrets
import webbrowser
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter

from config import ARCHIVO_ENV, RAIZ, RAW
from descargar import guardar
from strava_api import REINTENTOS

URL_API = "https://www.polaraccesslink.com/v3"
URL_AUTORIZAR = "https://flow.polar.com/oauth2/authorization"
URL_TOKEN = "https://polarremote.com/v2/oauth2/token"
PUERTO = 5000
RUTA_VUELTA = "/oauth2_callback"  # tiene que ser igual que la que pusiste en admin.polaraccesslink.com
ARCHIVO_TOKENS = RAIZ / ".polar_tokens.json"
DIAS_DE_PULSO = 28
VENTANAS_DE_ACTIVIDAD = 13  # la primera vez se pide un año, de 28 en 28 días, que es lo máximo por petición


class ClientePolar:
    def __init__(self, client_id: str, client_secret: str) -> None:
        self.claves = (client_id, client_secret)
        self.sesion = requests.Session()
        self.sesion.mount("https://", HTTPAdapter(max_retries=REINTENTOS))
        self.token = (
            json.loads(ARCHIVO_TOKENS.read_text(encoding="utf-8"))["access_token"] if ARCHIVO_TOKENS.exists() else self._autorizar()
        )

    def get(self, ruta: str, **parametros):
        """GET a la API. Devuelve el JSON, o None si no hay datos."""
        r = self.sesion.get(f"{URL_API}{ruta}", params=parametros, timeout=30,
                            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"})
        if r.status_code == 401:
            ARCHIVO_TOKENS.unlink(missing_ok=True)
            raise SystemExit("Polar ya no acepta el permiso guardado. Vuelve a ejecutar y autoriza otra vez.")
        if r.status_code == 403:
            raise SystemExit("Polar pide que aceptes sus permisos: entra en https://account.polar.com y revisa los consentimientos.")
        if r.status_code == 429:
            raise SystemExit("Límite de peticiones de Polar agotado. Lo que falta se baja la próxima vez.")
        if r.status_code in (204, 400, 404):
            return None
        r.raise_for_status()
        return r.json()

    def _autorizar(self) -> str:
        """Abre el navegador para que des permiso, guarda el token y te registra en la API."""
        estado = secrets.token_urlsafe(16)
        recibido: dict[str, str] = {}

        class Receptor(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                partes = urlparse(self.path)
                consulta = {k: v[0] for k, v in parse_qs(partes.query).items()}
                if partes.path == RUTA_VUELTA and ("code" in consulta or "error" in consulta):
                    recibido.update(consulta)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write("Listo. Ya puedes cerrar esta pestaña.".encode())

            def log_message(self, *args) -> None:
                """Evita que el código de autorización aparezca en la consola."""

        vuelta = f"http://localhost:{PUERTO}{RUTA_VUELTA}"
        url = f"{URL_AUTORIZAR}?" + urlencode(
            {"response_type": "code", "client_id": self.claves[0], "redirect_uri": vuelta, "scope": "accesslink.read_all", "state": estado}
        )
        with HTTPServer(("localhost", PUERTO), Receptor) as servidor:
            servidor.timeout = 300
            print(f"Autoriza el acceso a Polar en el navegador. Si no se abre, entra aquí:\n{url}")
            webbrowser.open(url)
            for _ in range(5):
                if not recibido:
                    servidor.handle_request()

        if "code" not in recibido or recibido.get("state") != estado:
            raise SystemExit("Polar no ha dado el permiso. Repite y pulsa Aceptar en el navegador.")
        r = self.sesion.post(
            URL_TOKEN, auth=self.claves, headers={"Accept": "application/json"}, timeout=30,
            data={"grant_type": "authorization_code", "code": recibido["code"], "redirect_uri": vuelta},
        )
        if r.status_code in (400, 401):
            raise SystemExit("Polar no acepta las claves. Revisa POLAR_CLIENT_ID y POLAR_CLIENT_SECRET en .env")
        r.raise_for_status()
        token = r.json()["access_token"]
        # Sin este registro, la API no devuelve nada. Un 409 es que ya estabas registrado.
        r = self.sesion.post(f"{URL_API}/users", json={"member-id": f"dashboard-{secrets.token_hex(4)}"}, timeout=30,
                             headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
        if r.status_code != 409:
            r.raise_for_status()
        ARCHIVO_TOKENS.write_text(json.dumps({"access_token": token}), encoding="utf-8")
        return token


def guardar_por_dia(tipo: str, filas: list[dict]) -> int:
    for f in filas:
        guardar(RAW / "polar" / tipo / f"{f['date']}.json", f)
    return len(filas)


def descargar_pulso(cliente: ClientePolar, hoy: date) -> int:
    """Un archivo por día. Se repiten ayer y hoy, que pueden estar a medias."""
    n = 0
    for i in range(DIAS_DE_PULSO):
        dia = hoy - timedelta(days=i)
        archivo = RAW / "polar" / "pulso" / f"{dia}.json"
        if i > 1 and archivo.exists():
            continue
        datos = cliente.get(f"/users/continuous-heart-rate/{dia}")
        if datos and datos.get("heart_rate_samples"):
            guardar(archivo, datos)
            n += 1
    return n


def descargar_actividad(cliente: ClientePolar, hoy: date) -> int:
    """Pasos, calorías y tiempo activo de cada día. La primera vez, el último año; después, 28 días."""
    ventanas = 1 if any((RAW / "polar" / "actividad").glob("*.json")) else VENTANAS_DE_ACTIVIDAD
    n = 0
    for v in range(ventanas):
        fin = hoy - timedelta(days=28 * v)
        dias = cliente.get("/users/activities", **{"from": fin - timedelta(days=27), "to": fin}) or []
        n += guardar_por_dia("actividad", [{"date": d["start_time"][:10], **d} for d in dias if d.get("start_time")])
    return n


def descargar_carga(cliente: ClientePolar) -> int:
    """Carga cardiovascular, esfuerzo y tolerancia de cada día. Polar no dice cuánto guarda: se prueba de más a menos."""
    if not any((RAW / "polar" / "carga").glob("*.json")):
        for meses in (12, 6, 3):
            if dias := cliente.get(f"/users/cardio-load/period/months/{meses}"):
                return guardar_por_dia("carga", dias)
    return guardar_por_dia("carga", cliente.get("/users/cardio-load") or [])


def main() -> None:
    load_dotenv(ARCHIVO_ENV)
    claves = os.getenv("POLAR_CLIENT_ID", "").strip(), os.getenv("POLAR_CLIENT_SECRET", "").strip()
    if not all(claves):
        print("Polar no está conectado: faltan POLAR_CLIENT_ID y POLAR_CLIENT_SECRET en .env (ver README).")
        return
    cliente = ClientePolar(*claves)
    noches = guardar_por_dia("sueno", (cliente.get("/users/sleep") or {}).get("nights", []))
    recargas = guardar_por_dia("recuperacion", (cliente.get("/users/nightly-recharge") or {}).get("recharges", []))
    entrenos = cliente.get("/exercises") or []
    for e in entrenos:
        guardar(RAW / "polar" / "entrenos" / f"{e['id']}.json", e)
    actividad, carga = descargar_actividad(cliente, date.today()), descargar_carga(cliente)
    pulso = descargar_pulso(cliente, date.today())
    print(f"Polar: {noches} noches, {recargas} recuperaciones, {pulso} días de pulso, "
          f"{actividad} de actividad, {carga} de carga y {len(entrenos)} entrenos.")


if __name__ == "__main__":
    main()
