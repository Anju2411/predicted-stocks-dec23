import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "python"))
from strategy import clip_notional, momentum_ok, plan_orders, stop_hit


def test_momentum():
    assert momentum_ok([100.0] * 15 + [101, 102, 103, 104, 105])
    assert not momentum_ok([100.0] * 15 + [99, 98, 97, 96, 95])
    assert not momentum_ok([100.0] * 10)


def test_caps():
    assert clip_notional(100_000, 0, 0) == 2_500
    assert clip_notional(100_000, 35_000, 0) == 0
    assert clip_notional(100_000, 0, 6_000) == 0


def test_stop_and_plan():
    assert stop_hit(100, 96.9)
    assert not stop_hit(100, 98)
    orders = plan_orders(100_000, {}, {"SPY": True, "QQQ": True}, 0)
    assert [o["symbol"] for o in orders] == ["SPY", "QQQ"]
    fallback = plan_orders(100_000, {}, {}, 0)
    assert [o["symbol"] for o in fallback] == ["SPY", "QQQ"]
    assert all(o["notional"] == 1_250 for o in fallback)
    stopped = plan_orders(
        100_000,
        {"AAPL": {"qty": 10, "avg_cost": 200, "mark": 190, "value": 1900}},
        {}, 20)
    assert stopped[0]["side"] == "sell" and stopped[0]["close"]


if __name__ == "__main__":
    test_momentum(); test_caps(); test_stop_and_plan()
    print("all strategy tests passed")
