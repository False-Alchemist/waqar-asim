"""Use UTC bar-end timestamps and confirmed closing-price turns throughout."""
import numpy as np
import pandas as pd
from alex.data import gap_indices


def candles(q, minutes):
    # Broker clock fixed at UTC+2. Midnight there rolls the FX session.
    # Weekly close is labelled Sunday 22 UTC to avoid partial Friday data.
    shift = pd.Timedelta(hours=2, days=3 if minutes==10080 else 0)
    step = pd.Timedelta(minutes=minutes)
    labels = (q.index+shift).floor(step)+step-shift
    agg = {"BidOpen":"first","BidHigh":"max","BidLow":"min","BidClose":"last","AskHigh":"max"}
    c = q.groupby(labels,sort=False).agg(agg)
    c.columns = ["o","h","l","c","ah"]
    return c


def swings(c, k):
    """At time t can only confirm a pivot at t-k. Last break selects the trend."""
    center = c.shift(k)
    left = c.shift(k+1).rolling(k)
    right = c.rolling(k)
    top = center.where((center>left.max())&(center>=right.max()))
    bot = center.where((center<left.min())&(center<=right.min()))
    hi,lo = top.ffill(),bot.ffill()
    up = (c>hi)&(c.shift(1)<=hi)
    dn = (c<lo)&(c.shift(1)>=lo)
    bias = pd.Series(np.select([up,dn],[1,-1],default=np.nan),index=c.index)
    bias = bias.ffill().fillna(0).astype(int)
    shift = bias.where(bias*bias.shift(1)==-1,0)
    return pd.DataFrame(dict(high=hi,low=lo,turn=top.combine_first(bot),bias=bias,shift=shift))


def context(q, cfg):
    m = candles(q,cfg["minutes"])
    s = swings(m.c,cfg["pivot"])
    m["shift"] = s["shift"]
    delta = pd.Timedelta(minutes=cfg["minutes"])
    m["complete"] = q.BidOpen.groupby(q.index.floor(delta)+delta).size()>=0.8*cfg["minutes"]
    higher = {}
    for n,minutes in [("W",10080),("D",1440),("H4",240)]:
        b = candles(m.rename(columns=dict(o="BidOpen",h="BidHigh",l="BidLow",c="BidClose",ah="AskHigh")).set_axis(
            m.index-pd.Timedelta(minutes=cfg["minutes"])),minutes)
        state = swings(b.c,cfg["higher_pivot"])
        higher[n] = b.join(state)
        m[n] = state.bias.reindex(m.index,method="ffill").fillna(0).astype(int)
    m["long"] = (m[["W","D","H4"]]==1).sum(axis=1)
    m["short"] = (m[["W","D","H4"]]==-1).sum(axis=1)
    m["bias"] = np.select([m.long>=2,m.short>=2],[1,-1],default=0)
    h4 = higher["H4"]
    m["ema"] = h4.c.ewm(span=50,adjust=False,min_periods=50).mean().reindex(m.index,method="ffill")
    return m, higher


def pieces(q):
    breaks = [0,*gap_indices(q.index),len(q)]
    for start,stop in zip(breaks,breaks[1:]):
        yield q.iloc[start:stop]
