import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# =============================
# CONFIG
# =============================
SYMBOL = "EURUSD=X"
TIMEFRAME = "15m"
START_DATE = f"{datetime.now().year}-01-01"
END_DATE = datetime.now().strftime("%Y-%m-%d")

INITIAL_CAPITAL = 127
RISK_PER_TRADE = 0.02

ATR_PERIOD = 14
SL_MULTIPLIER = 1.5
TP_MULTIPLIER = 3

MODE = "BACKTEST"  # BACKTEST | LIVE
TRADE_HISTORY_FILE = "trade_history.csv"


# =============================
# INDICATORS
# =============================
def rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    rs = gain.rolling(period).mean() / loss.rolling(period).mean()
    return 100 - (100 / (1 + rs))


def macd(series):
    fast = series.ewm(span=12).mean()
    slow = series.ewm(span=26).mean()
    macd = fast - slow
    signal = macd.ewm(span=9).mean()
    return macd, signal


def atr(data, period=14):
    high_low = data["High"] - data["Low"]
    high_close = abs(data["High"] - data["Close"].shift())
    low_close = abs(data["Low"] - data["Close"].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    return ranges.max(axis=1).rolling(period).mean()


# =============================
# BULL OF JAPAN (INSTITUTIONAL)
# =============================
def bull_of_japan(data):
    ema50 = data["Close"].ewm(span=50).mean()
    ema200 = data["Close"].ewm(span=200).mean()

    close = data["Close"].iloc[-1]

    if (
        close > ema50.iloc[-1]
        and close > ema200.iloc[-1]
        and ema50.iloc[-1] > ema200.iloc[-1]
    ):
        return "BUY"

    if (
        close < ema50.iloc[-1]
        and close < ema200.iloc[-1]
        and ema50.iloc[-1] < ema200.iloc[-1]
    ):
        return "SELL"

    return "HOLD"


# =============================
# DECISION ENGINE
# =============================
def decision_engine(rsi_val, macd_val, macd_sig, boj):
    signals = []

    # RSI
    signals.append("BUY" if rsi_val < 30 else "SELL" if rsi_val > 70 else "HOLD")

    # MACD
    signals.append("BUY" if macd_val > macd_sig else "SELL")

    # BOJ
    signals.append(boj)

    if signals.count("BUY") == 3:
        return "BUY"
    if signals.count("SELL") == 3:
        return "SELL"
    return "HOLD"


# =============================
# BACKTEST / LIVE ENGINE
# =============================
def run_engine():
    data = yf.download(SYMBOL, interval=TIMEFRAME, start=START_DATE, end=END_DATE)
    data.dropna(inplace=True)

    capital = INITIAL_CAPITAL
    position = None
    entry = sl = tp = 0
    trade_log = []

    data["ATR"] = atr(data)
    data["RSI"] = rsi(data["Close"])
    data["MACD"], data["MACD_SIG"] = macd(data["Close"])

    for i in range(200, len(data)):
        slice_data = data.iloc[:i]
        price = slice_data["Close"].iloc[-1]
        time = slice_data.index[-1]

        signal = decision_engine(
            slice_data["RSI"].iloc[-1],
            slice_data["MACD"].iloc[-1],
            slice_data["MACD_SIG"].iloc[-1],
            bull_of_japan(slice_data),
        )

        atr_val = slice_data["ATR"].iloc[-1]

        # BUY
        if signal == "BUY" and position is None:
            risk = capital * RISK_PER_TRADE
            position = risk / price
            entry = price
            sl = entry - SL_MULTIPLIER * atr_val
            tp = entry + TP_MULTIPLIER * atr_val

            trade_log.append({"Time": time, "Type": "BUY", "Price": entry})

        # EXIT
        elif position is not None:
            if price <= sl or price >= tp:
                pnl = position * (price - entry)
                capital += pnl
                trade_log.append({
                    "Time": time,
                    "Type": "SELL",
                    "Price": price,
                    "PnL": pnl,
                    "Capital": capital
                })
                position = None

    pd.DataFrame(trade_log).to_csv(TRADE_HISTORY_FILE, index=False)
    print(f"Final Capital: ${capital:.2f}")
    print(f"Trades saved to {TRADE_HISTORY_FILE}")

    visualize_trades(data, trade_log)


# =============================
# VISUALIZATION
# =============================
def visualize_trades(data, trades):
    plt.figure(figsize=(14, 6))
    plt.plot(data["Close"], label="Price")

    for t in trades:
        if t["Type"] == "BUY":
            plt.scatter(t["Time"], t["Price"], marker="^")
        else:
            plt.scatter(t["Time"], t["Price"], marker="v")

    plt.title("Trade Visualization")
    plt.legend()
    plt.show()


# =============================
# RUN
# =============================
if __name__ == "__main__":
    run_engine()
