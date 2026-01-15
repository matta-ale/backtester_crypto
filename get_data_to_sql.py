import config
from binance.client import Client
import pandas as pd
from datetime import datetime
import time
import sqlite3
import concurrent.futures

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
client = Client(config.API_KEY, config.API_SECRET)

DB_NAME = "backtest.db"

tickers_list = ["1INCH", "BTC"]
token2 = "USDT"
interval = "5m"
fecha_desde = "2025-12-01"
fecha_hasta = "2026-01-01"

start = time.time()

# ─────────────────────────────────────────────
# TIMEFRAMES
# ─────────────────────────────────────────────
TIMEFRAMES = {
    "1m": Client.KLINE_INTERVAL_1MINUTE,
    "3m": Client.KLINE_INTERVAL_3MINUTE,
    "5m": Client.KLINE_INTERVAL_5MINUTE,
    "15m": Client.KLINE_INTERVAL_15MINUTE,
    "30m": Client.KLINE_INTERVAL_30MINUTE,
    "1h": Client.KLINE_INTERVAL_1HOUR,
    "2h": Client.KLINE_INTERVAL_2HOUR,
    "4h": Client.KLINE_INTERVAL_4HOUR,
    "6h": Client.KLINE_INTERVAL_6HOUR,
    "8h": Client.KLINE_INTERVAL_8HOUR,
    "12h": Client.KLINE_INTERVAL_12HOUR,
    "1d": Client.KLINE_INTERVAL_1DAY,
}

# ─────────────────────────────────────────────
# DOWNLOAD OHLC
# ─────────────────────────────────────────────
def get_ohlc(token1):
    ticker = token1 + token2

    candles = client.futures_historical_klines_generator(
        ticker,
        TIMEFRAMES[interval],
        fecha_desde,
        fecha_hasta,
    )

    data = pd.DataFrame(
        candles,
        columns=[
            "timestamp",
            "Open",
            "High",
            "Low",
            "Close",
            "Volume",
            "_",
            "_",
            "_",
            "_",
            "_",
            "_",
        ],
    )

    if data.empty:
        return token1, None

    data = data[["timestamp", "Open", "High", "Low", "Close", "Volume"]]

    data["timestamp"] = pd.to_datetime(data["timestamp"], unit="ms")
    data.set_index("timestamp", inplace=True)

    data = data.astype(float)
    data["Date"] = data.index

    return token1, data.dropna()

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
conn = sqlite3.connect(DB_NAME)

with concurrent.futures.ThreadPoolExecutor() as executor:
    futures = executor.map(get_ohlc, tickers_list)

    for token, df in futures:
        if df is not None:
            df.to_sql(token, conn, if_exists="replace")
            print(f"{token} guardado ({len(df)} velas)")

# ─────────────────────────────────────────────
# TEST READ
# ─────────────────────────────────────────────
test = pd.read_sql(
    "SELECT * FROM BTC",
    conn,
    parse_dates=["timestamp"],
    index_col="timestamp",
)

print(test.head())

conn.close()

print(f"Finalizado en {round(time.time() - start, 2)}s")
