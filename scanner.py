from indicators import ema, rsi, atr, sma

class MarketScanner:
    def __init__(self, client):
        self.client = client

    def _symbols(self, quote_asset):
        info = self.client.exchange_info()
        allowed = set()
        for item in info.get("symbols", []):
            if (item.get("status") == "TRADING"
                and item.get("quoteAsset") == quote_asset
                and "SPOT" in item.get("permissions", ["SPOT"])):
                allowed.add(item["symbol"])
        tickers = self.client.ticker_24h()
        ranked = []
        for ticker in tickers:
            symbol = ticker.get("symbol", "")
            if symbol in allowed:
                try:
                    quote_volume = float(ticker.get("quoteVolume", 0))
                    price = float(ticker.get("lastPrice", 0))
                    if quote_volume > 0 and price > 0:
                        ranked.append((symbol, quote_volume, price))
                except (TypeError, ValueError):
                    continue
        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked

    def _analyse(self, symbol, quote_volume, ticker_price, approved, min_score):
        # Les bougies 5m servent aux signaux; les bougies 15m confirment la tendance.
        raw5 = self.client.klines(symbol, "5m", 100)
        raw15 = self.client.klines(symbol, "15m", 80)
        if len(raw5) < 60 or len(raw15) < 55:
            return None

        # Exclure la dernière bougie encore en formation.
        bars = raw5[:-1]
        bars15 = raw15[:-1]
        closes = [float(x[4]) for x in bars]
        highs = [float(x[2]) for x in bars]
        lows = [float(x[3]) for x in bars]
        volumes = [float(x[5]) for x in bars]
        closes15 = [float(x[4]) for x in bars15]

        e9, e21, e50 = ema(closes, 9), ema(closes, 21), ema(closes, 50)
        e21_15, e50_15 = ema(closes15, 21), ema(closes15, 50)
        momentum_rsi = rsi(closes, 14)
        current_atr = atr(highs, lows, closes, 14)
        vol_avg = sma(volumes[:-1], 20)
        if None in (e9, e21, e50, e21_15, e50_15, momentum_rsi, current_atr, vol_avg):
            return None

        price = closes[-1]
        last_volume = volumes[-1]
        trend_ok = e9 > e21 > e50 and e21_15 > e50_15
        pullback = price > e21 and closes[-2] <= e9 and price > e9
        breakout = price > max(highs[-21:-1])
        volume_ok = last_volume >= vol_avg * 1.15
        rsi_ok = 50 <= momentum_rsi <= 70
        volatility_ok = current_atr / price <= 0.04 and current_atr / price >= 0.001

        # Score explicite: tendance 25, liquidité 20, technique 20,
        # potentiel net 20, qualité du risque 15.
        trend_score = 25 if trend_ok else 0
        liquidity_score = min(20, max(0, int(quote_volume / 2_000_000 * 20)))
        technical_score = (10 if rsi_ok else 0) + (5 if volume_ok else 0) + (5 if (pullback or breakout) else 0)
        gross_room = (current_atr * 2.5) / price
        estimated_round_trip_cost = 0.002 + 0.001  # frais+glissement estimatifs, deux côtés
        net_score = 20 if gross_room > estimated_round_trip_cost * 2 else 5
        risk_score = 15 if volatility_ok and current_atr > 0 else 0
        score = trend_score + liquidity_score + technical_score + net_score + risk_score

        reasons = []
        if trend_ok: reasons.append("tendance_5m_15m")
        if pullback: reasons.append("reprise_pullback")
        if breakout: reasons.append("cassure")
        if volume_ok: reasons.append("volume_confirme")
        if not approved: reasons.append("hors_whitelist")
        signal = "BUY" if score >= min_score and trend_ok and (pullback or breakout) and volume_ok and rsi_ok else "WATCH"

        return {
            "symbol": symbol, "price": price or ticker_price, "score": score,
            "signal": signal, "atr": current_atr, "quote_volume": quote_volume,
            "reasons": reasons, "approved": approved,
        }

    def scan(self, quote_asset, top_n, approved_symbols, min_score):
        universe = self._symbols(quote_asset)
        results = []
        for symbol, volume, price in universe[:top_n]:
            try:
                item = self._analyse(
                    symbol, volume, price,
                    symbol in approved_symbols, min_score
                )
                if item:
                    results.append(item)
            except Exception as exc:
                # Une paire en erreur ne doit pas interrompre le scan complet.
                print(f"Analyse ignorée pour {symbol}: {exc}")
        results.sort(key=lambda x: (x["score"], x["quote_volume"]), reverse=True)
        return results
