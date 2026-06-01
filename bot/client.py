import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logger("trading_bot.client")


class BinanceClient:
    """Thin wrapper around the Binance Futures Testnet REST API."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Append a HMAC-SHA256 signature to the params dict."""
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _post(self, endpoint: str, params: dict) -> dict:
        """Sign and POST to an endpoint; return parsed JSON."""
        params["timestamp"] = self._timestamp()
        params = self._sign(params)

        url = f"{self.base_url}{endpoint}"
        logger.debug("POST %s | params: %s", url, {k: v for k, v in params.items() if k != "signature"})

        try:
            resp = self.session.post(url, data=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error connecting to %s: %s", url, exc)
            raise ConnectionError(f"Cannot reach Binance Testnet ({url}). Check your internet connection.") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s", url)
            raise TimeoutError("Request timed out. Try again.")

        logger.debug("Response [%s]: %s", resp.status_code, resp.text[:500])

        if not resp.ok:
            try:
                err = resp.json()
                msg = err.get("msg", resp.text)
                code = err.get("code", resp.status_code)
            except Exception:
                msg, code = resp.text, resp.status_code
            logger.error("API error %s: %s", code, msg)
            raise RuntimeError(f"Binance API error {code}: {msg}")

        return resp.json()

    def _get(self, endpoint: str, params: dict | None = None) -> dict:
        """GET from a public or signed endpoint."""
        params = params or {}
        url = f"{self.base_url}{endpoint}"
        logger.debug("GET %s | params: %s", url, params)
        try:
            resp = self.session.get(url, params=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            raise ConnectionError(f"Cannot reach Binance Testnet: {exc}") from exc

        if not resp.ok:
            try:
                err = resp.json()
                msg = err.get("msg", resp.text)
                code = err.get("code", resp.status_code)
            except Exception:
                msg, code = resp.text, resp.status_code
            raise RuntimeError(f"Binance API error {code}: {msg}")

        return resp.json()

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self._get("/fapi/v1/ping")
            return True
        except Exception:
            return False

    def get_exchange_info(self) -> dict:
        """Fetch exchange info (symbol filters, precision, etc.)."""
        return self._get("/fapi/v1/exchangeInfo")

    def get_account(self) -> dict:
        """Fetch account info (requires signed request)."""
        params = {"timestamp": self._timestamp()}
        params = self._sign(params)
        return self._get("/fapi/v2/account", params)

    def place_order(self, **kwargs) -> dict:
        """
        Place a futures order.
        kwargs are forwarded directly as POST params.
        """
        return self._post("/fapi/v1/order", dict(kwargs))

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order by orderId."""
        params = {"symbol": symbol, "orderId": order_id, "timestamp": self._timestamp()}
        params = self._sign(params)
        url = f"{self.base_url}/fapi/v1/order"
        resp = self.session.delete(url, params=params, timeout=10)
        if not resp.ok:
            err = resp.json()
            raise RuntimeError(f"Cancel failed {err.get('code')}: {err.get('msg')}")
        return resp.json()

    def get_open_orders(self, symbol: str | None = None) -> list:
        """List open orders, optionally filtered by symbol."""
        params: dict = {"timestamp": self._timestamp()}
        if symbol:
            params["symbol"] = symbol
        params = self._sign(params)
        return self._get("/fapi/v1/openOrders", params)
