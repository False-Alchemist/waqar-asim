"""Six decision rules. All prices are integer ticks, in the direction of the proposed trade."""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from engine import local_minute
from market import PAIRS

WINDOWS=[("London","Europe/London","07:30","09:00"),
         ("New York","America/New_York","07:30","10:00")]
COST=7
SLIP=1
FLAT=1200

def windows(day):
    return [(label,local_minute(day,z,start),local_minute(day,z,end)) for label,z,start,end in WINDOWS]

def oriented(q,d):
    # o h l c on the chart (bid), executable entry OHLC and liquidation OHLC.
    if d==1:
        return q[:,[0,1,2,3,4,5,6,7,0,1,2,3]].T
    return -q[:,[0,2,1,3,0,2,1,3,4,6,5,7]].T

def prior(a,n,maximum=False):
    reducer=np.max if maximum else np.min
    return np.r_[np.full(n,np.nan),reducer(sliding_window_view(a,n)[:-1],axis=1)]

def pivots(q,d):
    high,low=d*q[:,1 if d==1 else 2],d*q[:,2 if d==1 else 1]
    if np.isfinite(low).sum()<.98*len(low):
        return None
    return np.nanmin(low),np.nanmax(high)

def engulf(o,c,t):
    for n in [5,3]:
        if (t+1)%n:
            continue
        a,b=t+1-2*n,t+1-n
        if c[b-1]<o[a] and o[b]<=c[b-1] and c[t]>=o[a] and c[t]>o[b]:
            return 'M'+str(n)
    return ''

def trigger(x,t,sweep,divergence,break3):
    o,h,l,c=x[:4]
    # A genuine two-leg sequence requires a pullback that preserves the sweep.
    for j in range(sweep+2,t):
        if (c[j]<c[j-1] and min(l[j:t+1])>l[sweep]
            and c[t]>max(h[sweep:j]) and c[t]>o[t]):
            return 'two_leg'
    body=engulf(o,c,t)
    if body:
        return body
    if c[t]>break3[t] and c[t]>o[t]:
        return 'M1_break'
    if divergence and t>sweep and c[t]>c[t-1] and c[t]>o[t]:
        return 'relative'
    return None

