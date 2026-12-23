"""Prepare pre-decision comparisons. No order simulation, performance or optimization."""
import csv
import gzip
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

PAIRS = ("EURUSD", "GBPUSD")
LOCAL = Path("private")
MINUTE = timedelta(minutes=1)


def read_csv(filename):
    with open(filename) as f:
        return list(csv.DictReader(f))


def write_csv(filename, rows):
    with open(filename, "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def minute(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m


def extreme(q, long):
    return min(bar[2] for bar in q) if long else max(bar[1] for bar in q)


def reclaimed(q, long):
    """Last closed bar went strictly through the prior 15-bar extreme then back."""
    if len(q) != 16 or not all(q):
        return False
    level = extreme(q[:-1], long)
    return q[-1][2] < level < q[-1][3] if long else q[-1][1] > level > q[-1][3]


def complete(series, end):
    return end >= 30 and all(len(series[p]) >= end and all(series[p][end-30:end]) for p in PAIRS)


def visible(series, end):
    if not complete(series, end):
        raise ValueError("Missing closed candles")
    return {p:series[p][end-30:end] for p in PAIRS}


def earlier_cases(rows, windows):
    # 22 and 23 are the same setup. Row 99 has an unresolved real-time pair label.
    events = [(r["date"], r["pair"], minute(r["commentary_utc"])) for r in rows]
    seen = set()
    for c in rows:
        k, pair, day = c["id"], c["pair"], c["date"]
        t = minute(c["commentary_utc"])
        episode = (day, pair, c["side"], t)
        duplicate = episode in seen
        seen.add(episode)
        series = windows[k]
        matches = []
        if duplicate:
            reason = "shared chart"
        elif k=="99":
            reason = "pair correction"
        elif not complete(series, 90):
            reason = "incomplete call window"
        else:
            for end in range(30, 60):
                then = t + end - 90
                if any(day==d and pair==p and abs(then-post)<=15 for d,p,post in events):
                    continue
                if complete(series, end) and reclaimed(series[pair][end-16:end], c["side"]=="long"):
                    matches.append(end)
            reason = "unlabelled" if matches else "no eligible comparison"
        end = matches[-1] if matches else None
        earlier = t + end - 90 if end else None
        yield dict(id=k, status=reason, eligible=len(matches), offset_min=end-90 if end else "",
                   earlier_utc=f"{earlier//60:02}:{earlier%60:02}" if end else "",
                   post_utc=c["commentary_utc"])


def later_context():
    # This explanation is later than the original 120-bar replay. Read only that half hour.
    start = datetime(2026, 9, 8, 15, 24)
    archive = {r["file"]:r["sha256"] for r in read_csv("data/quotes.csv") if r["status"]=="ok"}
    result = {}
    for pair in PAIRS:
        key = pair+"/2026/36.csv.gz"
        path = LOCAL/"quotes"/key
        if hashlib.sha256(path.read_bytes()).hexdigest()!=archive[key]:
            raise ValueError("Archive changed")
        bars = {}
        with gzip.open(path,"rt") as f:
            for row in csv.DictReader(f):
                when = datetime.strptime(row["DateTime"],"%m/%d/%Y %H:%M:%S.%f")
                if start <= when < start+30*MINUTE:
                    o,h,l,c = [round(float(row["Bid"+field])*100000) for field in ("Open","High","Low","Close")]
                    if not (0 < l <= min(o,c) <= max(o,c) <= h):
                        raise ValueError("Invalid bar")
                    if when in bars and bars[when]!=[o,h,l,c]:
                        raise ValueError("Conflict")
                    bars[when] = [o,h,l,c]
        result[pair] = [bars[start+i*MINUTE] for i in range(30)]
    return result


def contrasts(rows, windows, earlier, extra):
    """Include only closed candles. Report times, including the skip, can lag decisions."""
    questions = [
        (80,"13:42","14:21","watch vs entry","The watch became an entry on reported M5 engulfing and M1 confirmation. PDF 21–22."),
        (79,"14:11","15:54","order vs no signal","The later update says the window had ended. Its timestamp may follow the opportunity. Personal execution unknown. PDF 24."),
        (24,"07:19","07:41","private vs add","Before each journal entry minute. First he cites divergence alone. He describes a break and second divergence for the add. The public post came later at 08:08. Video 14:17."),
        (24,"07:41","08:08","add vs publication","The displayed add precedes the post by about 26 minutes. The post chart cannot be used to select the earlier order. Video 13:52 and 14:17."),
        (49,"14:00","14:08","doubt vs order","He cited a doubt about GBPUSD, then protected EURUSD and a closed M5 candle. PDF 84–85."),
        (77,"12:39","12:54","wait vs update","Wait for M1 confirmation becomes a report of two legs at supply. Neither time is a verified execution. PDF 113."),
        (91,"14:01","14:12","watch vs retry","He wanted renewed buyer strength after the prior trade. He then cited divergence and minor inducement. PDF 126–127."),
    ]
    for r in earlier:
        if r["status"]=="unlabelled":
            questions.append((int(r["id"]), r["earlier_utc"], r["post_utc"], "unlabelled vs post",
                "The earlier minute follows a same-side sweep and reclaim. No nearby call on this pair is in the ledger. Whether he saw or took it is unknown."))
    for k,a,b,kind,why in questions:
        t = minute(rows[k-1]["commentary_utc"])
        def before(hhmm):
            if k==79 and hhmm=="15:54":
                return extra
            return visible(windows[str(k)],90+minute(hhmm)-t)
        yield dict(id=k, kind=kind, a=a, b=b, explanation=why, left=before(a), right=before(b))


def low_check(bars):
    """Sensitivity to pivot choice and clock. Intervals below are left-closed, right-open."""
    def span(pair, start, end):
        a,b = minute(start)-minute("06:38"), minute(end)-minute("06:38")
        if not 0 <= a < b <= len(bars[pair]) or not all(bars[pair][a:b]):
            raise ValueError("Invalid low window")
        return extreme(bars[pair][a:b], True)

    for anchor, end, start, cutoff, label in [
        ("07:07","07:14","07:15","07:19","first pre-entry"),
        ("07:24","07:30","07:37","07:41","second local pre-entry"),
        ("07:15","07:30","07:37","07:41","second wider pre-entry"),
        ("07:15","07:30","07:37","07:42","second wider after fill"),
        ("07:15","07:30","07:37","07:43","second wider after marker")]:
        eu,gu=[span(p,start,cutoff)-span(p,anchor,end) for p in PAIRS]
        yield dict(check=label, anchor_start=anchor, anchor_end_exclusive=end, test_start=start,
                   cutoff_exclusive=cutoff, eur_low_delta_pips=eu/10, gbp_low_delta_pips=gu/10,
                   split=int(eu>0 and gu<0))


def pivot_state(series, pair, long, end):
    """Compare the last four minutes with the preceding ten. Signed for intended side."""
    def move(p):
        ref = series[p][end-14:end-4]
        recent = series[p][end-4:end]
        if len(ref)!=10 or len(recent)!=4 or not all(ref+recent):
            return None
        return (extreme(recent,long)-extreme(ref,long))*(1 if long else -1)
    a = move(pair)
    b = move(next(p for p in PAIRS if p!=pair))
    if a is None or b is None:
        return "gap"
    if a==0 or b==0:
        return "tie"
    if a>0 and b<0:
        return "selected held"
    if a<0 and b>0:
        return "peer held"
    return "both held" if a>0 else "both broke"


def pivot_audit(rows, windows):
    # No sweep screen on controls. It would force one pair to break by design.
    events = [(r["date"], r["pair"], minute(r["commentary_utc"])) for r in rows]
    for c in rows:
        k, day, pair = c["id"], c["date"], c["pair"]
        if k in ("23","99"):
            continue
        t = minute(c["commentary_utc"])
        if any(day==d and pair==p and abs(t-45-post)<=15 for d,p,post in events):
            continue
        states = [pivot_state(windows[k],pair,c["side"]=="long",end) for end in (45,90)]
        if "gap" in states:
            continue
        yield dict(id=k, explicit_divergence=int("divergence" in c["evidence_tags"].split("|")),
                   earlier_45=states[0], at_post=states[1])


def prepare():
    rows = read_csv("data/claims.csv")
    windows = json.loads((LOCAL/"windows.json").read_text())
    earlier = list(earlier_cases(rows,windows))
    write_csv("reports/earlier.csv",earlier)
    write_csv("reports/clock_check.csv",list(low_check(windows["24"])))
    write_csv("reports/pivot_audit.csv",list(pivot_audit(rows,windows)))
    data = list(contrasts(rows, windows, earlier, later_context()))
    (LOCAL/"compare.json").write_text(json.dumps(data,separators=(",",":")))
    print(len(data), "paired comparisons")


if __name__=="__main__":
    prepare()
