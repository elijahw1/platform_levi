import yfinance as yf
import psycopg2
import datetime as dt


def connect():
    return psycopg2.connect(
        dbname="stocks_db",
        user="eli",
        password="",
        host="localhost",
        port=5432
    )

def get_latest_date(cur, ticker: str):
    cur.execute("""
        SELECT MAX(date) FROM stocks WHERE ticker = %s
    """, (ticker,))
    result = cur.fetchone()[0]
    return result



def ingest_ticker(ticker: str, period: str = "1mo"):
    conn = connect()
    cur = conn.cursor()

    last_date = get_latest_date(cur, ticker)

    if last_date is None:
        print(f"No data for {ticker}. Backfilling 5y")
        stock = yf.Ticker(ticker.upper().strip())
        data = stock.history(period="5y")
    else:
        start_date = last_date + dt.timedelta(days=1)
        print(f"{ticker}: Updating from {start_date}")

        data = yf.Ticker(ticker.upper().strip()).history(
            start=start_date.strftime("%Y-%m-%d")
        )



    for date, row in  data.iterrows():
        cur.execute("""
            INSERT INTO stocks (ticker, date, open, high, low, close, volume)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (ticker, date) 
            DO UPDATE SET
                open = EXCLUDED.open,
                high = EXCLUDED.high,
                low = EXCLUDED.low,
                close = EXCLUDED.close,
                volume = EXCLUDED.volume;
        """, (
            ticker,
            date.date(),
            float(row["Open"]),
            float(row["High"]),
            float(row["Low"]),
            float(row["Close"]),
            int(row["Volume"])
        ))
    conn.commit()
    conn.close()

    print(f"{ticker} ingested")

if __name__ == "__main__":
    ingest_ticker("AAPL")