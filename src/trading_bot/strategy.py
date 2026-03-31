from __future__ import annotations

from datetime import datetime

from .config import StrategyConfig
from .models import Bar, Position


class GoldenCrossStrategy:
    def __init__(self, config: StrategyConfig) -> None:
        self.config = config

    def should_enter(self, bars: list[Bar]) -> bool:
        fast = self.config.ma_fast_period
        slow = self.config.ma_slow_period
        required = slow + 1

        if len(bars) < required:
            return False

        closes = [b.close for b in bars]
        prev_fast = sum(closes[-(fast + 1) : -1]) / fast
        prev_slow = sum(closes[-(slow + 1) : -1]) / slow
        curr_fast = sum(closes[-fast:]) / fast
        curr_slow = sum(closes[-slow:]) / slow
        return prev_fast <= prev_slow and curr_fast > curr_slow

    def exit_reason(self, position: Position, price: float, now: datetime) -> str | None:
        pnl_pct = position.pnl_pct(price)
        drawdown_pct = (price - position.high_watermark) / position.high_watermark

        if pnl_pct <= self.config.stop_loss_pct:
            return "STOP_LOSS"
        if pnl_pct >= self.config.take_profit_pct:
            return "TAKE_PROFIT"
        if drawdown_pct <= -self.config.trailing_stop_pct:
            return "TRAILING_STOP"
        if now.time() >= self.config.force_exit_time:
            return "TIME_EXIT"
        return None
