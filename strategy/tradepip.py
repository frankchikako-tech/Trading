import pandas as pd
import yfinance as yf
from datetime import datetime

# ------------------- MARTINGALE STRATEGY -------------------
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
        if result == 'loss':
            self.capital -= self.current_stake
            self.losses += 1
            if self.step < self.max_steps:
                self.current_stake *= 2
                self.step += 1
        elif result == 'win':
            self.capital += self.current_stake
            self.wins += 1
            self.current_stake = self.initial_stake
            self.step = 1

    def status(self):
        return f"Capital: {self.capital} | Stake: {self.current_stake} | Step: {self.step}"
    
    def get_winning_rate(self):
        total_trades = self.wins + self.losses
        if total_trades == 0:
            return 0
        return (self.wins / total_trades) * 100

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
def backtest_forex(strategy, symbol="EURUSD=X", start_date="2025-01-01", end_date="2025-12-31",
                   timeframe="1h", tp_pips=50, sl_pips=50):
    print(f"Downloading {symbol} historical data ({timeframe}) from {start_date} to {end_date}...")
    data = yf.download(symbol, start=start_date, end=end_date, interval=timeframe)
    
    prices = data['Close'].to_numpy().flatten().astype(float).tolist()
    volumes = data['Volume'].to_numpy().flatten().astype(float).tolist()

    print("Starting backtest...\n")

    pip_size = 0.0001  # EUR/USD pip size

    for i in range(14, len(prices)-1):
        slice_prices = prices[:i+1]
        slice_volumes = volumes[:i+1]

        # ---- Indicators ----
        rsi_series = calculate_rsi(slice_prices)
        rsi_value = rsi_series.iloc[-1]

        macd_line, signal_line = calculate_macd(slice_prices)
        macd_hist = macd_line.iloc[-1] - signal_line.iloc[-1]

        boj_signals = calculate_bull_of_japan(slice_prices, slice_volumes)
        boj_signal = boj_signals[-1]

        # ---- Decision ----
        decision = get_trade_signal(rsi_value, macd_hist, boj_signal)

        # ---- Real price TP/SL logic ----
        if decision in ["BUY", "SELL"]:
            entry_price = slice_prices[-1]
            next_price = prices[i+1]  # next candle price

            if decision == "BUY":
                if next_price >= entry_price + tp_pips * pip_size:
                    result = "win"
                elif next_price <= entry_price - sl_pips * pip_size:
                    result = "loss"
                else:
                    result = None  # no hit TP or SL
            elif decision == "SELL":
                if next_price <= entry_price - tp_pips * pip_size:
                    result = "win"
                elif next_price >= entry_price + sl_pips * pip_size:
                    result = "loss"
                else:
                    result = None

            # Apply trade if result is win/loss
            if result in ["win", "loss"]:
                strategy.trade(result)
        else:
            result = None

        # ---- Print trade info ----
        if decision in ["BUY", "SELL"] and result in ["win", "loss"]:
            print(f"Date: {data.index[i].date()} | RSI: {rsi_value:.2f} | MACD Hist: {macd_hist:.5f} | BOJ: {boj_signal} | Decision: {decision} | Result: {result}")
            print(strategy.status())
            print("-"*60)

    print("\nBacktesting finished.")
    total_trades = strategy.wins + strategy.losses
    print(f"Total Trades: {total_trades}")
    print(f"Wins: {strategy.wins}")
    print(f"Losses: {strategy.losses}")
    print(f"Winning Rate: {strategy.get_winning_rate():.2f}%")
    print(f"Final capital: {strategy.capital}")

# ------------------- RUN BACKTEST -------------------
if __name__ == "__main__":
    strategy = MartingaleStrategy(initial_capital=1000, initial_stake=1)
    backtest_forex(strategy, start_date="2025-01-01", end_date="2025-12-31", timeframe="1h", tp_pips=50, sl_pips=50)