import pandas as pd
import yfinance as yf
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)


def get_prices(tickers):
    return {t: yf.Ticker(t).fast_info["last_price"] for t in tickers}


def rebalance(holdings, targets, prices, cash=0.0, threshold=0.05):
    assert abs(sum(targets.values()) - 1) < 1e-6, "Targets must sum to 100%"

    df = pd.DataFrame({"shares": holdings})
    df["price"] = pd.Series(prices)
    df["value"] = df["shares"] * df["price"]

    total = df["value"].sum() + cash
    df["current_weight"] = df["value"] / total
    df["target_weight"] = pd.Series(targets)
    df["drift"] = df["current_weight"] - df["target_weight"]

    df["target_value"] = df["target_weight"] * total
    df["trade_value"] = df["target_value"] - df["value"]

    # whole shares only (rounds toward zero)
    df["trade_shares"] = (df["trade_value"] / df["price"]).astype(int)

    # ignore holdings that haven't drifted far enough
    df.loc[df["drift"].abs() < threshold, "trade_shares"] = 0

    df["action"] = df["trade_shares"].apply(
        lambda x: "BUY" if x > 0 else ("SELL" if x < 0 else "HOLD")
    )
    return df


if __name__ == "__main__":
    df_in = pd.read_csv("portfolio.csv")
    holdings = dict(zip(df_in["ticker"], df_in["shares"]))
    targets = dict(zip(df_in["ticker"], df_in["target"]))
    prices = get_prices(list(holdings))
    result = rebalance(holdings, targets, prices)
    print(result.round(3))
    