def entry_style(x,t,s,kind):
    # Entry trigger prices are in executable quotes, including prevailing spread.
    _,h,l,c=x[:4]
    spread=x[7,t]-x[11,t]
    if kind=='two_leg' and l[t]>h[t-2]:
        return 'limit',int((l[t]+h[t-2])//2+spread)
    if kind in ('M3','M5','two_leg'):
        n=int(kind[1]) if kind.startswith('M') else 1
        return 'stop',int(max(x[5,t-n+1:t+1]))+1
    return 'market',None

def candidate_stream(day,both,previous,start=0,end=1440):
    sessions=windows(day)
    for i,pair in enumerate(PAIRS):
        for d in (1,-1):
            x=oriented(both[i],d)
            o,h,l,c=x[:4]
            pl=d*both[1-i,:,2 if d==1 else 1]
            own15,peer15=prior(l,15),prior(pl,15)
            break3=prior(h,3,True)
            valid=np.isfinite(l)&np.isfinite(pl)
            pd=pivots(previous[i,:1200],d)
            slopes={}
            for session,begin,close in sessions:
                a=max(start,begin)
                b=min(end,close)
                if a>=b:
                    continue
                levels={'Asia':pivots(both[i,0:360],d),'previous':pd}
                if session=='New York':
                    levels['morning']=pivots(both[i,360:begin],d)
                levels={k:v for k,v in levels.items() if v is not None}
                # Only the first crossing of each static level since its formation counts.
                crosses={}
                for k,(u,v) in levels.items():
                    since={'Asia':360,'previous':0,'morning':begin}[k]
                    hits=np.flatnonzero(l[since:b]<u)
                    if len(hits):
                        crosses[since+int(hits[0])]=k
                possible=((l<own15)|((pl<peer15)&(l>own15)))
                for j in crosses:
                    possible[j]=True
                for s in np.flatnonzero(possible[a:b])+a:
                    s=int(s)
                    r=dict(date=str(day.date()),pair=pair,side="long" if d==1 else "short",
                           session=session,sweep=s,stage="history",status="gap")
                    if not valid[s-15:s+1].all():
                        yield r
                        continue
                    hour=s//60*60
                    if hour not in slopes:
                        slopes[hour]=pivots(both[i,hour-240:hour],d)
                    band=slopes[hour]
                    if band is None:
                        yield r
                        continue
                    anchor=crosses.get(s)
                    own=l[s]<own15[s]
                    held=pl[s]<peer15[s] and l[s]>own15[s]
                    mismatch=held or (own and pl[s]>peer15[s])
                    ref=levels[anchor][0] if anchor else own15[s]
                    r.update(pool=anchor or ('local' if own else 'peer'),divergence='held' if held else ('ran' if mismatch else 'none'))
                    if l[s]>(band[0]+band[1])/2:
                        r.update(stage="context",status="wrong half of H1 range")
                        yield r
                        continue
                    # A peer-only setup must hold above its own reference through confirmation.
                    saved=False
                    r.update(stage="trap",status="no reclaim")
                    for t in range(s,min(s+11,b-1)):
                        if not valid[t] or (t>s and l[t]<l[s]):
                            r['status']="anchor failed or missing"
                            break
                        if c[t]<=ref:
                            if t>=s+3 and not saved:
                                break
                            continue
                        saved=True
                        r.update(stage="confirmation",status="no closed-bar trigger")
                        kind=trigger(x,t,s,mismatch,break3)
                        if not kind:
                            continue
                        style,level=entry_style(x,t,s,kind)
                        # Only untouched opposite pools, then the opposite range extreme.
                        targets=[]
                        for k,(_,v) in levels.items():
                            since={'Asia':360,'previous':0,'morning':begin}[k]
                            if np.nanmax(h[since:t+1])<v:
                                targets.append((v,k))
                        if np.nanmax(h[hour:t+1])<band[1]:
                            targets.append((band[1],"H1"))
                        proposed=x[7,t] if level is None else level
                        ahead=[z for z in targets if z[0]>proposed]
                        r.update(signal=t,route=kind,style=style,stage="destination")
                        if not ahead:
                            r['status']="no untouched target"
                            break
                        target,name=min(ahead)
                        r.update(destination=name,stage="order",status="armed")
                        # Stop is beyond the extreme, on the liquidation side.
                        r['_order']=(i,d,level,int(min(x[10,s:t+1]))-2,int(target),min(b,t+(2 if style=='market' else 6)),
                                     int(max(h[s-5:t+1])))
                        break
                    yield r

def try_fill(x,style,level,t):
    op,hi,lo=x[4:7,t]
    if style=='market':
        return op+SLIP
    if style=='stop' and hi>=level:
        return max(op,level)+SLIP
    if style=='limit' and lo<=level:
        return level
    return None

def manage(x,t,price,risk,pivot,style,end):
    """No favorable credit on ambiguous pending-entry bars. Protective change next bar."""
    stop=price-risk
    be=partial=None
    bank=0.
    size=1.
    last=min(end-1,FLAT)
    for j in range(t,last+1):
        op,hi,lo,cl=x[8:12,j]
        if not np.isfinite(op):
            why,exit_price="gap",stop-SLIP
            break
        if j==FLAT:
            why,exit_price="time",op-SLIP
            break
        if lo<=stop:
            why,exit_price=('protected' if be else 'stop'),min(stop,op)-SLIP
            break
        if j==t and style!='market':
            hi=cl
        if partial is None and hi>=price+3*risk:
            partial,bank,size=j,1.5,.5
        if hi>=price+10*risk:
            why,exit_price='target',price+10*risk
            break
        if j==last:
            why,exit_price='mark',cl-SLIP
            break
        if not be and (cl>pivot or partial is not None):
            stop,be=price,j+1
    raw=bank+size*(exit_price-price)/risk
    return dict(exit=j,why=why,protected=be,partial=partial,pre_commission_r=raw,net_r=raw-COST/risk)

def replay(day,both,previous,start=0,end=1440):
    events=list(candidate_stream(day,both,previous,start,end))
    trades=[]
    busy=0
    views={(i,d):oriented(both[i],d) for i in (0,1) for d in (1,-1)}
    # Earliest signal first, prefer a relative split then a named pool then alphabetical pair.
    def rank(e):
        return e['signal'],e['divergence']=='none',e['pool'] in ('local','peer'),e['pair'],-e['sweep'],e['side']
    for e in sorted((r for r in events if '_order' in r),key=rank):
        i,d,level,anchor,target,until,pivot=e.pop('_order')
        x=views[i,d]
        a=e['signal']+1
        if a<busy:
            e['status']='order pending'
            continue
        active=[r for r in trades if r['exit']>=a]
        if any(r['protected'] is None or r['protected']>a for r in active):
            e['status']='risk occupied'
            continue
        if len(active)>=2 or sum(r['pair']==e['pair'] for r in trades)>=2:
            e['status']='position cap'
            continue
        e['status']='expired'
        for t in range(a,until):
            busy=t+1
            if not np.isfinite(x[4,t]) or x[4,t]-x[8,t]>15:
                e['status']='spread or gap'
                break
            if x[8,t]<=anchor or x[8,t]>=target:
                e['status']='invalid open'
                break
            fill=try_fill(x,e['style'],level,t)
            if fill is None:
                if x[10,t]<=anchor or x[9,t]>=target:
                    e['status']='invalidated before fill'
                    break
                continue
            risk=int(max(30,fill-anchor))
            if risk>70:
                e['status']='stop too wide'
                break
            if target-fill<3*risk:
                e['status']='less than 3R room'
                break
            e.update(stage='filled',status='filled',entry=t,risk_ticks=risk,add=bool(active))
            trades.append({**e,**manage(x,t,fill,risk,pivot,e['style'],end)})
            break
    return events,trades
