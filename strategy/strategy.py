class MartingaleStrategy:
    def __init__(self, initial_capital, initial_stake, max_steps=7):
        self.capital = initial_capital
        self.initial_stake = initial_stake
        self.current_stake = initial_stake
        self.step = 1
        self.max_steps = max_steps

    def trade(self, result):
        if result == 'loss':
            # 1️⃣ Lose the current stake
            self.capital -= self.current_stake

            # 2️⃣ Move to next step (double stake)
            if self.step < self.max_steps:
                self.current_stake *= 2
                self.step += 1

        elif result == 'win':
            # 1️⃣ Win the current stake
            self.capital += self.current_stake

            # 2️⃣ Reset after win
            self.current_stake = self.initial_stake
            self.step = 1

    def status(self):
        return f"Capital: {self.capital}, Stake: {self.current_stake}, Step: {self.step}"
    
    def get_status(self):
        return self.capital, self.current_stake, self.step








#test run
#if __name__ == "__main__":
 #   initial_capital = 127
  #  initial_stake = 1
   # strategy = MartingaleStrategy(initial_capital, initial_stake)
    #trade_sequence = ['loss', 'loss', 'win', 'loss', 'loss', 'loss', 'win']
    #print("Start")
    #print(f"Capital: {strategy.capital}, Stake: {strategy.current_stake}\n")
    #for i, result in enumerate(trade_sequence,start=1):
     #   strategy.trade(result)
      #  capital, stake, step = strategy.get_status()
       # print(f"Trade {i}: {result.upper():4}|"
        #      f" Capital: {capital:>4} |"
         #     f" Next Stake: {stake:<3} |"
          #    f" Step: {step}")
              

import pandas as pd

def calculate_rsi(prices, period=14):
    # Convert the list of prices to a pandas Series
    prices_series = pd.Series(prices)

    # Calculate the difference in price from one period to the next
    delta = prices_series.diff()

    # Separate gains and losses
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    # Calculate the average gain and loss
    average_gain = gain.rolling(window=period, min_periods=1).mean()
    average_loss = loss.rolling(window=period, min_periods=1).mean()

    # Calculate the RSI
    rs = average_gain / average_loss
    rsi = 100 - (100 / (1 + rs))

    return rsi


def generate_rsi_signals(rsi, buy_threshold=30, sell_threshold=70):
    signals = []
    for value in rsi:
        if value < buy_threshold:
            signals.append('buy')
        elif value > sell_threshold:
            signals.append('sell')
        else:
            signals.append('hold')
    return signals


def trade_with_signals(strategy, price_data, rsi_period=14, buy_threshold=30, sell_threshold=70):
    # Calculate RSI from price data
    rsi = calculate_rsi(price_data, period=rsi_period)

    # Generate signals based on RSI
    signals = generate_rsi_signals(rsi, buy_threshold, sell_threshold)

    # Loop through the price data and signals
    for i in range(len(price_data)):
        signal = signals[i]
        
        if signal == 'buy':
            # Execute martingale trade
            strategy.trade('buy')
            # Print or log the trade details
            print(f"Trade {i + 1}: {signal.upper():4} | Capital: {strategy.capital} | Stake: {strategy.current_stake} | Step: {strategy.step}")
        else:
            # No trade if signal is not 'buy'
            print(f"Trade {i + 1}: {signal.upper():4} | No trade executed.")

# Sample usage
#if __name__ == "__main__":
    # Example price data (list of closing prices)
 #   price_data = [100, 102, 101, 99, 98, 97, 96, 95, 94, 93,]
  #  volume_data = [10, 12, 11, 15, 14, 13, 16, 18, 17, 19]
    
   # initial_capital = 127
    #initial_stake = 1
    #strategy = MartingaleStrategy(initial_capital=127, initial_stake=1)

    #trade_with_all_signals(strategy, price_data, volume_data)




def calculate_macd(prices, short_period=12, long_period=26, signal_period=9):
    # Convert prices to a pandas Series
    prices_series = pd.Series(prices)
    
    # Calculate the short-term and long-term EMAs
    short_ema = prices_series.ewm(span=short_period, adjust=False).mean()
    long_ema = prices_series.ewm(span=long_period, adjust=False).mean()
    
    # Calculate the MACD line
    macd_line = short_ema - long_ema
    
    # Calculate the signal line (9-period EMA of the MACD line)
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    
    return macd_line, signal_line    

def calculate_bull_of_japan(prices, volumes):
    """
    A basic implementation of the Bull of Japan indicator. This example checks for bullish candlestick patterns and volume confirmation.
    """
    signals = []
    for i in range(2, len(prices)):
        # Example: Bullish Engulfing Pattern
        if prices[i] > prices[i-1] and prices[i-1] < prices[i-2] and volumes[i] > volumes[i-1]:
            signals.append('BULLISH')
        else:
            signals.append('NEUTRAL')
    
    return signals


def get_trade_signal(rsi_value, macd_hist, bull_of_japan_signal):
    """
    Unified decision engine.
    Returns: 'BUY', 'SELL', or 'HOLD'
    """

    # BUY condition
    if rsi_value < 40 and macd_hist > -0.001 and bull_of_japan_signal == "BULLISH":
        return "BUY"

    # SELL condition
    if rsi_value > 70 and macd_hist < 0 and bull_of_japan_signal == "BEARISH":
        return "SELL"

    # No clear agreement
    return "HOLD"
"""
Market Data
   ↓
RSI / MACD / Bull of Japan
   ↓
get_trade_signal()
   ↓
IF BUY or SELL:
    → Execute trade
    → Apply martingale stake logic
ELSE:
    → Do nothing
"""


def trade_with_all_signals(strategy, price_data, volume_data):

    rsi_period =min(14, len(price_data)-1)

    for i in range(rsi_period, len(price_data)):

        # Slice data up to current candle
        prices = price_data[:i+1]
        volumes = volume_data[:i+1]

        # ---- RSI ----
        rsi_series = calculate_rsi(prices, rsi_period)
        rsi_value = rsi_series.iloc[-1]

        # ---- MACD ----
        macd_line, signal_line = calculate_macd(prices)
        macd_hist = macd_line.iloc[-1] - signal_line.iloc[-1]

        # ---- Bull of Japan ----
        boj_signals = calculate_bull_of_japan(prices, volumes)
        boj_signal = boj_signals[-1]

        # ---- Decision Engine ----
        decision = get_trade_signal(rsi_value, macd_hist, boj_signal)

        # ✅✅✅ THIS IS THE EXACT PLACE FOR THE PRINT ✅✅✅
        print(
            f"RSI: {rsi_value:.2f} | "
            f"MACD Hist: {macd_hist:.5f} | "
            f"Bull of Japan: {boj_signal} | "
            f"Decision: {decision}"
        )

        # ---- Execute trade ----
        if decision == "BUY":
         

         result = "win"   # temp logic
         strategy.trade(result)
         print("Executed BUY → WIN")
         print(strategy.status(), "\n")

        elif decision == "SELL":
         result = "loss"  # temp logic
         strategy.trade(result)
         print("Executed SELL → LOSS")
         print(strategy.status(), "\n")

        else:
         print("No trade executed.\n")


if __name__ == "__main__":

    price_data = [100, 102, 101, 99, 98, 97, 96, 95, 94, 93]
    volume_data = [10, 12, 11, 15, 14, 13, 16, 18, 17, 19]

    strategy = MartingaleStrategy(initial_capital=127, initial_stake=1)

    trade_with_all_signals(strategy, price_data, volume_data)




import random
result = "win" if random.random() < 0.52 else "loss"    