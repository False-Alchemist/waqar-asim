"""Marked-to-cutoff forward test, with daily-block sampling and exit-order accounting."""
import numpy as np
from collections import Counter
from phase3.score import records,clock,OUT,write

def stats(tag,rows):
    x=np.array([float(r['net_r']) for r in rows])
    y=np.array([float(r['pre_commission_r']) for r in rows])
    eq=np.r_[0.,x.cumsum()]
    return dict(group=tag,trades=len(x),positive=int(sum(x>0)),win_pct=round(float((x>0).mean())*100,2),
                pre_commission_r=round(float(y.sum()),4),net_r=round(float(x.sum()),4),expectancy_r=round(float(x.mean()),4),
                profit_factor=round(float(x[x>0].sum()/-x[x<0].sum()),4) if (x<0).any() else '',
                exit_drawdown_r=round(float((np.maximum.accumulate(eq)-eq).max()),4),
                partials=sum(bool(r['partial']) for r in rows),open_mark=sum(r['why']=='mark' for r in rows))

def summarize():
    fills=records(OUT/'forward_fills.csv')
    dates=[x['date'] for x in records(OUT/'forward_coverage.csv')]
    rows=sorted(fills,key=lambda r:(r['date'],int(r['exit']),int(r['entry'])))
    eq,peak=0.,0.
    for r in rows:
        eq+=float(r['net_r'])
        peak=max(eq,peak)
        r.update(entry_utc=clock(r['entry']),exit_utc=clock(r['exit']),risk_pips=int(r['risk_ticks'])/10,
                 cumulative_r=round(eq,5),drawdown_r=round(peak-eq,5),
                 source="GMO" if r['date']>='2026-12-21' else 'FXCM')
    write('curve',rows)
    daily=[]
    for date in dates:
        part=[r for r in rows if r['date']==date]
        daily.append(dict(date=date,trades=len(part),net_r=sum(float(r['net_r']) for r in part)))
    write('daily',daily)
    report=[stats('all',rows),stats('closed',[r for r in rows if r['why']!='mark'])]
    for col in ['session','pair','source','route','style','divergence']:
        for v in sorted({r[col] for r in rows}):
            report.append(stats(col+' '+v,[r for r in rows if r[col]==v]))
    write('performance',report)
    rng=np.random.default_rng(812)
    idx=rng.integers(0,len(daily),size=(10000,len(daily)))
    nets=np.array([r['net_r'] for r in daily])[idx].sum(1)
    counts=np.array([r['trades'] for r in daily])[idx].sum(1)
    low,high=np.quantile(nets[counts>0]/counts[counts>0],[.025,.975])
    write('uncertainty',[dict(method='resample UTC dates',dates=len(daily),n=10000,low=low,high=high)])
    print('per-trade interval',low,high,'exits',Counter(r['why'] for r in rows))
    print('dates capped at four',sum(x['trades']==4 for x in daily))
if __name__=='__main__':
    summarize()
