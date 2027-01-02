import logging
import os
import time
from datetime import datetime, timezone

from binance_client import BinancePublicClient
from config import (
    SCAN_INTERVAL_SECONDS, TOP_LIQUID_PAIRS, QUOTE_ASSET,
    APPROVED_SYMBOLS, PAPER_START_USDT, PAPER_FEE_RATE,
    PAPER_SLIPPAGE_RATE, MIN_SCORE, MAX_DAILY_LOSS_PCT,
    MAX_CONSECUTIVE_LOSSES, MAX_POSITION_RISK_PCT, MAX_TRADE_BUDGET_USDT,
)
from risk_manager import RiskManager
from scanner import MarketScanner
from paper_engine import PaperEngine
from state_store import StateStore

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s UTC | %(levelname)s | %(message)s",
)
log = logging.getLogger("stellar")


def main():
    client = BinancePublicClient()
    scanner = MarketScanner(client)
    risk = RiskManager(
        start_equity=PAPER_START_USDT,
        max_daily_loss_pct=MAX_DAILY_LOSS_PCT,
        max_consecutive_losses=MAX_CONSECUTIVE_LOSSES,
    )
    paper = PaperEngine(
        starting_cash=PAPER_START_USDT,
        fee_rate=PAPER_FEE_RATE,
        slippage_rate=PAPER_SLIPPAGE_RATE,
        max_risk_pct=MAX_POSITION_RISK_PCT,
        max_trade_budget=MAX_TRADE_BUDGET_USDT,
    )

    store = StateStore()
    if store.restore(paper, risk):
        log.info("État PAPER restauré depuis %s", store.path)
    else:
        store.save(paper, risk)
        log.info("Nouvel état PAPER créé dans %s", store.path)
    if paper.position:
        log.info("POSITION REPRISE %s | quantité=%.8f | entrée=%.8f | stop=%.8f",
                 paper.position["symbol"], paper.position["quantity"],
                 paper.position["entry_price"], paper.position["stop_price"])
    closed_count, gains, losses = store.summary()
    log.info("Historique: %s transactions fermées | gains=%.4f USDT | pertes=%.4f USDT",
             closed_count, gains, losses)

    approved = set(APPROVED_SYMBOLS)
    log.info("STELLAR CRYPTO SPOT V1 démarré | MODE=PAPER | LIVE_TRADING_ENABLED=false")
    log.info("Univers: paires %s | analyse approfondie des %s plus liquides",
             QUOTE_ASSET, TOP_LIQUID_PAIRS)
    log.info("Whitelist approuvée: %s", sorted(approved) if approved else "VIDE — aucune transaction simulée")
    log.info("Capital papier: %.2f USDT | frais simulés par côté: %.3f%%",
             paper.starting_cash, PAPER_FEE_RATE * 100)

    while True:
        started = time.time()
        try:
            candidates = scanner.scan(
                quote_asset=QUOTE_ASSET,
                top_n=TOP_LIQUID_PAIRS,
                approved_symbols=approved,
                min_score=MIN_SCORE,
            )

            if candidates:
                log.info("Meilleurs signaux candidats:")
                for item in candidates[:5]:
                    log.info("%s | score=%s | signal=%s | prix=%.8f | raisons=%s",
                             item["symbol"], item["score"], item["signal"],
                             item["price"], ",".join(item["reasons"]))
            else:
                log.info("Aucun signal répondant aux critères pendant ce cycle.")

            # Gérer d'abord une position papier déjà ouverte, à partir du prix actualisé.
            if paper.position:
                symbol = paper.position["symbol"]
                price = client.get_last_price(symbol)
                closed = paper.update_position(price)
                if closed:
                    result = closed["pnl_pct"]
                    risk.register_trade(closed["net_pnl"])
                    store.record("CLOSE", closed)
                    log.info("POSITION PAPIER FERMÉE %s | PnL net=%.4f USDT (%.3f%%) | raison=%s",
                             symbol, closed["net_pnl"], result, closed["reason"])

            # Une seule position à la fois. Aucun actif hors whitelist ne peut être simulé.
            if not paper.position and risk.trading_allowed():
                approved_candidates = [x for x in candidates if x["symbol"] in approved]
                if approved_candidates:
                    best = approved_candidates[0]
                    if best["signal"] == "BUY":
                        opened = paper.try_open(best)
                        if opened:
                            store.record("OPEN", opened)
                            log.info("POSITION PAPIER OUVERTE %s | quantité=%.8f | entrée=%.8f | stop=%.8f",
                                     opened["symbol"], opened["quantity"],
                                     opened["entry_price"], opened["stop_price"])
            elif not risk.trading_allowed():
                log.warning("Protection activée: nouvelles entrées suspendues.")

            # Aussi à chaque cycle : le stop suiveur monte sans transaction.
            store.save(paper, risk)

            log.info("État papier: cash=%.4f USDT | equity=%.4f USDT | position=%s | pertes consécutives=%s",
                     paper.cash, paper.equity, paper.position["symbol"] if paper.position else "aucune",
                     risk.consecutive_losses)

        except Exception:
            log.exception("Erreur pendant le cycle de scan; reprise au prochain cycle.")

        elapsed = time.time() - started
        time.sleep(max(5, SCAN_INTERVAL_SECONDS - elapsed))


if __name__ == "__main__":
    main()
