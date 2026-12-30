"""Browser interface for Malinie Le Malécot's Black-Scholes pricer."""
import math
import streamlit as st
import pandas as pd
import altair as alt
from black_scholes_final import black_scholes, volatilite_implicite

st.set_page_config(page_title="Black-Scholes Option Pricer", page_icon="📈", layout="wide")
st.title("Black-Scholes Option Pricer")
st.caption("European options • Quantitative finance project by Malinie Le Malécot")
with st.sidebar:
    st.header("Model parameters")
    S = st.number_input("Spot price (€)", min_value=0.01, max_value=1000000.0, value=100.0, step=1.0, format="%.2f")
    K = st.number_input("Strike price (€)", min_value=0.01, max_value=1000000.0, value=100.0, step=1.0, format="%.2f")
    T = st.number_input("Maturity (years)", min_value=0.001, max_value=50.0, value=1.0, step=0.1, format="%.3f")
    r = st.number_input("Risk-free rate (%)", min_value=-50.0, max_value=50.0, value=3.0, step=0.25) / 100
    sigma = st.number_input("Volatility (%)", min_value=0.01, max_value=500.0, value=20.0, step=1.0) / 100
    st.divider()
    st.caption("Assumptions: European exercise, no dividends, constant volatility and risk-free rate.")

params = (S, K, T, r, sigma)
b = black_scholes(*params)
a, c, d = st.columns(3)
a.metric("Call value", f"€{b['call']:,.4f}")
c.metric("Put value", f"€{b['put']:,.4f}")
d.metric("Put-call parity residual", f"{b['parite']:.2e} €")

st.subheader("Option Greeks")
rows = [
    ("Delta", b["delta_call"], b["delta_put"]),
    ("Gamma", b["gamma"], b["gamma"]),
    ("Vega / 1 volatility point", b["vega"], b["vega"]),
    ("Theta / day", b["theta_call"], b["theta_put"]),
    ("Rho / 1 interest-rate point", b["rho_call"], b["rho_put"]),
]
greeks = pd.DataFrame(rows, columns=["Sensitivity", "Call", "Put"]).set_index("Sensitivity")
st.dataframe(greeks.style.format("{:.6f}"), use_container_width=True)

st.subheader("Sensitivity analysis")
axis = st.radio("Vary a parameter", ["Spot", "Volatility", "Maturity", "Interest rate"], horizontal=True)
ranges = {
    "Spot": (S * 0.5, S * 1.5, 0, 1, "Spot price (€)"),
    "Volatility": (sigma * 0.25, sigma * 2, 4, 100, "Volatility (%)"),
    "Maturity": (T * 0.1, T * 2, 2, 1, "Maturity (years)"),
    "Interest rate": (r - 0.05, r + 0.05, 3, 100, "Interest rate (%)"),
}
lo, hi, idx, factor, label = ranges[axis]
points = []
for i in range(81):
    x = lo + (hi - lo) * i / 80
    p = list(params)
    p[idx] = x
    values = black_scholes(*p)
    for option in ("call", "put"):
        points.append({label: x * factor, "Price (€)": values[option], "Option": option.upper()})
chart = alt.Chart(pd.DataFrame(points)).mark_line(strokeWidth=2.7).encode(
    x=alt.X(label, type="quantitative", scale=alt.Scale(zero=False)),
    y=alt.Y("Price (€):Q"),
    color=alt.Color("Option:N", scale=alt.Scale(domain=["CALL", "PUT"], range=["#00877c", "#d05a42"])),
    tooltip=[alt.Tooltip(label, type="quantitative", format=".4f"), "Option:N", alt.Tooltip("Price (€):Q", format=".4f")],
).properties(height=320).interactive()
st.altair_chart(chart, use_container_width=True)

st.subheader("Implied volatility")
left, right = st.columns(2)
kind = left.selectbox("Option type", ["Call", "Put"])
price = right.number_input("Observed market price (€)", min_value=0.0, max_value=100000000.0, value=9.4134, step=0.1, format="%.4f")
try:
    iv = volatilite_implicite(S, K, T, r, price, kind.lower())
    st.metric("Implied volatility", f"{iv * 100:.4f}%")
except (ValueError, ArithmeticError):
    discounted_strike = K * math.exp(-r * T)
    minimum = max(0, S - discounted_strike) if kind == "Call" else max(0, discounted_strike - S)
    maximum = S if kind == "Call" else discounted_strike
    st.warning(f"No finite implied volatility found. The market price must be in [{minimum:.4f}, {maximum:.4f}) € and within the model's numerical range.")

with st.expander("Model details"):
    st.table(pd.DataFrame({"Parameter": ["d1", "d2", "N(d1)", "N(d2)"], "Value": [b["d1"], b["d2"], b["Nd1"], b["Nd2"]]}).style.format({"Value": "{:.6f}"}))
    st.latex(r"C=S N(d_1)-K e^{-rT}N(d_2)")
    st.latex(r"P=K e^{-rT}N(-d_2)-S N(-d_1)")
    st.write("Implied volatility is solved by bisection. The parity residual checks the numerical consistency of the theoretical prices; it is not a market-arbitrage signal.")

st.divider()
st.caption("Educational model. No live market data or investment advice. Original project and source code:")
st.link_button("View source code on GitHub", "https://github.com/malinielemalecot1-rgb/Black-Scholes-Option-Pricer")
