"""Pin extension quotes from FXCM and GMO Click. No account required."""
import csv
import hashlib
import json
import time
from pathlib import Path
from datetime import datetime
import requests

INDEX=Path("phase3/sources.csv")
ROOT=Path("private")
END=int(datetime.fromisoformat(json.loads(Path("phase3/protocol.json").read_text())['as_of_utc']).timestamp()*1000)

def targets():
    for pair in ('EURUSD','GBPUSD'):
        for week in [48,49,50]:
            key=f"{pair}/2026/{week}.csv.gz"
            yield 'quotes/'+key,'https://candledata.fxcorporate.com/m1/'+key
        symbol=pair[:3]+'_'+pair[3:]
        for date in [20261221,20261222,20261223]:
            for side in ['BID','ASK']:
                yield (f'phase3/{symbol}_{date}_{side}.json',
                       f'https://forex-api.coin.z.com/public/v1/klines?symbol={symbol}&priceType={side}&interval=1min&date={date}')

def canonical(path):
    if path.suffix!='.json':
        return path.read_bytes()
    rows=json.loads(path.read_bytes())['data']
    assert rows
    return json.dumps([q for q in rows if int(q['openTime'])<END],sort_keys=True,separators=(',',':')).encode()

def checksum(path):
    return hashlib.sha256(canonical(path)).hexdigest()

if __name__=='__main__':
    rows=[]
    for file,url in targets():
        path=ROOT/file
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            time.sleep(1.1)
            r=requests.get(url,timeout=45)
            r.raise_for_status()
            path.write_bytes(r.content)
        rows.append([file,url,checksum(path)])
    if INDEX.exists():
        if list(csv.reader(INDEX.open()))[1:]!=rows:
            raise SystemExit('Changed source. Preserve the earlier run.')
    else:
        with INDEX.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['file','url','sha256'])
            w.writerows(rows)
    print(len(rows),'files checked')
