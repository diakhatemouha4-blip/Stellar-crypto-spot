from datetime import datetime, timezone

class RiskManager:
    def __init__(self, start_equity, max_daily_loss_pct, max_consecutive_losses):
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_consecutive_losses_limit = max_consecutive_losses
        self.day = datetime.now(timezone.utc).date()
        self.day_start_equity = start_equity
        self.realized_pnl_today = 0.0
        self.consecutive_losses = 0

    def _roll_day(self):
        today = datetime.now(timezone.utc).date()
        if today != self.day:
            self.day = today
            self.day_start_equity += self.realized_pnl_today
            self.realized_pnl_today = 0.0

    def register_trade(self, net_pnl_usdt):
        """Enregistre le PnL net réel de la simulation, en USDT."""
        self._roll_day()
        self.realized_pnl_today += float(net_pnl_usdt)
        if net_pnl_usdt < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0

    def trading_allowed(self):
        self._roll_day()
        daily_floor = -self.day_start_equity * self.max_daily_loss_pct
        if self.realized_pnl_today <= daily_floor:
            return False
        if self.consecutive_losses >= self.max_consecutive_losses_limit:
            return False
        return True
