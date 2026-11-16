import numpy as np
import pandas as pd
from strategy.ict import market_structure


def compute_bias(df):
    if df.empty or len(df) < 50:
        return "neutral", {"reason": "insufficient data"}

    struct = market_structure(df)
    last_dir = struct[-1]["dir"] if struct else 0

    ema20 = df["Close"].ewm(span=20, adjust=False).mean().iloc[-1]
    ema50 = df["Close"].ewm(span=50, adjust=False).mean().iloc[-1]
    price = df["Close"].iloc[-1]

    stack_bull = price > ema20 > ema50
    stack_bear = price < ema20 < ema50

    if last_dir == 1 and stack_bull:
        return "bull", {"struct": "BOS-up", "ema": "stack-bull", "price": float(price)}
    if last_dir == -1 and stack_bear:
        return "bear", {"struct": "BOS-down", "ema": "stack-bear", "price": float(price)}
    if last_dir == 1 or stack_bull:
        return "lean-bull", {"struct": "BOS-up" if last_dir == 1 else "none",
                             "ema": "up" if stack_bull else "mixed"}
    if last_dir == -1 or stack_bear:
        return "lean-bear", {"struct": "BOS-down" if last_dir == -1 else "none",
                             "ema": "down" if stack_bear else "mixed"}
    return "neutral", {"struct": "none", "ema": "mixed"}


def premium_discount(daily_df, lookback=60):
    if daily_df.empty or len(daily_df) < 20:
        return "equilibrium", 0.5
    recent = daily_df.iloc[-lookback:]
    hi = recent["High"].max()
    lo = recent["Low"].min()
    rng = hi - lo
    if rng <= 0:
        return "equilibrium", 0.5
    pos = float(np.clip((daily_df["Close"].iloc[-1] - lo) / rng, 0, 1))
    if pos < 0.4:
        return "discount", pos
    if pos > 0.6:
        return "premium", pos
    return "equilibrium", pos


def alignment(mtf):
    w_bias, w_detail = compute_bias(mtf["W"])
    d_bias, d_detail = compute_bias(mtf["D"])
    h4_bias, h4_detail = compute_bias(mtf["H4"])
    pd_zone, pd_pos = premium_discount(mtf["D"])

    long_ok = (
        w_bias in ("bull", "lean-bull", "neutral")
        and d_bias in ("bull", "lean-bull")
        and h4_bias in ("bull", "lean-bull")
        and pd_zone in ("discount", "equilibrium")
    )
    short_ok = (
        w_bias in ("bear", "lean-bear", "neutral")
        and d_bias in ("bear", "lean-bear")
        and h4_bias in ("bear", "lean-bear")
        and pd_zone in ("premium", "equilibrium")
    )

    return {
        "weekly_bias": w_bias,
        "daily_bias": d_bias,
        "h4_bias": h4_bias,
        "pd_zone": pd_zone,
        "pd_position": round(pd_pos, 3),
        "long_allowed": bool(long_ok),
        "short_allowed": bool(short_ok),
        "detail": {"w": w_detail, "d": d_detail, "h4": h4_detail},
    }


def htf_pois(mtf):
    from strategy.ict import order_blocks, fair_value_gaps, atr as _atr, market_structure as _ms
    out = {"D": {"obs": [], "fvgs": []}, "H4": {"obs": [], "fvgs": []}}
    for tf in ("D", "H4"):
        df = mtf[tf]
        if df.empty or len(df) < 100:
            continue
        a = _atr(df)
        struct = _ms(df)
        out[tf]["obs"] = order_blocks(df, struct, a)
        out[tf]["fvgs"] = fair_value_gaps(df)
    return out