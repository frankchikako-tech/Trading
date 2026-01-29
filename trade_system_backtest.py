import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta

# =================== MARTINGALE STRATEGY ===================
class MartingaleStrategy:
    def __init__(self, initial_capital, initial_stake, max_steps=5):
        self.capital = initial_capital
        self.initial_stake = initial_stake
        self.current_stake = initial_stake
        self.step = 1
        self.max_steps = max_steps
        self.wins = 0
        self.losses = 0

    def trade(self, result):
        if result == "loss":
            self.capital -= self.current_stake
            self.losses += 1
            if self.step < self.max_steps:
                self.current_stake *= 2
                self.step += 1

        elif result == "win":
            self.capital += self.current_stake
            self.wins += 1
            self.current_stake = self.initial_stake
            self.step = 1

    def get_winning_rate(self):
        total = self.wins + self.losses
        return (self.wins / total) * 100 if total > 0 else 0

    def status(self):
        return f"Capital: {round(self.capital,2)} | Stake: {self.current_stake} | Step: {self.step}"


# =================== INDICATORS ===================
def calculate_rsi(prices, period=14):
    arr = np.asarray(prices).ravel()
    series = pd.Series(arr)
    delta = series.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def calculate_macd(prices):
    arr = np.asarray(prices).ravel()
    series = pd.Series(arr)

    ema12 = series.ewm(span=12, adjust=False).mean()
    ema26 = series.ewm(span=26, adjust=False).mean()

    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()

    return macd, signal


def calculate_bull_of_japan(prices, volumes):
    p = np.asarray(prices).ravel()
    v = np.asarray(volumes).ravel()

    if len(p) < 2:
        return "NEUTRAL"

    if p[-1] > p[-2] and v[-1] > v[-2]:
        return "BULLISH"
    elif p[-1] < p[-2] and v[-1] > v[-2]:
        return "BEARISH"
    else:
        return "NEUTRAL"


# =================== DECISION ENGINE ===================
def get_trade_signal(rsi, macd_hist, boj):
    signals = []

    signals.append("BUY" if rsi < 30 else "SELL" if rsi > 70 else "HOLD")
    signals.append("BUY" if macd_hist > 0 else "SELL" if macd_hist < 0 else "HOLD")
    signals.append("BUY" if boj == "BULLISH" else "SELL" if boj == "BEARISH" else "HOLD")

    if signals.count("BUY") == 3:
        return "BUY"
    elif signals.count("SELL") == 3:
        return "SELL"
    else:
        return "HOLD"


# =================== BACKTEST ===================
def backtest_forex(
    strategy,
    symbol="EURUSD=X",
    timeframe="15m",
    tp_pips=50,
    sl_pips=50,
    max_trade_candles=20
):
    end_date = datetime.now()
    start_date = end_date - timedelta(days=59)  # Yahoo 15m limit

    print(f"\nDownloading {symbol} {timeframe} data...")
    data = yf.download(symbol, start=start_date, end=end_date, interval=timeframe)

    prices = data["Close"].values
    volumes = data["Volume"].values
    pip_size = 0.0001

    trades = []

    for i in range(50, len(prices) - 1):
        rsi = calculate_rsi(prices[:i+1]).iloc[-1]
        macd, signal = calculate_macd(prices[:i+1])
        macd_hist = macd.iloc[-1] - signal.iloc[-1]
        boj = calculate_bull_of_japan(prices[:i+1], volumes[:i+1])

        decision = get_trade_signal(rsi, macd_hist, boj)

        if decision not in ["BUY", "SELL"]:
            continue

        entry_price = prices[i]
        entry_time = data.index[i]

        result = None
        exit_price = None
        exit_time = None

        # ===== MULTI-CANDLE TP / SL =====
        for j in range(i + 1, min(i + max_trade_candles, len(prices))):
            price = prices[j]

            if decision == "BUY":
                if price >= entry_price + tp_pips * pip_size:
                    result = "win"
                elif price <= entry_price - sl_pips * pip_size:
                    result = "loss"

            elif decision == "SELL":
                if price <= entry_price - tp_pips * pip_size:
                    result = "win"
                elif price >= entry_price + sl_pips * pip_size:
                    result = "loss"

            if result:
                exit_price = price
                exit_time = data.index[j]
                break

        if result:
            strategy.trade(result)

            trades.append({
                "Entry Time": entry_time,
                "Exit Time": exit_time,
                "Direction": decision,
                "Entry Price": entry_price,
                "Exit Price": exit_price,
                "Result": result.upper(),
                "Capital After Trade": round(strategy.capital, 2),
                "Stake Used": strategy.current_stake
            })

            print(f"{entry_time} | {decision} | {result.upper()} | {strategy.status()}")

    # =================== SAVE CSV ===================
    df = pd.DataFrame(trades)
    df.to_csv("trade_history.csv", index=False)

    print("\n📁 Trades saved to trade_history.csv")

    print("\n===== BACKTEST SUMMARY =====")
    print(f"Total Trades: {strategy.wins + strategy.losses}")
    print(f"Wins: {strategy.wins}")
    print(f"Losses: {strategy.losses}")
    print(f"Win Rate: {strategy.get_winning_rate():.2f}%")
    print(f"Final Capital: {round(strategy.capital,2)}")


# =================== RUN ===================
if __name__ == "__main__":
    strategy = MartingaleStrategy(initial_capital=1000, initial_stake=1)
    backtest_forex(strategy)

