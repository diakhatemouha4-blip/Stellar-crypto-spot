import requests
from config import BINANCE_DATA_BASE_URL

class BinancePublicClient:
    """Accès en lecture seule aux données publiques; aucune clé API privée."""
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "StellarCryptoSpot/1.0"})
        self.base = BINANCE_DATA_BASE_URL.rstrip("/")

    def _get(self, path, params=None):
        response = self.session.get(
            self.base + path, params=params, timeout=15
        )
        if response.status_code == 429:
            raise RuntimeError("Limite API Binance atteinte (HTTP 429); ralentir le scan.")
        response.raise_for_status()
        return response.json()

    def exchange_info(self):
        return self._get("/api/v3/exchangeInfo")

    def ticker_24h(self):
        return self._get("/api/v3/ticker/24hr")

    def klines(self, symbol, interval="5m", limit=120):
        return self._get("/api/v3/klines", {
            "symbol": symbol, "interval": interval, "limit": limit
        })

    def get_last_price(self, symbol):
        data = self._get("/api/v3/ticker/price", {"symbol": symbol})
        return float(data["price"])
