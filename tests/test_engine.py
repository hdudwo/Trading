from __future__ import annotations

import unittest
from datetime import datetime, timedelta

from trading_bot.config import StrategyConfig, UniverseMode
from trading_bot.engine import TradingEngine
from trading_bot.models import Bar, Snapshot


def _make_cross_bars(symbol: str, base_dt: datetime) -> list[Bar]:
    closes = [100.0] * 20 + [105.0]
    bars: list[Bar] = []
    for i, close in enumerate(closes):
        ts = base_dt + timedelta(minutes=5 * i)
        bars.append(Bar(symbol=symbol, ts=ts, open=close, high=close, low=close, close=close, volume=1000))
    return bars


class TestTradingEngine(unittest.TestCase):
    def test_buy_then_take_profit_sell(self) -> None:
        config = StrategyConfig(
            initial_cash=1_000_000,
            investment_per_trade=300_000,
            universe_mode=UniverseMode.TURNOVER_TOP100,
            use_change_pct_filter=False,
        )
        engine = TradingEngine(config)

        symbol = "AAA"
        base_dt = datetime(2026, 3, 31, 9, 5)
        bars_by_symbol = {symbol: _make_cross_bars(symbol, base_dt)}

        now_entry = datetime(2026, 3, 31, 10, 45)
        snapshots_entry = {
            symbol: Snapshot(
                symbol=symbol,
                price=105.0,
                change_pct=0.0,
                volume=1_000_000,
                turnover=5_000_000_000,
            )
        }
        engine.process_market(now_entry, snapshots_entry, bars_by_symbol)
        self.assertIsNotNone(engine.state.position)
        self.assertEqual(engine.state.position.symbol, symbol)

        now_exit = datetime(2026, 3, 31, 10, 50)
        snapshots_exit = {
            symbol: Snapshot(
                symbol=symbol,
                price=106.2,  # +1.14%
                change_pct=0.0,
                volume=1_100_000,
                turnover=5_500_000_000,
            )
        }
        engine.process_market(now_exit, snapshots_exit, bars_by_symbol)
        self.assertIsNone(engine.state.position)
        self.assertEqual(len(engine.state.trades), 1)
        self.assertEqual(engine.state.trades[0].exit_reason, "TAKE_PROFIT")

    def test_symbol_daily_max_entries(self) -> None:
        config = StrategyConfig(max_entries_per_symbol_per_day=2)
        engine = TradingEngine(config)
        engine.state.entries_by_symbol["AAA"] = 2
        self.assertFalse(engine.is_symbol_entry_allowed("AAA"))


if __name__ == "__main__":
    unittest.main()
