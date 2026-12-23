import json, datetime as dt, urllib.request
from zoneinfo import ZoneInfo

def direction(data):
    r=data['chart']['result'][0]
    tz=ZoneInfo('America/New_York')
    rows=[(dt.datetime.fromtimestamp(t,tz),p) for t,p in zip(r['timestamp'],r['indicators']['quote'][0]['close']) if p is not None]
    latest,p=rows[-1]
    previous=[v for t,v in rows if t.date()<latest.date() and dt.time(9,30)<=t.time()<dt.time(16)]
    if not previous: raise ValueError('No previous close')
    # Daily candles provide official regular-session close, including early closes.
    daily=fetch('1mo','1d',False)['chart']['result'][0]
    closes=[v for t,v in zip(daily['timestamp'],daily['indicators']['quote'][0]['close']) if v is not None and dt.datetime.fromtimestamp(t,tz).date()<latest.date()]
    if not closes: raise ValueError('No daily close')
    base=closes[-1]
    return 'up' if round(p,2)>round(base,2) else 'down' if round(p,2)<round(base,2) else 'flat'

def fetch(period,interval,extended):
    url=f'https://query1.finance.yahoo.com/v8/finance/chart/NVDA?range={period}&interval={interval}&includePrePost={str(extended).lower()}'
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r: return json.load(r)

if __name__=='__main__':
    try: state=direction(fetch('5d','5m',True))
    except Exception: state='unknown'
    with open('status.json','w') as f: json.dump({'direction':state,'checked_at':dt.datetime.now(dt.timezone.utc).isoformat()},f)
