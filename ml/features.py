import pandas as pd
import numpy as np
from strategy.ict import atr


def _base_features(df):
    d = df.copy()
    d["ret1"]  = d["Close"].pct_change()
    d["ret5"]  = d["Close"].pct_change(5)
    d["vol20"] = d["ret1"].rolling(20).std()
    d["atr14"] = atr(d)
    d["atr_ratio"] = d["atr14"] / d["atr14"].rolling(50).mean()
    d["ema20"] = d["Close"].ewm(span=20, adjust=False).mean()
    d["ema50"] = d["Close"].ewm(span=50, adjust=False).mean()
    d["ema_gap"] = (d["ema20"] - d["ema50"]) / d["Close"]
    delta = d["Close"].diff()
    up = delta.clip(lower=0).rolling(14).mean()
    dn = -delta.clip(upper=0).rolling(14).mean()
    d["rsi"] = 100 - 100 / (1 + up / dn)
    d["hour"] = d.index.hour
    d["dow"]  = d.index.dayofweek
    d["body"] = (d["Close"] - d["Open"]) / d["Open"]
    d["range"] = (d["High"] - d["Low"]) / d["Open"]
    d["pos_in_range"] = (d["Close"] - d["Low"]) / (d["High"] - d["Low"] + 1e-9)
    return d


def add_htf_features(d_h1, mtf):
    for tf in ("W", "D", "H4"):
        df = mtf.get(tf)
        if df is None or df.empty:
            d_h1[f"{tf}_ema20_ratio"] = 0.0
            d_h1[f"{tf}_ret5"] = 0.0
            continue
        ema20 = df["Close"].ewm(span=20, adjust=False).mean()
        ema20 = ema20.reindex(d_h1.index, method="ffill")
        d_h1[f"{tf}_ema20_ratio"] = (d_h1["Close"] - ema20) / ema20
        ret5 = df["Close"].pct_change(5).reindex(d_h1.index, method="ffill")
        d_h1[f"{tf}_ret5"] = ret5.fillna(0.0)

    signs = (
        np.sign(d_h1["W_ema20_ratio"]).fillna(0)
        + np.sign(d_h1["D_ema20_ratio"]).fillna(0)
        + np.sign(d_h1["H4_ema20_ratio"]).fillna(0)
    )
    d_h1["htf_alignment"] = signs
    return d_h1


def make_features(df_h1, mtf=None):
    d = _base_features(df_h1)
    if mtf:
        d = add_htf_features(d, mtf)

    cols = ["ret1", "ret5", "vol20", "atr14", "atr_ratio", "ema_gap", "rsi",
            "hour", "dow", "body", "range", "pos_in_range"]
    if mtf:
        cols += ["W_ema20_ratio", "W_ret5",
                 "D_ema20_ratio", "D_ret5",
                 "H4_ema20_ratio", "H4_ret5",
                 "htf_alignment"]
    return d, cols


def triple_barrier(df, tp_mult=2.0, sl_mult=1.0, horizon=16):
    y = np.zeros(len(df), dtype=int)
    a = atr(df).values
    for i in range(len(df) - horizon):
        if np.isnan(a[i]):
            continue
        entry = df["Close"].iloc[i]
        tp = entry + tp_mult * a[i]
        sl = entry - sl_mult * a[i]
        fut = df.iloc[i + 1:i + 1 + horizon]
        for _, r in fut.iterrows():
            if r["High"] >= tp:
                y[i] = 1
                break
            if r["Low"] <= sl:
                y[i] = -1
                break
    return y