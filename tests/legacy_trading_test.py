import pandas as pd
import pytest
from modules.trading.agent import calculate_signals

def test_trading_rejects_short_history():
    frame = pd.DataFrame({"date": range(10), "open": [1]*10, "high": [2]*10,
                          "low": [0.5]*10, "close": [1]*10, "volume": [100]*10})
    with pytest.raises(ValueError):
        calculate_signals(frame)

def test_trading_returns_paper_only():
    n = 25
    frame = pd.DataFrame({"date": pd.date_range("2026-01-01", periods=n),
                          "open": [100+i for i in range(n)],
                          "high": [101+i for i in range(n)],
                          "low": [99+i for i in range(n)],
                          "close": [100+i for i in range(n)],
                          "volume": [1000]*n})
    result = calculate_signals(frame)
    assert result["mode"] == "PAPER_RESEARCH_ONLY"
    assert result["signal"] in {"WATCH", "POTENTIAL_BREAKOUT"}
