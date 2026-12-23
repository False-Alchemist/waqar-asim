"""Run the M15 or M30 system on a new FXCM-format UTC file without editing the study."""
import argparse
import re
import pandas as pd
from alex.data import ROOT, clean
from alex.execution import Tape
from alex.generate import CFG
from alex.run import replay, summary, save
from alex.signals import candidates


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pair",type=str.upper)
    p.add_argument("csv",nargs="+",help="One or more FXCM-format M1 csv or csv.gz files for one instrument")
    p.add_argument("--minutes",type=int,choices=(15,30),default=15)
    p.add_argument("--start",help="UTC start, inclusive. Older rows warm up the model")
    p.add_argument("--end",help="UTC end, exclusive")
    args = p.parse_args()
    if not re.fullmatch('[A-Z]{6}',args.pair):
        p.error('use a six-letter FX symbol')
    table = pd.concat([pd.read_csv(name) for name in args.csv],ignore_index=True)
    end = pd.Timestamp(args.end) if args.end else None
    q,n,dupes,bad = clean(table,args.pair,end=end)
    end = min(end or pd.Timestamp.max,q.index[-1]+pd.Timedelta(minutes=1))
    start = pd.Timestamp(args.start) if args.start else q.index[0]
    if start>=end:
        p.error("start must precede the last available quote")
    print(f"{n} rows, {dupes} duplicates, {bad} invalid in range, {len(q)} used")
    x = candidates(q,CFG|dict(minutes=args.minutes))
    if x.empty:
        print("No structure shifts. Supply more history for warmup.")
        return
    variant = f"M{args.minutes}"
    records,audit = replay(Tape(q),x,args.pair,variant,[('custom',start,end)])
    out = ROOT/'custom'/args.pair/variant
    out.mkdir(exist_ok=True,parents=True)
    orders = pd.DataFrame(records)
    for f in (audit,orders):
        for col in ('entry','stop','target','exit_price','center'):
            if col in f:
                f[col] /= 1000 if args.pair.endswith('JPY') else 100000
    save("decisions",audit,out)
    save("orders",orders,out)
    print(audit.reason.value_counts().to_string())
    if records:
        print(pd.Series(summary(orders)).round(4).to_string())
    else:
        print("No fills")
    print('Saved to',out)


if __name__=="__main__":
    main()
