import streamlit as st
import sqlite3
import pandas as pd
import plotly.graph_objects as go
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.fetcher import fetch_mtf
from strategy.signals import build_context
from strategy.mtf import alignment as mtf_alignment
from config import Cfg

st.set_page_config(layout="wide", page_title="Trend Following Dashboard")
st.title("📈 Hedge Fund Trend Following Bot (1H Entry)")

sym = st.sidebar.selectbox("Symbol", Cfg.SYMBOLS)

with st.spinner(f"Loading {sym} across W / 4H / 1H ..."):
    mtf = fetch_mtf(sym)

h1 = mtf["H1"]
if h1.empty:
    st.error(f"No 1H data for {sym}. Yahoo may be rate-limiting — try again in a few minutes.")
    st.stop()

align = mtf_alignment(mtf)
ctx = build_context(h1)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Weekly bias", align["weekly_bias"])
c2.metric("4H bias", align["h4_bias"])
c3.metric("Allowed", f"{'L' if align['long_allowed'] else '–'}{'S' if align['short_allowed'] else '–'}")

if not (align["long_allowed"] or align["short_allowed"]):
    st.warning("🚫 MTF misalignment — bot will NOT fire in either direction right now.")

fig = go.Figure(go.Candlestick(x=h1.index, open=h1.Open, high=h1.High,
                               low=h1.Low, close=h1.Close, name=sym))

# Plot 20-period Donchian Breakout channels
h1['donchian_high'] = h1["High"].rolling(20).max()
h1['donchian_low'] = h1["Low"].rolling(20).min()

fig.add_trace(go.Scatter(x=h1.index, y=h1['donchian_high'], line=dict(color='green', width=1.5, dash='dot'), name='Donchian High'))
fig.add_trace(go.Scatter(x=h1.index, y=h1['donchian_low'], line=dict(color='red', width=1.5, dash='dot'), name='Donchian Low'))

fig.update_layout(height=600, xaxis_rangeslider_visible=False,
                  title=f"{sym} — 1H Chart with 20-period Donchian Breakout Levels")
st.plotly_chart(fig, use_container_width=True)
st.caption("Green dots = Breakout Buy Level · Red dots = Breakout Sell Level")

conn = sqlite3.connect(Cfg.DB_PATH)
try:
    logs = pd.read_sql("SELECT * FROM signals ORDER BY ts DESC LIMIT 100", conn)
except Exception:
    logs = pd.DataFrame()

st.subheader("Recent Signals")
if len(logs) > 0:
    st.dataframe(logs, use_container_width=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total", len(logs))
    c2.metric("Long / Short", f"{(logs.side=='LONG').sum()} / {(logs.side=='SHORT').sum()}")
    c3.metric("Avg RR", round(logs.rr.mean(), 2))
    c4.metric("Avg ML prob", round(logs.prob.mean(), 3))
else:
    st.info("No signals recorded yet. Run `python main.py` to start scanning the markets.")