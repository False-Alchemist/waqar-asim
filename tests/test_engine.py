import json
import hashlib
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

from engine import settle, confirms, levels, session_at, evaluate
from followup import patterns
from controls import matches
from market import BO,BH,BL,BC,AO,AH,AL,AC

CFG=json.loads(Path("rules.json").read_text())
V2={**CFG,**json.loads(Path("followup.json").read_text())}


def flat():
    return np.tile([1000.,1001.,999.,1000.,1002.,1003.,1001.,1002.],(1440,1))


class Execution(unittest.TestCase):
    def setUp(self):
        self.q=flat()
        self.row=dict(side="long",entry=500,fill_signed=1003,risk=30,pivot_signed=1010)

    def test_stop_first(self):
        self.q[500,BH]=1350
        self.q[500,BL]=970
        r=settle(self.q,self.row,CFG)
        self.assertEqual((r["reason"],r["ambiguous"]),("stop",1))
        self.assertAlmostEqual(r["net_r"],-38/30)

    def test_both_targets(self):
        self.q[500,BH]=1303
        r=settle(self.q,self.row,CFG)
        self.assertEqual((r["reason"],r["partial"]),("target",500))
        self.assertAlmostEqual(r["net_r"],6.5-7/30)

    def test_next_bar_protection(self):
        self.q[500,BH]=1093
        self.q[501,BO]=1010
        self.q[501,BH]=1012
        r=settle(self.q,self.row,CFG)
        self.assertEqual((r["protected_from"],r["exit"]),(501,501))
        self.assertAlmostEqual(r["net_r"],1.5-7.5/30)

    def test_short_uses_ask(self):
        self.q[500,AH]=1029
        self.q[500,BH]=1027
        r=settle(self.q,dict(self.row,side="short",fill_signed=-999,pivot_signed=-985),CFG)
        self.assertAlmostEqual(r["net_r"],-38/30)

    def test_gap_and_adverse_open(self):
        self.q[501]=np.nan
        self.assertEqual(settle(self.q,self.row,CFG)["reason"],"gap_assumption")
        self.q[501]=flat()[0]-45
        self.assertLess(settle(self.q,self.row,CFG)["net_r"],-1.5)

    def test_time_exit(self):
        self.q[1200,BH]=1800
        r=settle(self.q,self.row,CFG)
        self.assertEqual((r["exit"],r["reason"]),(1200,"time"))


class Entry(unittest.TestCase):
    def test_dst_mismatch(self):
        self.assertEqual(session_at(pd.Timestamp("2024-03-15"),450,CFG),"London")
        self.assertEqual(session_at(pd.Timestamp("2024-03-15"),690,CFG),"London")
        self.assertEqual(session_at(pd.Timestamp("2024-03-15"),735,CFG),"New York")
        self.assertIsNone(session_at(pd.Timestamp("2024-01-15"),735,CFG))
        self.assertIsNone(session_at(pd.Timestamp("2024-07-15"),900,CFG))

    def test_closed_m5(self):
        q=flat()
        q[490,BO],q[494,BC],q[495,BO],q[499,BC]=1001,999,999,1001
        self.assertIsNone(confirms(q,498,1,3))
        self.assertEqual(confirms(q,499,1,3),"m5")

    def test_next_open_and_future_invariance(self):
        q=flat()
        q[500,BL]=978
        q[500,BC],q[500,BH]=1003,1004
        day=pd.Timestamp("2024-01-15")
        def check(q):
            row={}
            key=("Asia",1)
            lv=dict(levels(q,flat(),CFG))
            state=evaluate(day,q,flat(),key,lv[key],dict(levels(flat(),flat(),CFG)),CFG,row)
            self.assertEqual((state,row["signal"],row["entry"],row["fill_signed"]),("eligible",500,501,1003))
            return row
        result=check(q)
        q[501,BH]=50000
        q[502:]=np.nan
        self.assertEqual(check(q),result)

    def test_off_hours_hit_consumes_level(self):
        q=flat()
        q[[395,550],BH]=1010
        self.assertEqual(dict(levels(q,flat(),CFG))[("Asia",-1)][2],395)

    def test_second_sweep(self):
        q=flat()
        q[500,BL]=980
        q[502,[BH,BC]]=[1006,1005]
        q[508,BL]=978
        q[510,[BH,BC]]=[1004,1003]
        self.assertIn((500,502,508,510),list(patterns(q,flat(),1,V2)))
        q[511:]=np.nan
        self.assertIn((500,502,508,510),list(patterns(q,flat(),1,V2)))

    def test_divergence_waits_for_peer(self):
        q=flat()
        q[500,BL]=980
        q[502,[BH,BC]]=[1006,1005]
        other=q.copy()
        other[508,BL]=975
        q[509,[BH,BC]]=[1004,1003]
        cfg=dict(V2,use_held_pair=True)
        self.assertIn((500,502,508,509),list(patterns(q,other,1,cfg)))
        q[509,BL]=979
        self.assertFalse(list(patterns(q,other,1,cfg)))


class Evidence(unittest.TestCase):
    def test_no_double_match(self):
        self.assertEqual(matches([("EU",1,500)]*2,[("EU",1,470)]),1)
        self.assertEqual(matches([("EU",1,500)],[("EU",1,469)]),0)

    def test_ledger(self):
        c=pd.read_csv("data/claims.csv")
        self.assertTrue((c.page==c.id+36).all())
        self.assertEqual(c.id.tolist(),list(range(1,106)))
        self.assertAlmostEqual(c.result_pp.sum(),103.45)
        self.assertEqual(c.result_pp.gt(0).sum(),44)
        self.assertEqual(c.result_pp.lt(0).sum(),32)
        self.assertEqual(pd.read_csv("data/ledger.csv").ledger_id.nunique(),105)

    def test_inventory(self):
        data=pd.read_csv("data/quotes.csv")
        self.assertEqual(data.status.eq("ok").sum(),280)
        self.assertTrue(data.file.is_unique)

    def test_published_fills(self):
        for file in Path("reports").glob("trades*.csv"):
            df=pd.read_csv(file)
            self.assertTrue((df.entry==df.signal+1).all())
            self.assertTrue((df.exit>=df.entry).all())
            self.assertTrue((df.groupby(["date","pair"]).size()<=2).all())
            self.assertFalse((df.date.eq(df.date.shift()) & df.entry.le(df.exit.shift())).any())

    def test_controls_reconcile(self):
        for c in pd.read_csv("reports/control.csv").itertuples():
            suffix="" if c.model=="base" else "_"+c.model
            self.assertEqual(c.actual,pd.read_csv("reports/alignment"+suffix+".csv").matched.sum())

    def test_pinned_run(self):
        hashes=json.loads(Path("reports/run.json").read_text())["sha256"]
        hashes.update(json.loads(Path("reports/followup_hashes.json").read_text()))
        for name,digest in hashes.items():
            self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(),digest,name)
