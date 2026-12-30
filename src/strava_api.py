"""Cliente mínimo de la API de Strava: autorización, renovación del token y límites de uso."""

import json
import os
import secrets
import time
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import ARCHIVO_ENV, ARCHIVO_TOKENS

URL_API = "https://www.strava.com/api/v3"
URL_AUTORIZAR = "https://www.strava.com/oauth/authorize"
URL_TOKEN = "https://www.strava.com/oauth/token"
PUERTO = 8000
PERMISOS = "read,profile:read_all,activity:read_all"

# Cortes de red y errores temporales del servidor: hasta 5 reintentos, cada vez más espaciados.
# El límite de peticiones (429) no se reintenta aquí: lo gestiona _esperar.
REINTENTOS = Retry(
    total=5,
    backoff_factor=2,
    status_forcelist=(500, 502, 503, 504),
    raise_on_status=False,
    respect_retry_after_header=False,
)


class LimiteDiario(Exception):
    """Se ha agotado el cupo diario de peticiones."""


class ClienteStrava:
    def __init__(self) -> None:
        load_dotenv(ARCHIVO_ENV)
        self.client_id = os.getenv("STRAVA_CLIENT_ID")
        self.client_secret = os.getenv("STRAVA_CLIENT_SECRET")
        if not self.client_id or not self.client_secret:
            raise SystemExit("Faltan STRAVA_CLIENT_ID y STRAVA_CLIENT_SECRET en el archivo .env")
        self.sesion = requests.Session()
        self.sesion.mount("https://", HTTPAdapter(max_retries=REINTENTOS))
        self.tokens = (
            json.loads(ARCHIVO_TOKENS.read_text(encoding="utf-8"))
            if ARCHIVO_TOKENS.exists()
            else self._autorizar()
        )

    def get(self, ruta: str, **parametros):
        """GET a la API. Devuelve el JSON, o None si el recurso no existe."""
        while True:
            respuesta = self.sesion.get(
                f"{URL_API}{ruta}",
                params=parametros,
                headers={"Authorization": f"Bearer {self._token()}"},
                timeout=30,
            )
            if respuesta.status_code == 404:
                return None
            if respuesta.status_code == 429:
                self._esperar(respuesta.headers)
                # Tras la pausa, Strava ya ha cerrado la conexión: se empieza una nueva.
                self.sesion.close()
                continue
            respuesta.raise_for_status()
            return respuesta.json()

    def _token(self) -> str:
        if self.tokens["expires_at"] < time.time() + 300:
            self._pedir_token(grant_type="refresh_token", refresh_token=self.tokens["refresh_token"])
        return self.tokens["access_token"]

    def _pedir_token(self, **datos) -> dict:
        respuesta = self.sesion.post(
            URL_TOKEN,
            data={"client_id": self.client_id, "client_secret": self.client_secret, **datos},
            timeout=30,
        )
        respuesta.raise_for_status()
        cuerpo = respuesta.json()
        # Strava puede cambiar el refresh_token en cada respuesta: se guarda siempre el último.
        self.tokens = {k: cuerpo[k] for k in ("access_token", "refresh_token", "expires_at")}
        ARCHIVO_TOKENS.write_text(json.dumps(self.tokens), encoding="utf-8")
        return self.tokens

    def _autorizar(self) -> dict:
        """Abre el navegador para que des permiso y recoge el código en localhost."""
        estado = secrets.token_urlsafe(16)
        recibido: dict[str, str] = {}

        class Receptor(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                consulta = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
                if "code" in consulta or "error" in consulta:
                    recibido.update(consulta)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write("Listo. Ya puedes cerrar esta pestaña.".encode())

            def log_message(self, *args) -> None:
                """Evita que el código de autorización aparezca en la consola."""

        url = f"{URL_AUTORIZAR}?" + urlencode(
            {
                "client_id": self.client_id,
                "redirect_uri": f"http://localhost:{PUERTO}",
                "response_type": "code",
                "scope": PERMISOS,
                "state": estado,
            }
        )
        with HTTPServer(("localhost", PUERTO), Receptor) as servidor:
            print(f"Autoriza el acceso en el navegador. Si no se abre, entra aquí:\n{url}")
            webbrowser.open(url)
            while not recibido:
                servidor.handle_request()

        if "error" in recibido:
            raise SystemExit("Has cancelado la autorización en Strava.")
        if recibido.get("state") != estado:
            raise SystemExit("La respuesta no corresponde a esta autorización. Vuelve a intentarlo.")
        if "activity:read_all" not in recibido.get("scope", ""):
            raise SystemExit("Falta el permiso para ver tus actividades. Deja marcadas todas las casillas.")
        return self._pedir_token(grant_type="authorization_code", code=recibido["code"])

    @staticmethod
    def _esperar(cabeceras) -> None:
        """Espera al siguiente cuarto de hora, o avisa si el límite agotado es el diario."""
        for tipo in ("X-RateLimit", "X-ReadRateLimit"):
            limite, uso = cabeceras.get(f"{tipo}-Limit"), cabeceras.get(f"{tipo}-Usage")
            if limite and uso and int(uso.split(",")[1]) >= int(limite.split(",")[1]):
                raise LimiteDiario
        ahora = datetime.now(timezone.utc)
        espera = 900 - (ahora.minute * 60 + ahora.second) % 900 + 5
        print(f"  Límite de peticiones alcanzado. Sigo en {espera // 60 + 1} min...")
        time.sleep(espera)
