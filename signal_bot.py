"""Confluence Trend signal bot for XAUUSD H1 -> Telegram.

Same logic as the Exness / TradingView indicator and the backtest:
  SuperTrend(10, 3.5) + EMA200 (H1) + RSI14 > / < 50 + D1 trend filter
  (previous completed daily close vs daily EMA200).
A signal is the first CLOSED H1 bar where all conditions agree (state change).

Environment:
  TELEGRAM_TOKEN, TELEGRAM_CHAT_ID  -> where to send messages
  BUY_ONLY=1                        -> suppress SELL signals (default: both)
Usage:
  python signal_bot.py              # normal run (used by GitHub Actions every hour)
  python signal_bot.py --test       # send a test message to Telegram
  python signal_bot.py --history 30 # print the signals of the last 30 days, send nothing
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

SYMBOL = "GC=F"          # gold futures on Yahoo (free); close to, but not identical with, Exness spot
ATR_LEN, FACTOR, EMA_LEN, RSI_LEN, D1_EMA = 10, 3.5, 200, 14, 200
LOOKBACK_HOURS = 4       # re-check recently closed bars in case a scheduled run was late
STATE_FILE = Path(__file__).with_name("state.json")
WIB = timezone(timedelta(hours=7))


def rma(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().values


def supertrend(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    atr = rma(tr, ATR_LEN)
    hl2 = (h + l) / 2
    bu, bd = hl2 - FACTOR * atr, hl2 + FACTOR * atr
    up, dn, trend = bu.copy(), bd.copy(), np.ones(len(c), dtype=int)
    for i in range(1, len(c)):
        if c[i - 1] > up[i - 1]:
            up[i] = max(bu[i], up[i - 1])
        if c[i - 1] < dn[i - 1]:
            dn[i] = min(bd[i], dn[i - 1])
        p = trend[i - 1]
        if p == -1 and c[i] > dn[i - 1]:
            trend[i] = 1
        elif p == 1 and c[i] < up[i - 1]:
            trend[i] = -1
        else:
            trend[i] = p
    return np.where(trend == 1, up, dn), trend


def fetch():
    def dl(interval, period):
        d = yf.download(SYMBOL, interval=interval, period=period, progress=False, auto_adjust=False)
        d.columns = [col[0] if isinstance(col, tuple) else col for col in d.columns]
        d = d.dropna(subset=["Open", "High", "Low", "Close"])
        d.index = pd.to_datetime(d.index, utc=True)
        return d

    return dl("1h", "180d"), dl("1d", "3y")


def compute(h1, d1):
    h, l, c = (h1[k].values for k in ["High", "Low", "Close"])
    st, trend = supertrend(h, l, c)
    ema = h1.Close.ewm(span=EMA_LEN, adjust=False).mean().values
    d = np.r_[0, np.diff(c)]
    rsi = 100 - 100 / (1 + rma(np.clip(d, 0, None), RSI_LEN) / np.maximum(rma(np.clip(-d, 0, None), RSI_LEN), 1e-12))

    # D1 trend known at the start of each day = previous completed day's close vs its EMA200
    d1_close = d1.Close.copy()
    d1_close.index = d1_close.index.normalize()
    d1_up = (d1_close > d1_close.ewm(span=D1_EMA, adjust=False).mean()).astype(int) - \
            (d1_close < d1_close.ewm(span=D1_EMA, adjust=False).mean()).astype(int)
    d1_prev = d1_up.shift(1)
    day = h1.index.normalize()
    d1_val = d1_prev.reindex(day, method="ffill").fillna(0).values

    bull = (trend == 1) & (c > ema) & (rsi > 50) & (d1_val > 0)
    bear = (trend == -1) & (c < ema) & (rsi < 50) & (d1_val < 0)
    state = np.where(bull, 1, np.where(bear, -1, 0))
    prev = np.r_[0, state[:-1]]
    sig = np.where((state != 0) & (state != prev), state, 0)
    sig[: EMA_LEN] = 0
    return pd.DataFrame({"close": c, "st": st, "sig": sig}, index=h1.index)


def closed_bars(df, now):
    return df[df.index + pd.Timedelta(hours=1) <= now]


def message(ts, row):
    side = "▲ BUY" if row.sig == 1 else "▼ SELL"
    t = ts.astimezone(WIB).strftime("%d %b %Y %H:%M WIB")
    return (f"{side} XAUUSD H1\n"
            f"Candle: {t} (sudah tutup)\n"
            f"Harga: {row.close:,.2f}\n"
            f"Stop (garis SuperTrend): {row.st:,.2f}\n\n"
            f"Catatan: harga dari emas futures (Yahoo), bisa beda beberapa dolar dari Exness. "
            f"Cek chart Exness sebelum entry.")


def send(text):
    token, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[dry-run, TELEGRAM_TOKEN/TELEGRAM_CHAT_ID not set]\n" + text)
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=30) as r:
        print("telegram:", r.status)


def main():
    buy_only = os.environ.get("BUY_ONLY") == "1"
    if "--test" in sys.argv:
        send("✅ Bot Confluence Trend terhubung. Sinyal XAUUSD H1 akan dikirim ke sini.")
        return
    h1, d1 = fetch()
    now = datetime.now(timezone.utc)
    df = closed_bars(compute(h1, d1), now)
    if buy_only:
        df.loc[df.sig == -1, "sig"] = 0

    if "--history" in sys.argv:
        days = int(sys.argv[sys.argv.index("--history") + 1])
        recent = df[(df.sig != 0) & (df.index >= now - timedelta(days=days))]
        print(f"last closed bar: {df.index[-1]}  | signals in last {days} days: {len(recent)}")
        for ts, row in recent.iterrows():
            print("-" * 40 + "\n" + message(ts, row))
        return

    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    last_sent = pd.Timestamp(state["last_signal_bar"]) if state.get("last_signal_bar") else None
    window = df[(df.index >= now - timedelta(hours=LOOKBACK_HOURS)) & (df.sig != 0)]
    print(f"now={now:%Y-%m-%d %H:%M} UTC  last closed bar={df.index[-1]}  signals in window={len(window)}")
    for ts, row in window.iterrows():
        if last_sent is not None and ts <= last_sent:
            continue
        send(message(ts, row))
        state["last_signal_bar"] = ts.isoformat()
    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n")


if __name__ == "__main__":
    main()
