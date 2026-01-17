def calculate_position_size(total_capital, risk_per_trade, stop_loss_distance):
    """
    Calculate the position size based on total capital, risk per trade, and stop-loss distance.
    
    :param total_capital: Total capital available for trading.
    :param risk_per_trade: The percentage of capital to risk on a single trade (e.g., 0.02 for 2%).
    :param stop_loss_distance: The dollar amount per unit of the asset’s price that represents the stop loss.
    
    :return: Position size in units.
    """
    risk_amount = total_capital * risk_per_trade
    position_size = risk_amount / stop_loss_distance
    return position_size

# Example usage
total_capital = 10000  # $10,000
risk_per_trade = 0.02  # 2%
stop_loss_distance = 50  # $50 stop loss per unit

position_size = calculate_position_size(total_capital, risk_per_trade, stop_loss_distance)
print(f"Position Size: {position_size} units")