"""Post-score diagnostic only. Would an isolated cap-blocked order have filled?"""
import numpy as np
from functools import lru_cache
from phase3.score import OUT, records, minute, clock, write
from phase3.prices import load
from phase3.model import oriented, candidate_stream, try_fill

def isolated(e,both):
    i,d,level,anchor,target,until,_=e['_order']
    x=oriented(both[i],d)
    for t in range(e['signal']+1,until):
        if not np.isfinite(x[4,t]) or x[4,t]-x[8,t]>15 or not anchor<x[8,t]<target:
            return
        fill=try_fill(x,e['style'],level,t)
        if fill is not None:
            risk=max(30,fill-anchor)
            if risk<=70 and target-fill>=3*risk:
                return t
            return
        if x[10,t]<=anchor or x[9,t]>=target:
            return

def key(e):
    return e['date'],e['pair'],e['side'],int(e['sweep']),int(e['signal'])

def main():
    days,q=load()
    capped={key(e) for e in records(OUT/'proof_events.csv') if e['status']=='position cap'}
    @lru_cache(None)
    def candidates(day):
        i=days.get_loc(day)
        j=i-1
        while days[j].dayofweek>=5:
            j-=1
        return [(e,isolated(e,q[i])) for e in candidate_stream(days[i],q[i],q[j],end=881 if i==len(q)-1 else 1440)
                if '_order' in e and key(e) in capped]
    results=[]
    for r in records(OUT/'replication.csv'):
        if r['diagnosis']!='position cap':
            continue
        t=minute(r['post_utc'])
        options=[z for e,z in candidates(r['date']) if e['pair']==r['pair'] and e['side']==r['side']
                 and z is not None and -30<=z-t<=5]
        results.append(dict(id=r['id'],group=r['group'],isolated_possible=int(bool(options)),
                            individual_minutes=' '.join(clock(i) for i in sorted(set(options)))))
    write("cap_check",results)
    print(len(results),sum(x['isolated_possible'] for x in results),'isolated')
if __name__=='__main__':
    main()
