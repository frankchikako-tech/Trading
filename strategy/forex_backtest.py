import requests
import pandas as pd
import random
from datetime import datetime

# ===== MARTINGALE STRATEGY =====
class MartingaleStrategy:
    def __init__(self, initial_capital, initial_stake, max_steps=7):
        self.capital = initial_capital
        self.initial_stake = initial_stake
        self.current_stake = initial_stake
        self.step = 1
        self.max_steps = max_steps

    def trade(self, result):
        if result == "loss":
            self.capital -= self.current_stake
            if self.step < self.max_steps:
                self.current_stake *= 2
                self.step += 1
        elif result == "win":
            self.capital += self.current_stake
            self.current_stake = self.initial_stake
            self.step = 1

    def status(self):
        return f"Capital: {self.capital}, Stake: {self.current_stake}, Step: {self.step}"

# ===== DOWNLOAD HISTORICAL DATA =====
def download_eurusd_data(api_key, years=3):
    url = (
        "https://www.alphavantage.co/query?"
        "function=FX_DAILY&from_symbol=EUR&to_symbol=USD"
        f"&outputsize=full&apikey={api_key}"
    )
    response = requests.get(url)
    data = response.json().get("Time Series FX (Daily)", {})

    df = pd.DataFrame.from_dict(data).T
    df.index = pd.to_datetime(df.index)
    df.sort_index(inplace=True)

    # Filter to last ~years (approximately 252 trading days per year)
    cutoff = pd.Timestamp.now() - pd.DateOffset(years=years)
    df = df[df.index >= cutoff]

    df["close"] = df["4. close"].astype(float)
    return df

# ===== INDICATORS =====
def calculate_rsi(prices, period=14):
    series = pd.Series(prices)
    delta = series.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=period, min_periods=1).mean()
    avg_loss = loss.rolling(window=period, min_periods=1).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(prices):
    series = pd.Series(prices)
    ema12 = series.ewm(span=12, adjust=False).mean()
    ema26 = series.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_hist = macd_line - signal_line
    return macd_hist

def calculate_bull_of_japan(prices, volumes):
    signals = []
    for i in range(2, len(prices)):
        if prices[i] > prices[i - 1] and prices[i - 1] < prices[i - 2] and volumes[i] > volumes[i - 1]:
            signals.append("BULLISH")
        else:
            signals.append("NEUTRAL")
    return signals

def get_trade_signal(rsi, macd_hist_val, boj):
    if rsi < 30 and macd_hist_val > 0 and boj == "BULLISH":
        return "BUY"
    if rsi > 70 and macd_hist_val < 0 and boj == "BEARISH":
        return "SELL"
    return "HOLD"

# ===== BACKTEST =====
def backtest_eurusd(strategy, df):
    price_list = df["close"].tolist()
    volume_dummy = [1] * len(price_list)

    trades_log = []

    for i in range(26, len(price_list)):
        window_prices = price_list[: i + 1]
        window_volumes = volume_dummy[: i + 1]

        rsi_val = calculate_rsi(window_prices).iloc[-1]
        macd_hist_val = calculate_macd(window_prices).iloc[-1]
        boj_val = calculate_bull_of_japan(window_prices, window_volumes)[-1]

        decision = get_trade_signal(rsi_val, macd_hist_val, boj_val)

        result = None
        if decision == "BUY" or decision == "SELL":
            result = "win" if random.random() < 0.52 else "loss"
            strategy.trade(result)

        trades_log.append(
            {
                "date": df.index[i],
                "decision": decision,
                "rsi": rsi_val,
                "macd_hist": macd_hist_val,
                "boj": boj_val,
                "result": result,
                "capital": strategy.capital,
                "stake": strategy.current_stake,
                "step": strategy.step,
            }
        )
    return trades_log

# ===== MAIN =====
if __name__ == "__main__":
    API_KEY = "7PH79X9WSOXQ186F"  # <- replace with your key

    print("Downloading EUR/USD historical data...")
    eurusd_df = download_eurusd_data(API_KEY, years=3)

    print("Starting backtest...")
    strat = MartingaleStrategy(initial_capital=1000, initial_stake=1)

    log = backtest_eurusd(strat, eurusd_df)

    print("\nBacktesting finished.")
    print(f"Final capital: {strat.capital}\n")

    # show first 20 trades
    for entry in log[:20]:
        print(entry)