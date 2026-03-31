from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum


class PositionStatus(str, Enum):
    WATCHING = "WATCHING"
    HOLDING = "HOLDING"
    DONE = "DONE"
    FAILED = "FAILED"


@dataclass(slots=True)
class Bar:
    symbol: str
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(slots=True)
class Snapshot:
    symbol: str
    price: float
    change_pct: float
    volume: float
    turnover: float
    vi: bool = False
    halted: bool = False
    managed: bool = False


@dataclass(slots=True)
class Position:
    symbol: str
    quantity: int
    avg_price: float
    entry_time: datetime
    high_watermark: float

    def update_high(self, price: float) -> None:
        if price > self.high_watermark:
            self.high_watermark = price

    def pnl_pct(self, current_price: float) -> float:
        return (current_price - self.avg_price) / self.avg_price


@dataclass(slots=True)
class TradeRecord:
    symbol: str
    entry_time: datetime
    exit_time: datetime
    quantity: int
    entry_price: float
    exit_price: float
    pnl: float
    exit_reason: str


@dataclass(slots=True)
class EngineState:
    trading_day: date | None = None
    status: PositionStatus = PositionStatus.WATCHING
    realized_pnl: float = 0.0
    entries_by_symbol: dict[str, int] = field(default_factory=dict)
    position: Position | None = None
    trades: list[TradeRecord] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
