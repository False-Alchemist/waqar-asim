"""Generate model decisions without loading the published calls."""
from pathlib import Path
import csv
from phase3.model import replay,windows
from phase3.prices import load
import numpy as np

OUT=Path('reports/phase3')
OUT.mkdir(exist_ok=True,parents=True)
def write(name,rows):
    with (OUT/f'{name}.csv').open('w') as f:
        columns=list(dict.fromkeys(k for r in rows for k in r))
        w=csv.DictWriter(f,fieldnames=columns,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def run(live=False):
    dates,book=load(live)
    events,trades,quality=[],[],[]
    prev=0
    for i,date in enumerate(dates):
        if i==0 or date.dayofweek>=5:
            continue
        q=book[i]
        a=881 if live and i==1 else 0
        b=604 if live and i==len(book)-1 else (881 if not live and i==len(book)-1 else 1440)
        required=[j for _,lo,hi in windows(date) for j in range(max(lo,a),min(hi,b))]
        counts=np.isfinite(q[:,required,0]).sum(axis=1)
        n=len(required)
        ok=bool(n and min(counts)>=.98*n)
        quality.append(dict(date=str(date.date()),expected=n,eur=int(counts[0]),gbp=int(counts[1]),
                            coverage='covered' if ok else ('outside' if not n else 'incomplete')))
        # Never gate an earlier decision on the rest of the day's availability.
        if n and max(counts)>0:
            ev,tr=replay(date,q,book[prev],a,b)
            events+=ev
            trades+=tr
        prev=i
    tag='forward' if live else 'proof'
    write(tag+'_events',events)
    write(tag+'_fills',trades)
    write(tag+'_coverage',quality)
    return trades

if __name__=='__main__':
    import sys
    run("--forward" in sys.argv)
