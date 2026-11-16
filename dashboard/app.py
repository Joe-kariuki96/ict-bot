import streamlit as st
import sqlite3
import pandas as pd
import plotly.graph_objects as go
import sys
import os

# --- THE FIX: Tell Python to look in the main ict-bot folder ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.fetcher import fetch_mtf
from strategy.signals import build_context
from strategy.mtf import alignment as mtf_alignment, htf_pois
from config import Cfg

st.set_page_config(layout="wide", page_title="ICT MTF Dashboard")
st.title("📈 ICT Multi-Timeframe Bot")

sym = st.sidebar.selectbox("Symbol", Cfg.SYMBOLS)

with st.spinner(f"Loading {sym} across W / D / 4H / 1H ..."):
    mtf = fetch_mtf(sym)

h1 = mtf["H1"]
if h1.empty:
    st.error(f"No 1H data for {sym}. Yahoo may be rate-limiting — try again in a few minutes.")
    st.stop()

align = mtf_alignment(mtf)
ctx = build_context(h1)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Weekly bias", align["weekly_bias"])
c2.metric("Daily bias", align["daily_bias"])
c3.metric("4H bias", align["h4_bias"])
c4.metric("Daily PD zone", f"{align['pd_zone']} ({align['pd_position']})")
c5.metric("Allowed", f"{'L' if align['long_allowed'] else '–'}{'S' if align['short_allowed'] else '–'}")

if not (align["long_allowed"] or align["short_allowed"]):
    st.warning("🚫 MTF misalignment — bot will NOT fire in either direction right now.")

fig = go.Figure(go.Candlestick(x=h1.index, open=h1.Open, high=h1.High,
                               low=h1.Low, close=h1.Close, name=sym))

for ob in ctx["obs"]:
    fig.add_hrect(y0=ob["bottom"], y1=ob["top"],
                  fillcolor="green" if ob["dir"] == 1 else "red",
                  opacity=0.20, line_width=0)

pois = htf_pois(mtf)
for ob in pois["H4"]["obs"]:
    fig.add_hrect(y0=ob["bottom"], y1=ob["top"],
                  fillcolor="rgba(120,120,120,0.25)", line_width=0)
for ob in pois["D"]["obs"]:
    fig.add_hrect(y0=ob["bottom"], y1=ob["top"],
                  fillcolor="rgba(60,60,60,0.25)", line_width=0)

fig.update_layout(height=600, xaxis_rangeslider_visible=False,
                  title=f"{sym} — 1H entries with D/4H order blocks")
st.plotly_chart(fig, use_container_width=True)
st.caption("Green/red = 1H OBs · grey = 4H OBs · dark grey = Daily OBs")

# --- THE FIX: Handle database safely if main.py hasn't run yet ---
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