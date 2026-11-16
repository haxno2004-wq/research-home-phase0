import csv
from pathlib import Path

REQUIRED = {"date", "open", "high", "low", "close", "volume"}

def analyse_rows(rows):
    if len(rows) < 21:
        raise ValueError("At least 21 daily OHLCV rows are required.")
    closes = [float(r["close"]) for r in rows]
    volumes = [float(r["volume"]) for r in rows]
    sma20 = sum(closes[-20:]) / 20
    prior_high = max(float(r["high"]) for r in rows[-21:-1])
    avg_volume20 = sum(volumes[-20:]) / 20
    last = rows[-1]
    last_close, last_volume = float(last["close"]), float(last["volume"])
    if last_close > prior_high and last_volume > avg_volume20:
        signal = "BREAKOUT_CANDIDATE"
    elif last_close > sma20:
        signal = "ABOVE_20_DAY_SMA"
    else:
        signal = "NO_BULLISH_SIGNAL"
    return {
        "signal": signal,
        "date": last.get("date", ""),
        "close": round(last_close, 4),
        "sma20": round(sma20, 4),
        "prior_20_day_high": round(prior_high, 4),
        "volume": last_volume,
        "average_volume20": round(avg_volume20, 2),
        "warning": "Educational paper analysis only. Not financial advice. No broker connection or live trading."
    }

def analyse_csv(path):
    with open(path, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV has no header row.")
        normalized = {name.strip().lower(): name for name in reader.fieldnames}
        missing = REQUIRED - set(normalized)
        if missing:
            raise ValueError("CSV missing columns: " + ", ".join(sorted(missing)))
        rows = []
        for raw in reader:
            rows.append({key: raw[original] for key, original in normalized.items()})
    return analyse_rows(rows)

def run(payload):
    path = payload.get("csv_path")
    if not path:
        return {
            "message": "Paper Trading Lab is ready. Supply a CSV path to calculate a sample signal.",
            "required_columns": sorted(REQUIRED),
            "safety": "Paper-only. No live trading."
        }
    result = analyse_csv(Path(path))
    result["message"] = "CSV analysis completed."
    return result
