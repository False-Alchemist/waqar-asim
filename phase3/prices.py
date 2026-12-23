"""Integer 1e-5 M1 bid/ask quotes. No filling of missing observations."""
import csv
import json
from pathlib import Path
import numpy as np
import pandas as pd
from market import PAIRS, COLUMNS, read

DIR=Path('private/phase3')

def checked(row):
    path=Path("private")/row["file"]
    from phase3.download import checksum
    if checksum(path)!=row["sha256"]:
        raise ValueError("Unexpected data "+str(path))
    return path

def validate(a):
    ok=(a>0).all(1)&(a[:,4:]>=a[:,:4]).all(1)
    for n in (0,4):
        ok &= (a[:,n+1]==a[:,n:n+4].max(1))&(a[:,n+2]==a[:,n:n+4].min(1))
    a[~ok]=np.nan
    return a

def build(live):
    first,last=("2026-11-17","2026-12-23") if live else ("2023-11-10","2026-11-18")
    dates=pd.date_range(first,last)
    idx=pd.date_range(first,pd.Timestamp(last)+pd.Timedelta(days=1),freq='min',inclusive='left')
    pieces=[]
    if live:
        files={row["file"]:checked(row) for row in csv.DictReader(open("phase3/sources.csv")) if row["sha256"]!="missing"}
    for p in PAIRS:
        if not live:
            quotes=read(p)[0]
        else:
            paths=[Path('private/quotes')/r['file'] for r in csv.DictReader(open("data/quotes.csv"))
                   if r['file'] in [p+'/2026/46.csv.gz',p+'/2026/47.csv.gz'] and checked(dict(file="quotes/"+r["file"],sha256=r["sha256"]))]
            paths.extend(path for key,path in files.items() if key.startswith('quotes/'+p))
            data=pd.concat([pd.read_csv(x) for x in paths]).drop_duplicates()
            times=pd.to_datetime(data.DateTime,format="%m/%d/%Y %H:%M:%S.%f")
            assert times.is_unique
            quotes=pd.DataFrame(validate(np.rint(data[COLUMNS].to_numpy()*100000)),index=times)
        q=quotes.reindex(idx).to_numpy().reshape(-1,1440,8).copy()
        if live:
            from phase3.download import canonical
            key=p[:3]+'_'+p[3:]
            parts=[]
            for side in ('BID','ASK'):
                bars=[r for name,path in files.items() if key in name and side in name
                      for r in json.loads(canonical(path))]
                table=pd.DataFrame(bars)
                ts=pd.to_datetime(table.pop("openTime").astype("int64"),unit="ms")
                assert ts.is_unique and (ts.dt.second==0).all()
                table.index=ts
                parts.append(table[['open','high','low','close']].astype(float).reindex(idx[-4320:]))
            q[-3:]=validate(np.rint(pd.concat(parts,axis=1).to_numpy()*100000)).reshape(3,1440,8)
        pieces.append(q)
    name="forward" if live else "history"
    a=np.stack(pieces,axis=1)
    np.save(DIR/(name+".npy"),a)
    print(name, a.shape, [int(np.isfinite(x[:,0]).sum()) for x in a[-1]])
    return dates,a

def load(live=False):
    src=DIR/("forward.npy" if live else "history.npy")
    if not src.exists():
        return build(live)
    a=np.load(src,mmap_mode='r')
    dates=pd.date_range("2026-11-17" if live else "2023-11-10",periods=len(a))
    return dates,a

if __name__=='__main__':
    import sys
    build('--forward' in sys.argv)
