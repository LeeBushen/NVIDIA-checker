import json
import datetime as dt
import urllib.request
import math
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/New_York")

def valid(value):
    return (
        isinstance(value, (int, float))
        and math.isfinite(value)
        and value > 0
    )

def calculate():
    now = dt.datetime.now(TZ)

    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/NVDA"
        "?range=1d&interval=1m&includePrePost=true"
    )

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Cache-Control": "no-cache"
        }
    )

    with urllib.request.urlopen(request, timeout=25) as response:
        data = json.load(response)["chart"]["result"][0]

    meta = data["meta"]
    baseline = meta.get("chartPreviousClose")

    if not valid(baseline):
        raise ValueError("Missing previous close")

    trades = sorted(
        (dt.datetime.fromtimestamp(t, TZ), p)
        for t, p in zip(
            data["timestamp"],
            data["indicators"]["quote"][0]["close"]
        )
        if valid(p)
    )

    latest, price = trades[-1]

    active = (
        now.weekday() < 5
        and dt.time(4) <= now.time() < dt.time(20)
    )

    if latest > now + dt.timedelta(minutes=2):
        raise ValueError("Invalid timestamp")

    if active and now - latest > dt.timedelta(minutes=20):
        raise ValueError("Stale market data")

    if round(price, 2) > round(baseline, 2):
        direction = "up"
    elif round(price, 2) < round(baseline, 2):
        direction = "down"
    else:
        direction = "flat"

    return {
        "direction": direction,
        "quote_at": latest.isoformat(),
        "reference_source": "chartPreviousClose",
        "version": 3
    }

try:
    status = calculate()
except Exception as exc:
    status = {
        "direction": "unknown",
        "reason": str(exc) if isinstance(exc, ValueError)
        else type(exc).__name__,
        "version": 3
    }

status["checked_at"] = dt.datetime.now(
    dt.timezone.utc
).isoformat()

with open("status.json", "w") as f:
    json.dump(status, f)
