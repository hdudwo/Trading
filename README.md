# Trading MVP (Korean Intraday Auto-Trading Core)

This repository contains a minimal trading core focused on the agreed MVP rules:

- Single strategy: 5-minute candle golden cross (`MA5` over `MA20`)
- One position at a time
- Same symbol max `2` entries per day
- Entry filters:
  - exclude `VI`, halted, managed symbols
  - symbol price `< 100000`
  - entry time window `09:05 ~ 15:00`
  - optional previous-day gain filter (default enabled, `>= 3%`)
- Exit rules:
  - take profit `+1%`
  - stop loss `-1%`
  - trailing stop `-1.5%` from peak
  - forced liquidation by `15:20`
- Daily loss guard: stop new entries once realized PnL <= `-30000`
- Universe mode supports:
  - `volume_top100`
  - `turnover_top100`
  - `hybrid_top100`

## Structure

```text
src/trading_bot/config.py
src/trading_bot/models.py
src/trading_bot/strategy.py
src/trading_bot/engine.py
src/trading_bot/backtest.py
tests/test_strategy.py
tests/test_engine.py
```

## Run Tests

```bash
python -m unittest discover -s tests -p "test_*.py"
```

## CSV Backtest Input Format

`backtest.py` expects rows with:

```text
timestamp,symbol,open,high,low,close,volume,turnover,change_pct,vi,halted,managed
```

- `timestamp`: `%Y-%m-%d %H:%M:%S`
- `vi`, `halted`, `managed`: `true/false`, `1/0`, or `yes/no`

## Example

```bash
PYTHONPATH=src python -m trading_bot.backtest --csv /path/to/data.csv --mode turnover_top100
```
