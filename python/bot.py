"""Live runner: trades the Senja Steady Momentum basket on predicted.gg.

Paper trading only; no real money moves. Runs on the entrant's machine
during NYSE regular sessions. Every race order is tagged
client_order_id = mf1.<commit8>.<n> with a persisted counter.

Env: CT_API_KEY (required, never committed), RACE_COMMIT8 (required),
PREDICTED_API_URL (default https://api.predicted.gg),
BOT_STATE (default ~/.senja-steady-state.json), ONCE=1 for one tick,
FLATTEN=1 to close every stock position and exit.
Daily closes for the momentum gate come from Stooq's free CSV feed;
position marks come from predicted.gg itself.
"""

from __future__ import annotations

import csv
import io
import json
import os
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strategy import UNIVERSE, momentum_ok, plan_orders  # noqa: E402

BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")
KEY = os.environ.get("CT_API_KEY", "")
COMMIT8 = os.environ.get("RACE_COMMIT8", "")
STATE = Path(os.environ.get("BOT_STATE", str(Path.home() / ".senja-steady-state.json")))


def api(path: str, payload: dict | None = None) -> dict:
    req = Request(
        BASE + path,
        data=None if payload is None else json.dumps(payload).encode(),
        method="GET" if payload is None else "POST",
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                 "User-Agent": "senja-steady-momentum/1.0"},
    )
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def closes(symbol: str) -> list[float]:
    url = f"https://stooq.com/q/d/l/?s={symbol.lower()}.us&i=d"
    req = Request(url, headers={"User-Agent": "senja-steady-momentum/1.0"})
    with urlopen(req, timeout=20) as resp:
        rows = list(csv.DictReader(io.StringIO(resp.read().decode())))
    return [float(r["Close"]) for r in rows if r.get("Close") not in (None, "", "N/D")]


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"counter": 0, "fills": 0}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state))


def place(state: dict, symbol: str, side: str, qty: float) -> dict:
    state["counter"] += 1
    order = {
        "client_order_id": f"mf1.{COMMIT8}.{state['counter']}",
        "symbol": symbol,
        "asset_class": "stock",
        "side": side,
        "type": "market",
        "qty": f"{qty:.4f}",
        "time_in_force": "day",
    }
    result = api("/v1/orders", order)
    save_state(state)
    return result


def positions_map() -> dict[str, dict]:
    raw = api("/v1/positions")
    items = raw.get("positions", raw if isinstance(raw, list) else [])
    out = {}
    for p in items:
        qty = float(p.get("qty", 0))
        if qty == 0:
            continue
        mark = float(p.get("mark_price") or p.get("avg_cost") or 0)
        out[p["symbol"]] = {
            "qty": qty,
            "avg_cost": float(p.get("avg_cost") or mark),
            "mark": mark,
            "value": qty * mark,
        }
    return out


def tick(state: dict) -> None:
    account = api("/v1/account")
    equity = float(account["equity"])
    positions = positions_map()
    if os.environ.get("FLATTEN") == "1":
        for sym, pos in positions.items():
            print("flatten", sym, place(state, sym, "sell", pos["qty"]).get("order", {}).get("status"))
        return
    momentum = {}
    last_price = {}
    for sym in UNIVERSE:
        try:
            series = closes(sym)
            momentum[sym] = momentum_ok(series)
            last_price[sym] = series[-1] if series else 0.0
        except Exception as exc:  # feed hiccup: gate stays closed for that name
            print(f"feed {sym}: {exc}", file=sys.stderr)
            momentum[sym] = False
            last_price[sym] = 0.0
    for order in plan_orders(equity, positions, momentum, state["fills"]):
        sym = order["symbol"]
        if order.get("close"):
            qty = positions[sym]["qty"]
        else:
            price = last_price.get(sym, 0.0)
            if price <= 0:
                continue
            qty = order["notional"] / price
        result = place(state, sym, order["side"], qty)
        status = result.get("order", {}).get("status")
        filled = float(result.get("order", {}).get("filled_qty", 0))
        if filled > 0:
            state["fills"] += 1
            save_state(state)
        print(sym, order["side"], f"qty={qty:.4f}", status, f"fills={state['fills']}")


def main() -> int:
    if not KEY or len(COMMIT8) != 8:
        print("CT_API_KEY and RACE_COMMIT8 (8 hex) required", file=sys.stderr)
        return 1
    state = load_state()
    while True:
        try:
            tick(state)
        except Exception as exc:
            print(f"tick error: {exc}", file=sys.stderr)
        if os.environ.get("ONCE") == "1" or os.environ.get("FLATTEN") == "1":
            return 0
        time.sleep(int(os.environ.get("POLL_INTERVAL_SEC", "900")))


if __name__ == "__main__":
    raise SystemExit(main())
