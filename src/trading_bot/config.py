from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from enum import Enum


class UniverseMode(str, Enum):
    VOLUME_TOP100 = "volume_top100"
    TURNOVER_TOP100 = "turnover_top100"
    HYBRID_TOP100 = "hybrid_top100"


@dataclass(slots=True)
class StrategyConfig:
    ma_fast_period: int = 5
    ma_slow_period: int = 20

    # Entry time guard
    entry_start_time: time = time(9, 5)
    entry_end_time: time = time(15, 0)

    # Force close time
    force_exit_time: time = time(15, 20)

    # Filters
    max_symbol_price: float = 100000.0
    use_change_pct_filter: bool = True
    min_change_pct: float = 3.0

    # Risk
    take_profit_pct: float = 0.01
    stop_loss_pct: float = -0.01
    trailing_stop_pct: float = 0.015
    daily_loss_limit: float = -30000.0
    max_entries_per_symbol_per_day: int = 2

    # Capital
    initial_cash: float = 1000000.0
    investment_per_trade: float = 300000.0

    # Universe
    universe_mode: UniverseMode = UniverseMode.TURNOVER_TOP100
    universe_top_n: int = 100
    universe_refresh_minutes: int = 5
