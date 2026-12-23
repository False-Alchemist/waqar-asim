"""Diagnostic negative control. Randomize the date of a whole block of same-day posts."""
from collections import defaultdict
import numpy as np
import pandas as pd

def matches(claims,fills):
    left=list(fills)
    count=0
    for p,s,t in sorted(claims,key=lambda x:x[2]):
        for i,(pair,side,entry) in enumerate(left):
            if p==pair and s==side and abs(t-entry)<=30:
                count+=1
                left.pop(i)
                break
    return count

def main():
    days=pd.read_csv("reports/coverage.csv").groupby("date").minutes_06_16.min()
    eligible=days[days>=588].index
    blocks=defaultdict(list)
    for c in pd.read_csv("data/claims.csv").itertuples():
        h,m=map(int,c.commentary_utc.split(":"))
        blocks[c.date].append((c.pair,c.side,60*h+m))
    summary=[]
    for name in ["base","second_run","held_pair","london_3_5"]:
        trades=pd.read_csv("reports/trades"+("" if name=="base" else "_"+name)+".csv")
        fills=defaultdict(list)
        for t in trades.itertuples():
            fills[t.date].append((t.pair,t.side,t.entry))
        rng=np.random.default_rng(843)
        null=np.zeros(5000)
        actual=0
        for date,claims in blocks.items():
            calendar=[d for d in eligible if d[:7]==date[:7] and d!=date]
            scores=[matches(claims,fills[d]) for d in calendar]
            null+=rng.choice(scores,len(null))
            actual+=matches(claims,fills[date])
        summary.append(dict(model=name,actual=actual,other_day_average=null.mean(),
                            p025=np.quantile(null,.025),p975=np.quantile(null,.975)))
    pd.DataFrame(summary).to_csv("reports/control.csv",index=False)

if __name__=="__main__":
    main()
