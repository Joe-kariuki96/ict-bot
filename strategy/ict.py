import numpy as np
import pandas as pd


def pivots(df, left=2, right=2):
    h, l = df["High"].values, df["Low"].values
    n = len(df)
    sh = np.zeros(n, bool)
    sl = np.zeros(n, bool)
    for i in range(left, n - right):
        if h[i] == h[i - left:i + right + 1].max():
            sh[i] = True
        if l[i] == l[i - left:i + right + 1].min():
            sl[i] = True
    return sh, sl


def market_structure(df):
    sh, sl = pivots(df)
    events = []
    last_sh = last_sl = None
    trend = 0
    for i in range(len(df)):
        if sh[i]:
            last_sh = df["High"].iloc[i]
        if sl[i]:
            last_sl = df["Low"].iloc[i]
        close = df["Close"].iloc[i]
        if last_sh and close > last_sh:
            kind = "BOS" if trend >= 0 else "CHoCH"
            events.append({"i": i, "type": kind, "dir": 1, "level": last_sh})
            trend = 1
            last_sh = None
        if last_sl and close < last_sl:
            kind = "BOS" if trend <= 0 else "CHoCH"
            events.append({"i": i, "type": kind, "dir": -1, "level": last_sl})
            trend = -1
            last_sl = None
    return events


def fair_value_gaps(df):
    out = []
    for i in range(2, len(df)):
        h2, l2 = df["High"].iloc[i - 2], df["Low"].iloc[i - 2]
        h0, l0 = df["High"].iloc[i],     df["Low"].iloc[i]
        if l0 > h2:
            out.append({"i": i, "dir": 1,  "top": l0, "bottom": h2, "filled": False})
        if h0 < l2:
            out.append({"i": i, "dir": -1, "top": l2, "bottom": h0, "filled": False})
    for g in out:
        after = df.iloc[g["i"] + 1:]
        if g["dir"] == 1 and (after["Low"] <= g["bottom"]).any():
            g["filled"] = True
        if g["dir"] == -1 and (after["High"] >= g["top"]).any():
            g["filled"] = True
    return [g for g in out if not g["filled"]]


def order_blocks(df, struct_events, atr_series, disp_mult=1.5):
    obs = []
    for ev in struct_events:
        i = ev["i"]
        d = ev["dir"]
        body = abs(df["Close"].iloc[i] - df["Open"].iloc[i])
        a = atr_series.iloc[i]
        if np.isnan(a) or body < disp_mult * a:
            continue
        for j in range(i - 1, max(i - 6, 0), -1):
            if d == 1 and df["Close"].iloc[j] < df["Open"].iloc[j]:
                obs.append({"i": j, "dir": 1,
                            "top": df["High"].iloc[j], "bottom": df["Low"].iloc[j]})
                break
            if d == -1 and df["Close"].iloc[j] > df["Open"].iloc[j]:
                obs.append({"i": j, "dir": -1,
                            "top": df["High"].iloc[j], "bottom": df["Low"].iloc[j]})
                break
    live = []
    for ob in obs:
        after = df.iloc[ob["i"] + 1:]
        if ob["dir"] == 1 and (after["Low"] > ob["bottom"]).all():
            live.append(ob)
        elif ob["dir"] == -1 and (after["High"] < ob["top"]).all():
            live.append(ob)
    return live


def liquidity_levels(df, left=3, right=3):
    sh, sl = pivots(df, left, right)
    eq_highs = [df["High"].iloc[i] for i in np.where(sh)[0]]
    eq_lows  = [df["Low"].iloc[i]  for i in np.where(sl)[0]]
    return {"highs": eq_highs[-5:], "lows": eq_lows[-5:]}


def atr(df, n=14):
    h, l, c = df["High"], df["Low"], df["Close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()