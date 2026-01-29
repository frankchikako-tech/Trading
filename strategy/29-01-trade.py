import pandas as pd
import yfinance as yf
from datetime import datetime

# =================== MARTINGALE STRATEGY ===================
class MartingaleStrategy:
    def __init__(self, initial_capital, initial_stake, max_steps=7):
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
    series = pd.Series(prices, dtype=float)
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(prices, short=12, long=26, signal=9):
    series = pd.Series(prices, dtype=float)
    ema_short = series.ewm(span=short, adjust=False).mean()
    ema_long = series.ewm(span=long, adjust=False).mean()
    macd_line = ema_short - ema_long
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    return macd_line, signal_line

def calculate_bull_of_japan(prices, volumes):
    signals = ["NEUTRAL", "NEUTRAL"]
    for i in range(2, len(prices)):
        if prices[i] > prices[i-1] and prices[i-1] < prices[i-2] and volumes[i] > volumes[i-1]:
            signals.append("BULLISH")
        else:
            signals.append("NEUTRAL")
    return signals

# =================== DECISION ENGINE ===================
def get_trade_signal(rsi_value, macd_hist, boj_signal):
    # RSI signal
    if rsi_value < 30:
        rsi_signal = "BUY"
    elif rsi_value > 70:
        rsi_signal = "SELL"
    else:
        rsi_signal = "HOLD"

    # MACD signal
    if macd_hist > 0:
        macd_signal = "BUY"
    elif macd_hist < 0:
        macd_signal = "SELL"
    else:
        macd_signal = "HOLD"

    # Bull of Japan signal
    if boj_signal == "BULLISH":
        boj_signal_final = "BUY"
    else:
        boj_signal_final = "HOLD"

    signals = [rsi_signal, macd_signal, boj_signal_final]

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
    start_date=None,
    end_date=None,
    tp_pips=50,
    sl_pips=50
):
    if start_date is None:
        start_date = f"{datetime.now().year}-01-01"
    if end_date is None:
        end_date = datetime.now().strftime("%Y-%m-%d")

    print(f"Downloading {symbol} ({timeframe}) from {start_date} to {end_date}")
    data = yf.download(symbol, start=start_date, end=end_date, interval=timeframe)

    prices = data["Close"].values
    volumes = data["Volume"].values
    pip_size = 0.0001

    for i in range(30, len(prices) - 1):
        slice_prices = prices[:i+1]
        slice_volumes = volumes[:i+1]

        rsi_value = calculate_rsi(slice_prices).iloc[-1]
        macd_line, signal_line = calculate_macd(slice_prices)
        macd_hist = macd_line.iloc[-1] - signal_line.iloc[-1]
        boj_signal = calculate_bull_of_japan(slice_prices, slice_volumes)[-1]

        decision = get_trade_signal(rsi_value, macd_hist, boj_signal)

        if decision in ["BUY", "SELL"]:
            entry = slice_prices[-1]
            next_price = prices[i+1]

            if decision == "BUY":
                result = "win" if next_price >= entry + tp_pips * pip_size else \
                         "loss" if next_price <= entry - sl_pips * pip_size else None
            else:
                result = "win" if next_price <= entry - tp_pips * pip_size else \
                         "loss" if next_price >= entry + sl_pips * pip_size else None

            if result:
                strategy.trade(result)
                print(
                    f"{data.index[i]} | RSI:{rsi_value:.2f} | MACD:{macd_hist:.5f} | BOJ:{boj_signal} | "
                    f"{decision} | {result.upper()}"
                )
                print(strategy.status())
                print("-" * 60)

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
