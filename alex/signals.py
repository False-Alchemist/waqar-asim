"""One audit record per change of lower-timeframe direction, before portfolio gates."""
import numpy as np
import pandas as pd
from alex.bars import context, pieces


def clusters(pivots, width):
    # Three distinct confirmed turns. The midpoint is fixed before price revisits.
    x = np.sort(pivots[np.isfinite(pivots)])
    if len(x)<3:
        return np.array([])
    return ((x[2:]+x[:-2])/2)[x[2:]-x[:-2]<=width]


def zones(frame,cfg):
    width = 10*cfg['zone_width_pips']
    p = frame.turn.to_numpy()
    levels = []
    # Current leg bounded by the protective pivot and running extension.
    extreme = np.nan
    last = 0
    for j,(side,hi,lo,c) in enumerate(zip(frame.bias,frame.high,frame.low,frame.c)):
        if side!=last:
            extreme = c
        last = side
        extreme = max(extreme,c) if side==1 else min(extreme,c)
        centers = clusters(p[max(0,j+1-cfg["zone_bars"]):j+1],width)
        if side==1:
            centers = centers[(centers>=lo)&(centers<=extreme)]
        elif side==-1:
            centers = centers[(centers<=hi)&(centers>=extreme)]
        else:
            centers = np.array([])
        levels.append((side,centers))
    return levels


def engulf(o,c):
    """Require opposite prior body and a close beyond its open. Allow one tick open noise."""
    prev_o,prev_c = np.roll(o,1),np.roll(c,1)
    bull = (prev_c<prev_o)&(o<=prev_c+1)&(c>prev_o)&(c>o)
    bear = (prev_c>prev_o)&(o>=prev_c-1)&(c<prev_o)&(c<o)
    ans = np.select([bull,bear],[1,-1],default=0)
    ans[0] = 0
    return ans


def scan(m, higher, cfg):
    # Work on arrays to avoid an expensive frame join for every turn.
    n = len(m)
    t = m.index
    clock = t.asi8
    o,c,h,l,ah,w,d,h4,bias,ema,ok,shift = (m[k].to_numpy() for k in
        ["o","c","h","l","ah","W","D","H4","bias","ema","complete","shift"])
    z = {k:zones(higher[k],cfg) for k in ("D","W")}
    # Only allow levels already known at the open of the touch candle.
    delta = pd.Timedelta(minutes=cfg["minutes"])
    at = {k:higher[k].index.searchsorted(t-delta,side="right")-1 for k in z}
    tolerance = cfg["zone_width_pips"]*5
    step = delta.value
    triggers = engulf(o,c)
    lookback = cfg["touch_hours"]*60//cfg["minutes"]
    limit = cfg["wait_hours"]*60//cfg["minutes"]
    span = lookback*step
    for i in np.flatnonzero(shift):
        side = int(shift[i])
        row = dict(shift_at=t[i],side=side,W=w[i],D=d[i],H4=h4[i],zone="",touch_at=pd.NaT,
                   signal=pd.NaT,stop=np.nan,center=np.nan,unanimous=False,ema_ok=False)
        if bias[i]!=side or not ok[i] or i<lookback:
            yield row | dict(reason="direction_or_warmup")
            continue
        # Did a retracement visit a valid zone before the break?
        lb = max(1,i-lookback)
        for j in range(i-1,lb-1,-1):
            if clock[i]-clock[j]>span or bias[j-1]!=side or not ok[j]:
                continue
            for k in ("D","W"):
                ix = at[k][j]
                if ix<0:
                    continue
                direction,levels = z[k][ix]
                if side!=direction or not len(levels):
                    continue
                valid = levels[(l[j]<=levels+tolerance)&(h[j]>=levels-tolerance)&
                               (side*(c[j-1]-levels)>0)&(side*(c[i]-levels)>0)]
                if len(valid):
                    row.update(zone=k,touch_at=t[j],center=valid[np.argmin(abs(valid-c[j-1]))])
                    break
            if row["zone"]:
                break
        # First subsequent engulf after a pullback. Reject a new extreme through the origin.
        origin = min(l[lb:i+1]) if side==1 else max(h[lb:i+1])
        pull = np.inf
        for j in range(i+1,min(i+limit+1,n)):
            if clock[j]!=clock[i]+(j-i)*step or not ok[j] or shift[j]==-side or bias[j]!=side:
                break
            pull = min(pull, l[j] if side==1 else -h[j])
            if pull<=side*origin:
                break
            if j==i+1 or triggers[j]!=side:
                continue
            if row["zone"] and side*(c[j]-row["center"])<=0:
                row.update(zone="",center=np.nan,touch_at=pd.NaT)
            stop = min(l[i+1:j+1]) if side==1 else max(ah[i+1:j+1])
            row.update(signal=t[j],stop=int(stop-side*cfg["buffer_pips"]*10),
                       unanimous=bool(w[j]==d[j]==h4[j]==side),
                       ema_ok=bool(side*(c[j]-ema[j])>0))
            break
        yield row | dict(reason="ready" if pd.notna(row["signal"]) else "no_trigger")


def candidates(q, cfg):
    rows = []
    for part in pieces(q):
        if len(part)<2:
            continue
        m,h = context(part,cfg)
        rows.extend(scan(m,h,cfg))
    return pd.DataFrame(rows)
