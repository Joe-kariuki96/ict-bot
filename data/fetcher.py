import yfinance as yf
import pandas as pd
import time
from config import Cfg
from data.cache import get_cached
import instruments


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.title)
    needed = ["Open", "High", "Low", "Close", "Volume"]
    for c in needed:
        if c not in df.columns:
            df[c] = 0
    df = df[needed]
    df.index = pd.to_datetime(df.index, utc=True)
    df = df[~df.index.duplicated(keep="last")]
    return df.dropna(subset=["Open", "High", "Low", "Close"])


def _yf(ticker: str, interval: str, period: str) -> pd.DataFrame:
    try:
        # Pause for 2 seconds before making the request to avoid rate limits
        time.sleep(2)
        return yf.download(ticker, interval=interval, period=period,
                           progress=False, auto_adjust=False)
    except Exception:
        return pd.DataFrame()


def _fetch_one(symbol: str, interval: str, period: str) -> pd.DataFrame:
    meta = instruments.get(symbol)
    df = _yf(meta["yf_ticker"], interval, period)
    if df.empty and meta.get("fallback"):
        # Pause again if we have to try the fallback ticker
        time.sleep(2)
        df = _yf(meta["fallback"], interval, period)
    return _clean(df)


def _resample_4h(df_1h: pd.DataFrame) -> pd.DataFrame:
    if df_1h.empty:
        return df_1h
    agg = {"Open": "first", "High": "max", "Low": "min",
           "Close": "last", "Volume": "sum"}
    df4 = df_1h.resample("4h", label="left", closed="left").agg(agg).dropna()
    if len(df4) > 1:
        df4 = df4.iloc[:-1]
    return df4


def fetch(symbol: str, interval=None, period=None) -> pd.DataFrame:
    interval = interval or Cfg.TIMEFRAME
    period = period or Cfg.LOOKBACK
    return get_cached(f"{symbol}:{interval}:{period}", ttl_seconds=60,
                      fetch_fn=lambda: _fetch_one(symbol, interval, period))


def fetch_mtf(symbol: str) -> dict:
    wk = get_cached(f"{symbol}:1wk", 3600, lambda: _fetch_one(symbol, "1wk", "10y"))
    d  = get_cached(f"{symbol}:1d",  3600, lambda: _fetch_one(symbol, "1d",  "2y"))
    h1 = get_cached(f"{symbol}:1h",  60,   lambda: _fetch_one(symbol, "1h",  "730d"))
    h4 = _resample_4h(h1)

    if len(h1) < 2000:
        print(f"[warn] {symbol}: only {len(h1)} 1H bars. Yahoo may be truncated — retry later.")

    return {"W": wk, "D": d, "H4": h4, "H1": h1}