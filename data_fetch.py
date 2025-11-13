import time
import json
import urllib.request
from datetime import datetime, timedelta


def fetch_bybit_linear_closes(symbol: str, interval_min: int, days: int):
    end_ms = int(time.time() * 1000)
    start_ms = end_ms - days * 24 * 60 * 60 * 1000
    out = []
    cur = start_ms
    step_ms = interval_min * 60 * 1000 * 1000
    while cur < end_ms:
        url = (
            f"https://api.bybit.com/v5/market/kline?category=linear&symbol={symbol}&interval={interval_min}&start={cur}&end={end_ms}&limit=1000"
        )
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read().decode())
        lst = data.get("result", {}).get("list", [])
        if not lst:
            break
        lst.sort(key=lambda x: int(x[0]))
        for k in lst:
            out.append(float(k[4]))
        last_ts = int(lst[-1][0])
        cur = last_ts + interval_min * 60 * 1000
        if len(lst) < 1000:
            break
    return out


def fetch_mt5_closes(symbol: str, timeframe_min: int, days: int):
    import MetaTrader5 as mt5

    if not mt5.initialize():
        raise RuntimeError("MT5 initialize failed")
    end = datetime.now()
    start = end - timedelta(days=days)
    tf = mt5.TIMEFRAME_M5 if timeframe_min == 5 else mt5.TIMEFRAME_M1
    mt5.symbol_select(symbol, True)
    rates = mt5.copy_rates_range(symbol, tf, start, end)
    closes = []
    if rates is None or len(rates) == 0:
        count = days * 24 * (60 // timeframe_min)
        rates = mt5.copy_rates_from_pos(symbol, tf, 0, count)
    if rates is not None and len(rates) > 0:
        for r in rates:
            closes.append(float(r[4]))
    return closes
