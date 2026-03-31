from __future__ import annotations

import unittest
from datetime import datetime, timedelta

from trading_bot.config import StrategyConfig
from trading_bot.models import Bar, Position
from trading_bot.strategy import GoldenCrossStrategy


def _make_bars_for_cross(symbol: str = "AAA") -> list[Bar]:
    start = datetime(2026, 3, 31, 9, 0)
    bars: list[Bar] = []
    # First 20 bars flat (no cross), last bar jumps to create cross.
    closes = [100.0] * 20 + [105.0]
    for i, close in enumerate(closes):
        ts = start + timedelta(minutes=5 * i)
        bars.append(Bar(symbol=symbol, ts=ts, open=close, high=close, low=close, close=close, volume=1000))
    return bars


class TestGoldenCrossStrategy(unittest.TestCase):
    def test_should_enter_on_cross(self) -> None:
        strategy = GoldenCrossStrategy(StrategyConfig())
        bars = _make_bars_for_cross()
        self.assertTrue(strategy.should_enter(bars))

    def test_exit_take_profit(self) -> None:
        strategy = GoldenCrossStrategy(StrategyConfig())
        position = Position(
            symbol="AAA",
            quantity=10,
            avg_price=100.0,
            entry_time=datetime(2026, 3, 31, 9, 30),
            high_watermark=101.0,
        )
        reason = strategy.exit_reason(position, 101.5, datetime(2026, 3, 31, 10, 0))
        self.assertEqual(reason, "TAKE_PROFIT")


if __name__ == "__main__":
    unittest.main()
