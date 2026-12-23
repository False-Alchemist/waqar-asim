"""Evidence integrity, clock boundaries and comparison sampling without trade outcomes."""
import unittest
from collections import Counter
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import sqlite3
from selection import earlier_cases, pivot_state, pivot_audit, read_csv, reclaimed, visible, low_check

class Register(unittest.TestCase):
    def test_coverage(self):
        reasons=read_csv('data/rationales.csv')
        self.assertEqual([int(r["id"]) for r in reasons],list(range(1,106)))
        self.assertEqual(Counter(r["support"] for r in reasons),dict(direct=53,partial=38,missing=14))
        self.assertTrue(all(all(r.values()) and None not in r for r in reasons))
        events=read_csv('data/alternatives.csv')
        self.assertEqual([r['id'] for r in events if r['kind']=='signal withheld'],['79'])
        self.assertTrue(all(1<=int(r['id'])<=105 for r in events))
        self.assertEqual([r["id"] for r in read_csv("data/episodes.csv")],["22","23","24"])

    def test_timecodes(self):
        clips=read_csv("data/excerpts.csv")
        self.assertEqual(sum(int(c['end'])-int(c['start']) for c in clips),862)
        expected={(c['video_id'],int(t)):c['clip'] for c in clips for t in c['samples'].split()}
        expected[('47r8zX2Tk2I',1001)]='direct'
        obs=read_csv('data/observations.csv')
        self.assertEqual(len(obs),47)
        self.assertEqual({(x['video_id'],int(x['second'])):x['clip'] for x in obs},expected)
        self.assertEqual(len({r['frame_sha256'] for r in obs}),47)
        for r in obs:
            if r['clip']!='direct':
                c=clips[int(r['clip'])]
                self.assertTrue(int(c['start'])<=int(r['second'])<int(c['end']))

    def test_journal_clock(self):
        dubai=timezone(timedelta(hours=4))
        entry=datetime(2023,12,22,11,41,54,tzinfo=dubai).astimezone(timezone.utc)
        post=datetime(2023,12,22,8,8,tzinfo=timezone.utc)
        self.assertEqual(post-entry,timedelta(minutes=26,seconds=6))
        self.assertEqual(read_csv('data/claims.csv')[23]['commentary_utc'],'08:08')

    def test_coverage_controls(self):
        earlier=read_csv("reports/earlier.csv")
        self.assertEqual(len(earlier),105)
        self.assertEqual(earlier[22]["status"],"shared chart")
        self.assertEqual(earlier[98]["status"],"pair correction")
        eligible=[r for r in earlier if r["status"]=="unlabelled"]
        self.assertEqual(len(eligible),84)
        self.assertTrue(all(-60<=int(c['offset_min'])<=-31 for c in eligible))
        audit=read_csv("reports/pivot_audit.csv")
        self.assertEqual(len(audit),100)
        tagged=[x for x in audit if x["explicit_divergence"]=="1"]
        self.assertEqual(len(tagged),27)
        self.assertEqual([sum(r[k]=='selected held' for r in tagged) for k in ('earlier_45','at_post')],[5,6])


class Candles(unittest.TestCase):
    def test_strict_sweeps(self):
        q=[[100,105,95,101]]*15
        self.assertTrue(reclaimed(q+[[100,106,99,104]],False))
        self.assertFalse(reclaimed(q+[[100,106,99,105]],False))
        self.assertFalse(reclaimed(q+[[100,105,99,104]],False))
        self.assertTrue(reclaimed(q+[[100,105,94,97]],True))
        self.assertFalse(reclaimed(q+[None],True))

    def test_no_future_or_partial_bar(self):
        series={p:[[100,102,97,101]]*30+[[500,800,200,601]] for p in ('EURUSD','GBPUSD')}
        self.assertEqual(visible(series,30)['GBPUSD'][-1][0],100)
        series['EURUSD'][5]=None
        with self.assertRaises(ValueError):
            visible(series,30)

    def test_mirror(self):
        a=[[100,104,96,100]]*10+[[100,103,97,100]]*4
        b=[[100,104,96,100]]*10+[[100,109,92,100]]*4
        series={'EURUSD':a,'GBPUSD':b}
        for long in (True,False):
            self.assertEqual(pivot_state(series,'EURUSD',long,14),'selected held')
            self.assertEqual(pivot_state(series,'GBPUSD',long,14),'peer held')
        a[-1]=None
        self.assertEqual(pivot_state(series,'EURUSD',True,14),'gap')

    @unittest.skipUnless(Path("private/windows.json").is_file(),"Private data optional")
    def test_rebuild_without_outcomes(self):
        rows=read_csv("data/claims.csv")
        for r in rows:
            del r['result_pp'],r['risk_pct']
        windows=json.loads(Path('private/windows.json').read_text())
        for key,q in windows.items():
            for x in q.values():
                x[90:]=[None]*30
        for name,actual in [('earlier',earlier_cases(rows,windows)),('pivot_audit',pivot_audit(rows,windows)),
                            ('clock_check',low_check(windows["24"]))]:
            expected=read_csv(f"reports/{name}.csv")
            self.assertEqual([{k:str(v) for k,v in r.items()} for r in actual],expected)

    @unittest.skipUnless(Path("private/study.sqlite").is_file(),"Local build optional")
    def test_built_snapshots(self):
        with sqlite3.connect("file:private/study.sqlite?mode=ro",uri=True) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM evidence_map").fetchone(),(105,))
            self.assertEqual(db.execute("SELECT COUNT(*),MIN(relative_minute),MAX(relative_minute) FROM snapshots").fetchone(),(91*120,-30,-1))
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(),('ok',))
