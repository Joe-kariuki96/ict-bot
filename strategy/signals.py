import numpy as np
import pandas as pd
from strategy.ict import (market_structure, fair_value_gaps, order_blocks,
                          liquidity_levels, atr)
from strategy.mtf import alignment as mtf_alignment
from config import Cfg
import instruments


def in_killzone(ts, killzones):
    if not killzones:
        return True
    h = ts.tz_convert("UTC").hour
    for start, end in killzones:
        if start <= h < end:
            return True
    return False


def adjust_for_spread(entry, sl, tp, side, spread_points, point_value):
    half = (spread_points / 2) * point_value
    if side == "LONG":
        return entry, sl - half, tp - half
    return entry, sl + half, tp + half


def build_context(df):
    df = df.copy()
    df["ATR"] = atr(df)
    struct = market_structure(df)
    fvgs   = fair_value_gaps(df)
    obs    = order_blocks(df, struct, df["ATR"])
    liq    = liquidity_levels(df)
    return {"df": df, "struct": struct, "fvgs": fvgs, "obs": obs, "liq": liq}


def generate_signal(ctx, ml_prob_long, ml_prob_short, symbol=None, mtf=None):
    df = ctx["df"]
    price = df["Close"].iloc[-1]
    a = df["ATR"].iloc[-1]
    if np.isnan(a) or a == 0:
        return None

    meta = instruments.get(symbol) if symbol else {
        "min_prob": Cfg.MIN_PROB, "atr_sl_mult": 1.2,
        "killzones_utc": None, "spread_points": 0, "point_value": 0.0,
    }

    if Cfg.USE_KILLZONES and not in_killzone(df.index[-1], meta["killzones_utc"]):
        return None

    align = mtf_alignment(mtf) if mtf else {"long_allowed": True, "short_allowed": True,
                                             "weekly_bias": "?", "daily_bias": "?",
                                             "h4_bias": "?", "pd_zone": "?"}
    if not align["long_allowed"] and not align["short_allowed"]:
        return None

    last_struct = ctx["struct"][-1] if ctx["struct"] else None
    if not last_struct:
        return None

    min_prob = max(Cfg.MIN_PROB, meta["min_prob"])
    atr_mult = meta["atr_sl_mult"]
    align_note = (f"W={align['weekly_bias'][:4]} D={align['daily_bias'][:4]} "
                  f"4H={align['h4_bias'][:4]} PD={align['pd_zone'][:4]}")

    if last_struct["dir"] == 1 and ml_prob_long >= min_prob and align["long_allowed"]:
        poi = [o for o in ctx["obs"] if o["dir"] == 1 and o["bottom"] <= price <= o["top"] * 1.002]
        poi += [g for g in ctx["fvgs"] if g["dir"] == 1 and g["bottom"] <= price <= g["top"] * 1.002]
        if not poi:
            return None
        entry = price
        sl = min(p["bottom"] for p in poi) - atr_mult * 0.25 * a
        targets = [h for h in ctx["liq"]["highs"] if h > entry + a]
        tp = min(targets) if targets else entry + 3 * a
        entry, sl, tp = adjust_for_spread(entry, sl, tp, "LONG",
                                          meta["spread_points"], meta["point_value"])
        risk = entry - sl
        if risk <= 0:
            return None
        rr = (tp - entry) / risk
        if rr < Cfg.RR_MIN:
            return None
        return {"side": "LONG", "entry": entry, "sl": sl, "tp": tp,
                "rr": round(rr, 2), "prob": round(ml_prob_long, 3),
                "confluence": f"MTF aligned ({align_note}) + 1H OB/FVG + BOS"}

    if last_struct["dir"] == -1 and ml_prob_short >= min_prob and align["short_allowed"]:
        poi = [o for o in ctx["obs"] if o["dir"] == -1 and o["bottom"] * 0.998 <= price <= o["top"]]
        poi += [g for g in ctx["fvgs"] if g["dir"] == -1 and g["bottom"] * 0.998 <= price <= g["top"]]
        if not poi:
            return None
        entry = price
        sl = max(p["top"] for p in poi) + atr_mult * 0.25 * a
        targets = [l for l in ctx["liq"]["lows"] if l < entry - a]
        tp = max(targets) if targets else entry - 3 * a
        entry, sl, tp = adjust_for_spread(entry, sl, tp, "SHORT",
                                          meta["spread_points"], meta["point_value"])
        risk = sl - entry
        if risk <= 0:
            return None
        rr = (entry - tp) / risk
        if rr < Cfg.RR_MIN:
            return None
        return {"side": "SHORT", "entry": entry, "sl": sl, "tp": tp,
                "rr": round(rr, 2), "prob": round(ml_prob_short, 3),
                "confluence": f"MTF aligned ({align_note}) + 1H OB/FVG + BOS"}

    return None