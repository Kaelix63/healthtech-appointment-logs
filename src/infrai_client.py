"""Small REST client for the healthtech example."""
import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, opener=urlopen):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def call(self, method: str, path: str, payload: dict[str, Any] | None = None,
             query: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        if query:
            url = f"{url}?{urlencode(query)}"
        request = Request(
            url,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(4):
            try:
                response = self.opener(request, timeout=30)
                status = response.status
                raw = response.read()
            except HTTPError as exc:
                status = exc.code
                raw = exc.read()
                if status >= 500 or status == 429:
                    if attempt < 3:
                        delay = float(exc.headers.get("Retry-After", 2 ** attempt))
                        time.sleep(delay)
                        continue
                raise URLError(f"HTTP transport status: {status}") from exc
            except URLError:
                if attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                raise
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "API_ERROR"), error, status)
            return envelope.get("data", {})
        raise RuntimeError("request retries exhausted")

    def ingest_log(self, event: dict[str, Any]) -> dict[str, Any]:
        return self.call("POST", "/v1/logs/ingest", {"entries": [event], "idempotency_key": event["event_id"]})

    def search_logs(self, query: str) -> dict[str, Any]:
        return self.call("GET", "/v1/logs/search", query={"q": query})

    def create_key(self, name: str) -> dict[str, Any]:
        return self.call("POST", "/v1/account/keys/create", {"name": name, "idempotency_key": f"demo-{name}"})

    def set_budget(self, hard_cap_usd: str, period: str) -> dict[str, Any]:
        return self.call("PUT", "/v1/account/budget/set", {"hard_cap_usd": hard_cap_usd, "period": period})

    def register_webhook(self, url: str, events: list[str]) -> dict[str, Any]:
        return self.call("POST", "/v1/account/webhooks/register", {"url": url, "events": events})

    def set_routing(self, capability: str, exclude: list[str] | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"capability": capability}
        if exclude:
            body["exclude"] = exclude
        return self.call("PUT", "/v1/account/routing/set", body)


# The same key and base URL cover logs and the account control plane.
logs = "logs.ingest"
