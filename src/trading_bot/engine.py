from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from .config import StrategyConfig, UniverseMode
from .models import Bar, EngineState, Position, PositionStatus, Snapshot, TradeRecord
from .strategy import GoldenCrossStrategy


class TradingEngine:
    def __init__(self, config: StrategyConfig) -> None:
        self.config = config
        self.strategy = GoldenCrossStrategy(config)
        self.state = EngineState()
        self.cash = config.initial_cash
        self._last_universe_refresh_at: datetime | None = None
        self._cached_universe: list[str] = []

    def process_market(
        self,
        now: datetime,
        snapshots: dict[str, Snapshot],
        bars_by_symbol: dict[str, list[Bar]],
    ) -> None:
        self._roll_trading_day_if_needed(now)
        self._refresh_universe_if_needed(now, snapshots)

        if self.state.position is not None:
            self._process_exit(now, snapshots)
            return

        if not self._can_open_new_position(now):
            return

        for symbol in self._cached_universe:
            snapshot = snapshots.get(symbol)
            if snapshot is None:
                continue
            if not self._is_entry_filter_passed(snapshot):
                continue
            if not self.is_symbol_entry_allowed(symbol):
                continue
            bars = bars_by_symbol.get(symbol, [])
            if not self.strategy.should_enter(bars):
                continue

            qty = self._calc_quantity(snapshot.price)
            if qty <= 0:
                continue
            self._execute_buy(now, symbol, snapshot.price, qty)
            return

    def is_symbol_entry_allowed(self, symbol: str) -> bool:
        current = self.state.entries_by_symbol.get(symbol, 0)
        return current < self.config.max_entries_per_symbol_per_day

    def summary(self) -> dict[str, float | int]:
        return {
            "cash": round(self.cash, 2),
            "realized_pnl": round(self.state.realized_pnl, 2),
            "trade_count": len(self.state.trades),
        }

    def _roll_trading_day_if_needed(self, now: datetime) -> None:
        if self.state.trading_day == now.date():
            return
        self.state.trading_day = now.date()
        self.state.entries_by_symbol = defaultdict(int)
        self.state.realized_pnl = 0.0
        self.state.logs.append(f"[{now}] DAY_RESET")

    def _refresh_universe_if_needed(self, now: datetime, snapshots: dict[str, Snapshot]) -> None:
        if self._last_universe_refresh_at is None:
            self._cached_universe = self._build_universe(snapshots)
            self._last_universe_refresh_at = now
            return

        if now - self._last_universe_refresh_at >= timedelta(minutes=self.config.universe_refresh_minutes):
            self._cached_universe = self._build_universe(snapshots)
            self._last_universe_refresh_at = now

    def _build_universe(self, snapshots: dict[str, Snapshot]) -> list[str]:
        values = list(snapshots.values())
        top_n = self.config.universe_top_n

        if self.config.universe_mode == UniverseMode.VOLUME_TOP100:
            ranked = sorted(values, key=lambda x: x.volume, reverse=True)
            return [x.symbol for x in ranked[:top_n]]

        if self.config.universe_mode == UniverseMode.TURNOVER_TOP100:
            ranked = sorted(values, key=lambda x: x.turnover, reverse=True)
            return [x.symbol for x in ranked[:top_n]]

        # HYBRID: sum of volume-rank and turnover-rank (smaller is better)
        volume_ranked = sorted(values, key=lambda x: x.volume, reverse=True)
        turnover_ranked = sorted(values, key=lambda x: x.turnover, reverse=True)
        vol_rank = {s.symbol: idx for idx, s in enumerate(volume_ranked)}
        tnv_rank = {s.symbol: idx for idx, s in enumerate(turnover_ranked)}

        ranked = sorted(values, key=lambda x: vol_rank[x.symbol] + tnv_rank[x.symbol])
        return [x.symbol for x in ranked[:top_n]]

    def _can_open_new_position(self, now: datetime) -> bool:
        current_time = now.time()
        if current_time < self.config.entry_start_time:
            return False
        if current_time > self.config.entry_end_time:
            return False
        if self.state.realized_pnl <= self.config.daily_loss_limit:
            return False
        return True

    def _is_entry_filter_passed(self, snapshot: Snapshot) -> bool:
        if snapshot.vi or snapshot.halted or snapshot.managed:
            return False
        if snapshot.price >= self.config.max_symbol_price:
            return False
        if self.config.use_change_pct_filter and snapshot.change_pct < self.config.min_change_pct:
            return False
        return True

    def _calc_quantity(self, price: float) -> int:
        budget = min(self.cash, self.config.investment_per_trade)
        return int(budget // price)

    def _execute_buy(self, now: datetime, symbol: str, price: float, qty: int) -> None:
        notional = price * qty
        self.cash -= notional
        self.state.position = Position(
            symbol=symbol,
            quantity=qty,
            avg_price=price,
            entry_time=now,
            high_watermark=price,
        )
        self.state.entries_by_symbol[symbol] += 1
        self.state.status = PositionStatus.HOLDING
        self.state.logs.append(f"[{now}] [{symbol}] BUY {price:.2f} x {qty}")

    def _process_exit(self, now: datetime, snapshots: dict[str, Snapshot]) -> None:
        position = self.state.position
        if position is None:
            return
        snapshot = snapshots.get(position.symbol)
        if snapshot is None:
            return

        position.update_high(snapshot.price)
        reason = self.strategy.exit_reason(position, snapshot.price, now)
        if reason is None:
            return

        self._execute_sell(now, snapshot.price, reason)

    def _execute_sell(self, now: datetime, price: float, reason: str) -> None:
        position = self.state.position
        if position is None:
            return

        notional = price * position.quantity
        pnl = (price - position.avg_price) * position.quantity
        self.cash += notional
        self.state.realized_pnl += pnl
        self.state.trades.append(
            TradeRecord(
                symbol=position.symbol,
                entry_time=position.entry_time,
                exit_time=now,
                quantity=position.quantity,
                entry_price=position.avg_price,
                exit_price=price,
                pnl=pnl,
                exit_reason=reason,
            )
        )
        self.state.logs.append(f"[{now}] [{position.symbol}] SELL {price:.2f} x {position.quantity} ({reason})")
        self.state.position = None
        self.state.status = PositionStatus.DONE
