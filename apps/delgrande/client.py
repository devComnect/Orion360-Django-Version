import json
import logging
import requests
from datetime import datetime, timedelta
from django.conf import settings

logger = logging.getLogger(__name__)


class DelGrandeClient:
    TOKEN_TTL_HOURS = 8

    def __init__(self):
        self._session = requests.Session()
        self._token: str | None = None
        self._token_expiry: datetime | None = None

    @property
    def _base_url(self) -> str:
        return settings.DELGRANDE_BASE_URL

    def _is_token_valid(self) -> bool:
        return bool(self._token and self._token_expiry and datetime.now() < self._token_expiry)

    def authenticate(self) -> str:
        if self._is_token_valid():
            return self._token

        creds = settings.DELGRANDE_CREDENTIALS
        response = self._session.post(
            f"{self._base_url}/auth",
            json={"username": creds["username"], "password": creds["password"]},
        )
        response.raise_for_status()
        data = response.json()

        token = data.get("result", {}).get("access_token")
        if not token:
            raise ValueError(f"Token não retornado pela API DelGrande: {data}")
        self._token = token

        self._token_expiry = datetime.now() + timedelta(hours=self.TOKEN_TTL_HOURS)
        logger.info("DelGrande: token renovado.")
        return self._token

    def _prepare_params(self, params: dict) -> dict:
        result = params.copy()
        for key in ("options", "conf"):
            if key in result and isinstance(result[key], (dict, list)):
                result[key] = json.dumps(result[key])
        for key in ("agents", "queues", "week"):
            if key in result and isinstance(result[key], list):
                result[key] = ",".join(map(str, result[key]))
        return result

    def _get(self, endpoint: str, params: dict, timeout: int = 60) -> dict:
        token = self.authenticate()
        try:
            response = self._session.get(
                f"{self._base_url}{endpoint}",
                headers={"Authorization": f"Bearer {token}"},
                params=self._prepare_params(params),
                timeout=timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error("DelGrande GET %s falhou: %s", endpoint, e)
            return {"error": str(e), "status_code": getattr(e.response, "status_code", 500)}

    def get_attendants_performance(self, params: dict) -> dict:
        return self._get("/report/attendants_performance", params, timeout=120)

    def get_attendants_events(self, params: dict) -> dict:
        return self._get("/report/attendants_events", params, timeout=180)

    def get_call_detailing(self, params: dict) -> dict:
        return self._get("/report/call_detailing", params, timeout=120)

    def get_call_detailing_outgoing(self, params: dict) -> dict:
        return self._get("/report/call_detailing_outgoing", params)

    def get_login_logoff(self, params: dict) -> dict:
        return self._get("/report/login_logoff", params)

    def get_queues(self) -> dict:
        return self._get("/queues/", {})
    
    def get_queue_status(self, queue_id: int) -> dict:
        return self._get(f"/queues/{queue_id}", {}, timeout=30)


delgrande_client = DelGrandeClient()