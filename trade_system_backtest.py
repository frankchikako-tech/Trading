import pandas as pd
import matplotlib.pyplot as plt
from alpha_vantage.foreignexchange import ForeignExchange

# =============================
# CONFIG
# =============================
API_KEY = "324ZXLW156Z2WAOP"
SYMBOL_FROM = "EUR"
SYMBOL_TO = "USD"
TIMEFRAME = "15min"  # "1min", "5min", "15min", "30min", "60min"
SL_PIPS = 20
TP_PIPS = 40
PIP_SIZE = 0.0001
INITIAL_CAPITAL = 127
RISK_PER_TRADE = 0.02
TRADE_HISTORY_FILE = "trade_history_alpha.csv"

# =============================
# INDICATORS
# =============================
def rsi(prices, period=14):
    delta = prices.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def macd(prices):
    ema12 = prices.ewm(span=12, adjust=False).mean()
    ema26 = prices.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal = macd_line.ewm(span=9, adjust=False).mean()
    return macd_line, signal

# =============================
# BULL OF JAPAN (INSTITUTIONAL)
# =============================
def bull_of_japan(data):
    close = data["close"].squeeze()
    volume = data["volume"].squeeze()
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()
    avg_vol = volume.rolling(20).mean()

    last_close = close.iloc[-1].item()
    last_ema20 = ema20.iloc[-1].item()
    last_ema50 = ema50.iloc[-1].item()
    last_volume = volume.iloc[-1].item()
    last_avg_vol = avg_vol.iloc[-1].item()

    if last_close > last_ema50 and last_ema20 > last_ema50 and last_volume > last_avg_vol:
        return "BUY"
    if last_close < last_ema50 and last_ema20 < last_ema50 and last_volume > last_avg_vol:
        return "SELL"
    return "HOLD"

# =============================
# DECISION ENGINE
# =============================
def decision_engine(rsi_val, macd_val, macd_sig, boj_signal):
    signals = []

    rsi_val = float(rsi_val)
    macd_val = float(macd_val)
    macd_sig = float(macd_sig)

    if rsi_val < 30:
        signals.append("BUY")
    elif rsi_val > 70:
        signals.append("SELL")
    else:
        signals.append("HOLD")

    if macd_val > macd_sig:
        signals.append("BUY")
    elif macd_val < macd_sig:
        signals.append("SELL")
    else:
        signals.append("HOLD")

    signals.append(boj_signal)

    if signals.count("BUY") == 3:
        return "BUY"
    if signals.count("SELL") == 3:
        return "SELL"
    return "HOLD"

# =============================
# BACKTEST
# =============================
def backtest():
    fx = ForeignExchange(key=API_KEY, output_format='pandas')
    print(f"Downloading {SYMBOL_FROM}/{SYMBOL_TO} {TIMEFRAME} data...")
    data, _ = fx.get_currency_exchange_intraday(from_symbol=SYMBOL_FROM, to_symbol=SYMBOL_TO,
                                                interval=TIMEFRAME, outputsize='full')

    if data.empty:
        print("No data downloaded. Check API or timeframe.")
        return

    data.sort_index(inplace=True)
    data.rename(columns={"1. open": "open", "2. high": "high",
                         "3. low": "low", "4. close": "close"}, inplace=True)
    data["volume"] = 1  # Alpha Vantage intraday forex has no volume, use 1 as placeholder

    capital = INITIAL_CAPITAL
    position = None
    entry_price = 0
    trades = []

    for i in range(60, len(data)):
        slice_data = data.iloc[:i]
        close_series = slice_data["close"].astype(float)

        rsi_val = rsi(close_series).iloc[-1].item()
        macd_line, macd_signal = macd(close_series)
        macd_val = macd_line.iloc[-1].item()
        macd_sig = macd_signal.iloc[-1].item()
        boj_signal = bull_of_japan(slice_data)

        decision = decision_engine(rsi_val, macd_val, macd_sig, boj_signal)
        time = slice_data.index[-1]

        # BUY
        if decision == "BUY" and position is None:
            risk_amount = capital * RISK_PER_TRADE
            position = risk_amount / close_series.iloc[-1].item()
            entry_price = close_series.iloc[-1].item()

            sl = entry_price - SL_PIPS * PIP_SIZE
            tp = entry_price + TP_PIPS * PIP_SIZE

            trades.append({"Time": time, "Type": "BUY", "Price": entry_price, "SL": sl, "TP": tp})

        # EXIT
        if position is not None:
            price = close_series.iloc[-1].item()
            if price <= sl or price >= tp:
                pnl = (price - entry_price) * position
                capital += pnl
                trades.append({"Time": time, "Type": "SELL", "Price": price, "PnL": pnl, "Capital": capital})
                position = None

    trades_df = pd.DataFrame(trades)
    trades_df.to_csv(TRADE_HISTORY_FILE, index=False)

    print(f"Final Capital: ${capital:.2f}")
    print(f"Total trades: {len(trades)}")
    print(f"Trade history saved to {TRADE_HISTORY_FILE}")

    # VISUALIZE
    plt.figure(figsize=(14,6))
    plt.plot(data["close"], label="Price")
    for t in trades:
        if t["Type"] == "BUY":
            plt.scatter(t["Time"], t["Price"], color="green", marker="^")
        elif t["Type"] == "SELL":
            plt.scatter(t["Time"], t["Price"], color="red", marker="v")
    plt.title(f"{SYMBOL_FROM}/{SYMBOL_TO} Backtest")
    plt.legend()
    plt.show()

# =============================
# RUN BACKTEST
# =============================
if __name__ == "__main__":
    backtest()
