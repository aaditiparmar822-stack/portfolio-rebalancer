import pandas as pd
import streamlit as st
from rebalancer import rebalance, get_prices

st.title("Portfolio Rebalancer")
st.write("Edit the table below. Use the empty row at the bottom to add a stock, "
         "and tick a row's box on the left and press Delete to remove it.")

default = pd.DataFrame({
    "ticker": ["VOO", "VXUS", "BND"],
    "shares": [10.0, 25.0, 30.0],
    "target_%": [60.0, 25.0, 15.0],
})

edited = st.data_editor(default, num_rows="dynamic", use_container_width=True)

cash = st.number_input("Extra cash to invest", min_value=0.0, value=0.0)
threshold = st.slider("Drift threshold (%)", 0, 10, 5) / 100

if st.button("Rebalance"):
    df = edited.dropna(subset=["ticker", "shares", "target_%"]).copy()
    df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()
    df = df[df["ticker"] != ""]

    if df.empty:
        st.error("Add at least one stock.")
        st.stop()
    if df["ticker"].duplicated().any():
        st.error("Each ticker should appear only once.")
        st.stop()

    total_target = df["target_%"].sum()
    if abs(total_target - 100) > 0.01:
        st.error(f"Your targets add up to {total_target:.1f}%. They need to add up to 100%.")
        st.stop()

    holdings = dict(zip(df["ticker"], df["shares"]))
    targets = dict(zip(df["ticker"], df["target_%"] / 100))

    prices, bad = {}, []
    for t in holdings:
        try:
            p = get_prices([t])[t]
            if p is None or p != p:
                raise ValueError
            prices[t] = p
        except Exception:
            bad.append(t)

    if bad:
        st.error(f"Couldn't find prices for: {', '.join(bad)}. Check the ticker symbols.")
        st.stop()

    result = rebalance(holdings, targets, prices, cash=cash, threshold=threshold)
    st.dataframe(result.round(3))
    st.bar_chart(result[["current_weight", "target_weight"]])
