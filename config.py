import os

def _csv_symbols(value):
    return [x.strip().upper() for x in value.split(",") if x.strip()]

# Mode de sécurité : ce projet est strictement PAPER.
MODE = "PAPER"
LIVE_TRADING_ENABLED = False

BINANCE_DATA_BASE_URL = os.getenv(
    "BINANCE_DATA_BASE_URL", "https://data-api.binance.vision"
)
QUOTE_ASSET = os.getenv("QUOTE_ASSET", "USDT").upper()

# Le scanner lit l'univers Spot USDT et analyse en détail les paires les plus liquides.
# Cela limite les appels API; ce n'est pas une analyse approfondie simultanée de chaque paire.
TOP_LIQUID_PAIRS = int(os.getenv("TOP_LIQUID_PAIRS", "20"))
SCAN_INTERVAL_SECONDS = int(os.getenv("SCAN_INTERVAL_SECONDS", "90"))

# IMPORTANT: whitelist vide par défaut. Ne jamais ajouter automatiquement des actifs.
APPROVED_SYMBOLS = _csv_symbols(os.getenv("APPROVED_SYMBOLS", ""))

MIN_SCORE = int(os.getenv("MIN_SCORE", "80"))
PAPER_START_USDT = float(os.getenv("PAPER_START_USDT", "22"))
PAPER_FEE_RATE = float(os.getenv("PAPER_FEE_RATE", "0.001"))
PAPER_SLIPPAGE_RATE = float(os.getenv("PAPER_SLIPPAGE_RATE", "0.0005"))
MAX_TRADE_BUDGET_USDT = float(os.getenv("MAX_TRADE_BUDGET_USDT", "22"))
MAX_POSITION_RISK_PCT = float(os.getenv("MAX_POSITION_RISK_PCT", "0.0025"))
MAX_DAILY_LOSS_PCT = float(os.getenv("MAX_DAILY_LOSS_PCT", "0.005"))
MAX_CONSECUTIVE_LOSSES = int(os.getenv("MAX_CONSECUTIVE_LOSSES", "2"))

# Trailing ATR: valeurs de départ à valider par backtest, non garanties optimales.
ATR_STOP_MULTIPLIER = float(os.getenv("ATR_STOP_MULTIPLIER", "1.8"))
ATR_TRAIL_MULTIPLIER = float(os.getenv("ATR_TRAIL_MULTIPLIER", "2.2"))
MIN_STOP_DISTANCE_PCT = float(os.getenv("MIN_STOP_DISTANCE_PCT", "0.003"))
