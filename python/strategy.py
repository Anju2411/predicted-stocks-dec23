"""Senja Steady Momentum: low-variance basket logic for MPPM(gamma=10).

Gamma=10 punishes variance roughly (gamma/2)*sigma^2, so this strategy
trades small, diversified, cash-gated clips instead of concentrated bets:
- Universe: liquid mega-cap / index names only.
- Momentum gate: 5-day mean above 20-day mean (daily closes) to open.
- Cash gate: total stock exposure capped at 35% of equity; the rest
  stays in cash, which is the par floor the score is measured against.
- Clip cap: each order at most 2.5% of equity, each name at most 6%.
- Hard stop: exit a name down 3% from average cost (mark price).
- Flatten: everything closed before the deadline session ends.
Pure functions only; the live runner lives in bot.py.
"""

from __future__ import annotations

UNIVERSE = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META"]
MAX_EXPOSURE_FRAC = 0.35
MAX_NAME_FRAC = 0.06
CLIP_FRAC = 0.025
STOP_FRAC = -0.03
MIN_FILLS_TARGET = 16


def momentum_ok(closes: list[float]) -> bool:
    """True when the 5-day mean sits above the 20-day mean."""
    if len(closes) < 20:
        return False
    fast = sum(closes[-5:]) / 5.0
    slow = sum(closes[-20:]) / 20.0
    return slow > 0 and fast > slow


def clip_notional(equity: float, exposure: float, name_value: float) -> float:
    """Dollar size of the next clip, 0 when any cap binds."""
    if equity <= 0:
        return 0.0
    room_total = MAX_EXPOSURE_FRAC * equity - exposure
    room_name = MAX_NAME_FRAC * equity - name_value
    size = min(CLIP_FRAC * equity, room_total, room_name)
    return size if size >= 100.0 else 0.0


def stop_hit(avg_cost: float, mark: float) -> bool:
    if avg_cost <= 0 or mark <= 0:
        return False
    return (mark - avg_cost) / avg_cost <= STOP_FRAC


def plan_orders(
    equity: float,
    positions: dict[str, dict],
    momentum: dict[str, bool],
    fills_so_far: int,
) -> list[dict]:
    """Return [{'symbol','side','notional'}] for one tick.

    Stops first, then momentum-gated clips in universe order. If the
    momentum gate blocks everything and fills are still short of the
    activity target, fall back to half-size SPY/QQQ clips so the entry
    clears the >=10 fills gate without taking concentrated risk.
    """
    orders: list[dict] = []
    exposure = sum(abs(p["value"]) for p in positions.values())
    for sym, pos in positions.items():
        if pos["qty"] > 0 and stop_hit(pos["avg_cost"], pos["mark"]):
            orders.append({"symbol": sym, "side": "sell", "notional": pos["value"], "close": True})
            exposure -= abs(pos["value"])
    opened = 0
    for sym in UNIVERSE:
        if not momentum.get(sym, False):
            continue
        name_value = abs(positions.get(sym, {}).get("value", 0.0))
        size = clip_notional(equity, exposure, name_value)
        if size > 0:
            orders.append({"symbol": sym, "side": "buy", "notional": size})
            exposure += size
            opened += 1
    if opened == 0 and fills_so_far < MIN_FILLS_TARGET:
        for sym in ("SPY", "QQQ"):
            name_value = abs(positions.get(sym, {}).get("value", 0.0))
            size = clip_notional(equity, exposure, name_value) / 2.0
            if size >= 100.0:
                orders.append({"symbol": sym, "side": "buy", "notional": size})
                exposure += size
    return orders
