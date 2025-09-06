import yfinance as yf
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
from sklearn.preprocessing import MinMaxScaler

# ✅ Function to fetch stock data
def fetch_stock_data(symbol, start_date="2015-01-01", end_date="2025-01-01"):
    stock = yf.Ticker(symbol + ".NS")  
    data = stock.history(start=start_date, end=end_date)
    return data[['Close']]

# ✅ Fetch stock data
symbol = "RELIANCE"
data = fetch_stock_data(symbol)

# ✅ Calculate Moving Averages
data["SMA_50"] = data["Close"].rolling(window=50).mean()  # 50-day Simple Moving Average
data["EMA_50"] = data["Close"].ewm(span=50, adjust=False).mean()  # 50-day Exponential Moving Average

# ✅ Normalize data
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data[['Close']])

# ✅ Create sequences for LSTM
def create_sequences(data, time_steps=60):
    X, y = [], []
    for i in range(len(data) - time_steps):
        X.append(data[i:i + time_steps])
        y.append(data[i + time_steps])
    return np.array(X), np.array(y)

time_steps = 60  # Look-back period
X, y = create_sequences(scaled_data, time_steps)

# ✅ Split into training and test sets
train_size = int(len(X) * 0.8)
X_train, y_train = X[:train_size], y[:train_size]
X_test, y_test = X[train_size:], y[train_size:]

# ✅ Build LSTM Model
model = Sequential([
    LSTM(50, return_sequences=True, input_shape=(time_steps, 1)),
    LSTM(50, return_sequences=False),
    Dense(25),
    Dense(1)
])

model.compile(optimizer='adam', loss='mean_squared_error')

# ✅ Train Model
model.fit(X_train, y_train, batch_size=16, epochs=20, validation_data=(X_test, y_test))

# ✅ Forecast Future Prices
last_60_days = scaled_data[-time_steps:]  # Last 60 days
future_predictions = []

for _ in range(30):  # Predict next 30 days
    pred_input = last_60_days[-time_steps:].reshape(1, time_steps, 1)
    pred_price = model.predict(pred_input)
    future_predictions.append(pred_price[0, 0])
    last_60_days = np.append(last_60_days, pred_price)[1:].reshape(-1, 1)

# ✅ Convert predictions back to actual prices
future_prices = scaler.inverse_transform(np.array(future_predictions).reshape(-1, 1))

# ✅ Plot the results
plt.figure(figsize=(12, 6))
plt.plot(data.index[-100:], data["Close"].values[-100:], label="Actual Prices")
plt.plot(pd.date_range(start=data.index[-1], periods=31, freq='B')[1:], future_prices, label="Forecasted Prices", linestyle="dashed")
plt.xlabel("Date")
plt.ylabel("Stock Price")
plt.title(f"{symbol} Stock Price Forecast")
plt.legend()
plt.show()
