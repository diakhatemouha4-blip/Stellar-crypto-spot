"""Sauvegarde persistante de l'état PAPER (SQLite sur le volume Railway)."""
import json
import os
import sqlite3
from datetime import date, datetime, timezone

RISK_FIELDS = ("day_start_equity", "realized_pnl_today", "consecutive_losses")


def data_dir():
    volume = os.getenv("RAILWAY_VOLUME_MOUNT_PATH")
    if volume:
        return volume
    if os.getenv("RAILWAY_ENVIRONMENT_ID"):
        # Sur Railway, sans volume, l'état serait effacé au prochain redémarrage.
        raise SystemExit("Aucun volume Railway attaché : démarrage refusé pour ne pas perdre l'état PAPER.")
    return "."


class StateStore:
    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "paper_state.db")
        self.db = sqlite3.connect(self.path)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS trades (id INTEGER PRIMARY KEY, at TEXT NOT NULL, event TEXT NOT NULL, data TEXT NOT NULL)")
        self.pending = []  # événements pas encore écrits sur disque

    def record(self, event, data):
        self.pending.append((datetime.now(timezone.utc).isoformat(), event, json.dumps(data)))

    def save(self, paper, risk):
        """Écrit l'état et l'historique dans une seule transaction."""
        snapshot = {
            "cash": paper.cash,
            "starting_cash": paper.starting_cash,
            "position": paper.position,
            "risk": {"day": risk.day.isoformat(), **{k: getattr(risk, k) for k in RISK_FIELDS}},
        }
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO state (id, data) VALUES (1, ?)", (json.dumps(snapshot),))
            self.db.executemany("INSERT INTO trades (at, event, data) VALUES (?, ?, ?)", self.pending)
        self.pending.clear()

    def restore(self, paper, risk):
        """Recharge l'état sauvegardé. Renvoie False au tout premier démarrage.

        Un état illisible provoque une erreur : il n'est jamais remplacé en silence.
        """
        row = self.db.execute("SELECT data FROM state WHERE id = 1").fetchone()
        if not row:
            return False
        snapshot = json.loads(row[0])
        paper.cash = snapshot["cash"]
        paper.starting_cash = snapshot["starting_cash"]
        paper.position = snapshot["position"]
        risk.day = date.fromisoformat(snapshot["risk"]["day"])
        for key in RISK_FIELDS:
            setattr(risk, key, snapshot["risk"][key])
        return True

    def summary(self):
        """(transactions fermées, gains cumulés, pertes cumulées) en USDT."""
        pnl = [json.loads(d)["net_pnl"] for (d,) in
               self.db.execute("SELECT data FROM trades WHERE event = 'CLOSE'")]
        return len(pnl), sum(x for x in pnl if x > 0), sum(x for x in pnl if x < 0)
