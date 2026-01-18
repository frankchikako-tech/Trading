import pandas as pd
import yfinance as yf  # for live and historical forex data
from datetime import datetime, timedelta

# ------------------- MARTINGALE STRATEGY -------------------
class MartingaleStrategy:
    def __init__(self, initial_capital, initial_stake, max_steps=10):
        self.capital = initial_capital
        self.initial_stake = initial_stake
        self.current_stake = initial_stake
        self.step = 1
        self.max_steps = max_steps

    def trade(self, result):
        if result == 'loss':
            self.capital -= self.current_stake
            if self.step < self.max_steps:
                self.current_stake *= 2
                self.step += 1
        elif result == 'win':
            self.capital += self.current_stake
            self.current_stake = self.initial_stake
            self.step = 1

    def status(self):
        return f"Capital: {self.capital} | Stake: {self.current_stake} | Step: {self.step}"

# ------------------- INDICATORS -------------------
def calculate_rsi(prices, period=14):
    series = pd.Series(prices, dtype=float)
    delta = series.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=period, min_periods=1).mean()
    avg_loss = loss.rolling(window=period, min_periods=1).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(prices, short_period=12, long_period=26, signal_period=9):
    series = pd.Series(prices, dtype=float)
    short_ema = series.ewm(span=short_period, adjust=False).mean()
    long_ema = series.ewm(span=long_period, adjust=False).mean()
    macd_line = short_ema - long_ema
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    return macd_line, signal_line

def calculate_bull_of_japan(prices, volumes):
    signals = []
    for i in range(2, len(prices)):
        if prices[i] > prices[i-1] and prices[i-1] < prices[i-2] and volumes[i] > volumes[i-1]:
            signals.append("BULLISH")
        else:
            signals.append("NEUTRAL")
    # Add neutral for first two candles
    return ["NEUTRAL", "NEUTRAL"] + signals

# ------------------- DECISION ENGINE -------------------
def get_trade_signal(rsi, macd_hist, boj_signal):
    # Simplified conditions for backtest - RSI only
    if rsi < 30:
        return "BUY"
    elif rsi > 70:
        return "SELL"
    else:
        return "HOLD"

# ------------------- BACKTEST -------------------
def backtest_forex(strategy, symbol="EURUSD=X", years=3):
    # ------------------- LIVE DATA -------------------
    end = datetime.today()
    start = end - timedelta(days=365*years)

    # --- DOWNLOAD DATA (Yahoo Finance) ---
    # ✅ Place your API key here if using a paid data provider
    # Example: API_KEY = "YOUR_API_KEY"
    print(f"Downloading {symbol} historical data...")
    data = yf.download(symbol, start=start, end=end)

    prices = data['Close'].to_numpy().flatten().astype(float).tolist()
    volumes = data['Volume'].to_numpy().flatten().astype(float).tolist()

    print("Starting backtest...\n")
    
    for i in range(14, len(prices)):
        slice_prices = prices[:i+1]
        slice_volumes = volumes[:i+1]

        # RSI
        rsi_series = calculate_rsi(slice_prices)
        rsi_value = rsi_series.iloc[-1]

        # MACD
        macd_line, signal_line = calculate_macd(slice_prices)
        macd_hist = macd_line.iloc[-1] - signal_line.iloc[-1]

        # Bull of Japan
        boj_signals = calculate_bull_of_japan(slice_prices, slice_volumes)
        boj_signal = boj_signals[-1]

        # Decision
        decision = get_trade_signal(rsi_value, macd_hist, boj_signal)

        # Determine result based on price movement
        if decision == "BUY":
            result = "win" if slice_prices[-1] > slice_prices[-2] else "loss"
            strategy.trade(result)
        elif decision == "SELL":
            result = "win" if slice_prices[-1] < slice_prices[-2] else "loss"
            strategy.trade(result)
        else:
            result = None

        # Print status
        print(f"Date: {data.index[i].date()} | RSI: {rsi_value:.2f} | MACD Hist: {macd_hist:.5f} | BOJ: {boj_signal} | Decision: {decision} | Result: {result}")
        print(strategy.status())
        print("-"*60)

    print("\nBacktesting finished.")
    print(f"Final capital: {strategy.capital}")

# ------------------- RUN BACKTEST -------------------
if __name__ == "__main__":
    strategy = MartingaleStrategy(initial_capital=1000, initial_stake=1)
    backtest_forex(strategy)