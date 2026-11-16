INSTRUMENTS = {
    "XAUUSD": {
        "name": "Gold",
        "yf_ticker": "GC=F",
        "fallback": "XAUUSD=X",
        "point_value": 0.01,
        "spread_points": 30,
        "killzones_utc": [(7, 10), (12, 15)],
        "min_prob": 0.62,
        "atr_sl_mult": 1.0,
    },
    "XAGUSD": {
        "name": "Silver",
        "yf_ticker": "SI=F",
        "fallback": "XAGUSD=X",
        "point_value": 0.001,
        "spread_points": 25,
        "killzones_utc": [(7, 10), (12, 15)],
        "min_prob": 0.65,
        "atr_sl_mult": 1.2,
    },
    "US30": {
        "name": "Dow Jones",
        "yf_ticker": "YM=F",
        "fallback": "^DJI",
        "point_value": 1.0,
        "spread_points": 3,
        "killzones_utc": [(13, 20)],
        "min_prob": 0.60,
        "atr_sl_mult": 1.2,
    },
    "SP500": {
        "name": "S&P 500",
        "yf_ticker": "ES=F",
        "fallback": "^GSPC",
        "point_value": 0.25,
        "spread_points": 2,
        "killzones_utc": [(13, 20)],
        "min_prob": 0.62,
        "atr_sl_mult": 1.0,
    },
}


def get(symbol: str) -> dict:
    if symbol not in INSTRUMENTS:
        raise KeyError(f"Unknown symbol {symbol}. Choose from {list(INSTRUMENTS)}")
    return INSTRUMENTS[symbol]