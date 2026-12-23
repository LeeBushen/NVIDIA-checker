import json
import datetime as dt
import urllib.request
import math
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/New_York")

def fetch(period, interval, extended):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/NVDA"
        f"?range={period}&interval={interval}"
        f"&includePrePost={str(extended).lower()}"
    )
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.load(response)["chart"]["result"][0]

def rows(data):
    return sorted(
        (dt.datetime.fromtimestamp(t, TZ), float(p))
        for t, p in zip(
            data["timestamp"],
            data["indicators"]["quote"][0]["close"]
        )
        if p is not None and math.isfinite(p) and p > 0
    )

def calculate():
    now = dt.datetime.now(TZ)
    intraday = fetch("5d", "1m", True)
    daily = fetch("1mo", "1d", False)

    latest, price = rows(intraday)[-1]

    active = (
        now.weekday() < 5
        and dt.time(4) <= now.time() < dt.time(20)
    )

    if latest > now + dt.timedelta(minutes=2):
        raise ValueError("Future quote")

    if active and now - latest > dt.timedelta(minutes=20):
        raise ValueError("Stale quote")

    previous = [
        (t, p) for t, p in rows(daily)
        if t.date() < latest.date()
    ]

    reference, baseline = previous[-1]

    meta = intraday.get("meta", {})
    stamp = meta.get("regularMarketTime")
    quote = meta.get("regularMarketPrice")

    if stamp and isinstance(quote, (int, float)):
        quote_time = dt.datetime.fromtimestamp(stamp, TZ)
        if (
            latest.date() == quote_time.date()
            and latest <= quote_time <= now
            and dt.time(9, 30) <= now.time() < dt.time(16)
            and math.isfinite(quote) and quote > 0
        ):
            latest, price = quote_time, quote

    if round(price, 2) > round(baseline, 2):
        direction = "up"
    elif round(price, 2) < round(baseline, 2):
        direction = "down"
    else:
        direction = "flat"

    return {
        "direction": direction,
        "quote_at": latest.isoformat(),
        "reference_date": reference.date().isoformat()
    }

try:
    status = calculate()
except Exception as exc:
    status = {
        "direction": "unknown",
        "reason": type(exc).__name__
    }

status["checked_at"] = dt.datetime.now(
    dt.timezone.utc
).isoformat()

with open("status.json", "w") as f:
    json.dump(status, f)
