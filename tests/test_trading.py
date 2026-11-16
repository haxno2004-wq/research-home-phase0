import pytest

from modules.trading.agent import analyse_rows, analyse_csv, REQUIRED


def _rows(n=25, breakout=False):
    rows = []
    for i in range(n):
        high = float(i) + 2
        close = float(i) + 1
        volume = "1000"
        if breakout and i == n - 1:
            close = "101.0"   # above every prior high of the last 20 days
            high = "100.0"
            volume = "2000"   # above the 20-day average volume
        rows.append({"date": f"2026-01-{i+1:02d}", "open": "1", "high": str(high),
                     "low": "1", "close": str(close), "volume": volume})
    return rows


def test_trading_rejects_short_history():
    with pytest.raises(ValueError):
        analyse_rows(_rows(20))


def test_trading_flags_breakout_candidate():
    result = analyse_rows(_rows(25, breakout=True))
    assert result["signal"] == "BREAKOUT_CANDIDATE"
    assert "paper" in result["warning"].lower()


def test_trading_no_breakout_without_volume_and_high():
    result = analyse_rows(_rows(25))
    assert result["signal"] in {"ABOVE_20_DAY_SMA", "NO_BULLISH_SIGNAL"}


def test_analyse_csv_reads_stdlib_csv(tmp_path):
    rows = _rows(25, breakout=True)
    lines = [",".join(sorted(REQUIRED))]
    for r in rows:
        lines.append(",".join(r[k] for k in sorted(REQUIRED)))
    path = tmp_path / "sample.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = analyse_csv(path)
    assert result["signal"] == "BREAKOUT_CANDIDATE"
