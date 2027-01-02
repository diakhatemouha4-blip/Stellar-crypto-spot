from config import ATR_STOP_MULTIPLIER, ATR_TRAIL_MULTIPLIER, MIN_STOP_DISTANCE_PCT

class PaperEngine:
    def __init__(self, starting_cash, fee_rate, slippage_rate,
                 max_risk_pct, max_trade_budget):
        self.cash = starting_cash
        self.starting_cash = starting_cash
        self.fee_rate = fee_rate
        self.slippage_rate = slippage_rate
        self.max_risk_pct = max_risk_pct
        self.max_trade_budget = max_trade_budget
        self.position = None
        self.last_closed = None

    @property
    def equity(self):
        if not self.position:
            return self.cash
        return self.cash + self.position["quantity"] * self.position["last_price"]

    def try_open(self, candidate):
        if self.position or candidate.get("signal") != "BUY":
            return None
        price = float(candidate["price"])
        atr_value = float(candidate["atr"])
        stop_distance = max(atr_value * ATR_STOP_MULTIPLIER, price * MIN_STOP_DISTANCE_PCT)
        stop = price - stop_distance
        if stop <= 0:
            return None

        # Taille calculée par risque ET plafonnée par le budget de trading.
        risk_budget = self.equity * self.max_risk_pct
        quantity_by_risk = risk_budget / stop_distance
        notional_by_risk = quantity_by_risk * price
        notional = min(notional_by_risk, self.max_trade_budget, self.cash)
        # Éviter une taille ridicule; ne pas contourner les minima Binance.
        if notional < 5.50:
            print(f"{candidate['symbol']}: entrée ignorée, taille papier {notional:.2f} USDT trop faible.")
            return None

        fill = price * (1 + self.slippage_rate)
        quantity = notional / fill
        fee = notional * self.fee_rate
        total = notional + fee
        if total > self.cash:
            return None
        self.cash -= total
        self.position = {
            "symbol": candidate["symbol"], "quantity": quantity,
            "entry_price": fill, "stop_price": stop,
            "highest_price": fill, "last_price": fill,
            "entry_fee": fee, "atr": atr_value,
        }
        return self.position.copy()

    def update_position(self, market_price):
        if not self.position:
            return None
        p = self.position
        price = float(market_price)
        p["last_price"] = price
        if price > p["highest_price"]:
            p["highest_price"] = price
            trail = price - p["atr"] * ATR_TRAIL_MULTIPLIER
            # Le stop ne descend jamais.
            p["stop_price"] = max(p["stop_price"], trail)

        if price <= p["stop_price"]:
            return self._close(price, "STOP_OR_TRAILING")

        return None

    def _close(self, market_price, reason):
        p = self.position
        fill = market_price * (1 - self.slippage_rate)
        gross = (fill - p["entry_price"]) * p["quantity"]
        exit_fee = fill * p["quantity"] * self.fee_rate
        net = gross - exit_fee - p["entry_fee"]
        self.cash += p["quantity"] * fill - exit_fee
        pnl_pct = (net / max(p["entry_price"] * p["quantity"] + p["entry_fee"], 1e-12)) * 100
        result = {
            "symbol": p["symbol"], "net_pnl": net,
            "pnl_pct": pnl_pct, "reason": reason,
            "quantity": p["quantity"], "entry_price": p["entry_price"],
            "exit_price": fill, "entry_fee": p["entry_fee"], "exit_fee": exit_fee,
        }
        self.position = None
        self.last_closed = result
        return result
