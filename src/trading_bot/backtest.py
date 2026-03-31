from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime

from .config import StrategyConfig, UniverseMode
from .engine import TradingEngine
from .models import Bar, Snapshot


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "y"}


def run_backtest_from_csv(csv_path: str, config: StrategyConfig) -> TradingEngine:
    engine = TradingEngine(config)
    bars_by_symbol: dict[str, list[Bar]] = defaultdict(list)
    grouped_rows: dict[datetime, list[dict[str, str]]] = defaultdict(list)

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ts = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S")
            grouped_rows[ts].append(row)

    for ts in sorted(grouped_rows.keys()):
        snapshots: dict[str, Snapshot] = {}
        for row in grouped_rows[ts]:
            symbol = row["symbol"]
            snapshot = Snapshot(
                symbol=symbol,
                price=float(row["close"]),
                change_pct=float(row.get("change_pct", "0")),
                volume=float(row.get("volume", "0")),
                turnover=float(row.get("turnover", "0")),
                vi=_as_bool(row.get("vi", "false")),
                halted=_as_bool(row.get("halted", "false")),
                managed=_as_bool(row.get("managed", "false")),
            )
            bar = Bar(
                symbol=symbol,
                ts=ts,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume", "0")),
            )
            snapshots[symbol] = snapshot
            bars = bars_by_symbol[symbol]
            bars.append(bar)
            if len(bars) > 500:
                bars.pop(0)

        engine.process_market(ts, snapshots, bars_by_symbol)

    return engine


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Backtest 5m golden-cross MVP strategy.")
    parser.add_argument("--csv", required=True, help="Path to candle snapshot csv")
    parser.add_argument(
        "--mode",
        choices=[m.value for m in UniverseMode],
        default=UniverseMode.TURNOVER_TOP100.value,
        help="Universe mode",
    )
    parser.add_argument("--disable-change-filter", action="store_true")
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    config = StrategyConfig(
        universe_mode=UniverseMode(args.mode),
        use_change_pct_filter=not args.disable_change_filter,
    )
    engine = run_backtest_from_csv(args.csv, config)

    result = engine.summary()
    print("==== Backtest Summary ====")
    print(f"Cash: {result['cash']}")
    print(f"RealizedPnL: {result['realized_pnl']}")
    print(f"Trades: {result['trade_count']}")
    if engine.state.trades:
        print("==== Trades ====")
        for t in engine.state.trades:
            print(
                f"{t.symbol} {t.entry_time} -> {t.exit_time} "
                f"qty={t.quantity} entry={t.entry_price:.2f} exit={t.exit_price:.2f} "
                f"pnl={t.pnl:.2f} reason={t.exit_reason}"
            )


if __name__ == "__main__":
    main()
