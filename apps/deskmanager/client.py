import logging
import requests
from datetime import datetime, timedelta
from django.conf import settings

logger = logging.getLogger(__name__)

_BASE_URL = "https://api.desk.ms"


class DeskManagerClient:
    TOKEN_TTL_HOURS = 8

    def __init__(self):
        self._session = requests.Session()
        self._token: str | None = None
        self._token_expiry: datetime | None = None

    def _is_token_valid(self) -> bool:
        return bool(self._token and self._token_expiry and datetime.now() < self._token_expiry)

    def authenticate(self) -> str:
        if self._is_token_valid():
            return self._token

        creds = settings.DESKMANAGER_CREDENTIALS
        response = self._session.post(
            f"{_BASE_URL}/Login/autenticar",
            headers={"Authorization": creds["authorization"], "Content-Type": "application/json"},
            json={"PublicKey": creds["public_key"]},
        )
        response.raise_for_status()
        token = response.text.strip('"')

        if not token:
            raise ValueError("Token vazio retornado pelo DeskManager")

        self._token = token
        self._token_expiry = datetime.now() + timedelta(hours=self.TOKEN_TTL_HOURS)
        logger.info("DeskManager: token renovado.")
        return self._token

    def _post(self, path: str, payload: dict) -> dict:
        token = self.authenticate()
        try:
            response = self._session.post(
                f"{_BASE_URL}{path}",
                headers={"Authorization": token, "Content-Type": "application/json"},
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error("DeskManager POST %s falhou: %s", path, e)
            return {"error": str(e), "status_code": getattr(e.response, "status_code", 500)}

    def lista_chamados(self, payload: dict) -> dict:
        return self._post("/ChamadosSuporte/lista", payload)

    def lista_operadores(self, payload: dict | None = None) -> dict:
        return self._post("/Operadores/lista", payload or {})

    def lista_grupos(self, payload: dict | None = None) -> dict:
        return self._post("/Grupos/lista", payload or {})

    def lista_subcategorias(self, payload: dict | None = None) -> dict:
        return self._post("/SubCategorias/lista", payload or {})

    def pesquisa_satisfacao(self, payload: dict) -> dict:
        return self._post("/PesquisaSatisfacao/lista", payload)

    def relatorio_colaboradores(self, payload: dict) -> dict:
        return self._post("/Relatorios/imprimir", payload)


deskmanager_client = DeskManagerClient()