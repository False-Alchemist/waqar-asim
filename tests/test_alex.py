import unittest
import numpy as np
import pandas as pd
from alex.bars import candles, swings, context
from alex.data import gap_indices
from alex.execution import Tape, simulate
from alex.generate import CFG
from alex.run import session, summary
from alex.signals import clusters, engulf
from market import COLUMNS


def make_q(t, close):
    x = np.array(close)
    return pd.DataFrame(np.c_[x,x+5,x-5,x,x+10,x+15,x+5,x+10],index=t,columns=COLUMNS)


class Alex(unittest.TestCase):
    def test_week_roll(self):
        t = pd.to_datetime(['2026-01-04 22:00','2026-01-09 21:59','2026-01-11 22:00'])
        a = candles(make_q(t,[1,2,3]),10080)
        self.assertEqual(a.c.tolist(),[2,3])
        self.assertEqual(a.index[0],t[-1])

    def test_confirmed_only(self):
        x = swings(pd.Series([2,3,8,4,3,9]),2)
        self.assertTrue(np.isnan(x.high.iloc[3]))
        self.assertEqual(x.high.iloc[4],8)
        self.assertEqual(x.bias.iloc[-1],1)

    def test_prefix_causality(self):
        t = pd.date_range("2024-01-01",periods=18000,freq="min")
        q = make_q(t,100000+np.random.default_rng(5).integers(-50,51,len(t)).cumsum())
        a,_ = context(q.iloc[:15000],CFG)
        b,_ = context(q,CFG)
        pd.testing.assert_frame_equal(a,b.loc[a.index])

    def test_three_touches(self):
        self.assertEqual(len(clusters(np.array([12,24,np.nan]),30)),0)
        self.assertEqual(clusters(np.array([1,7,14,4]),6).tolist(),[4])

    def test_signed_engulf(self):
        self.assertEqual(engulf(np.array([20,15,24]),np.array([15,24,14])).tolist(),[0,1,-1])

    def test_gap_rule(self):
        ts = pd.to_datetime(['2024-01-05 21:58','2024-01-07 22:03','2024-01-09 10:00'])
        self.assertEqual(gap_indices(ts).tolist(),[2])

    def test_clock_dst(self):
        x = pd.Series(pd.to_datetime(['2025-01-07 07:00','2025-07-07 07:00','2025-07-06 09:00']))
        self.assertEqual(session(x).tolist(),[False,True,False])

    def test_bid_ask_and_stop_first(self):
        q = np.array([[110,151,85,115,121,161,98,125]])
        self.assertEqual(simulate(q,1,110,90,150),(0,90,'stop',True))
        self.assertEqual(simulate(q,-1,110,151,90),(0,151,'stop',False))

    def test_adverse_gap(self):
        q = np.array([[75,152,72,112,85,162,82,122]])
        self.assertEqual(simulate(q,1,110,90,150),(0,75,'stop',False))
        self.assertEqual(simulate(q,-1,110,151,90),(0,90,'target',False))

    def test_expenses_and_missing_open(self):
        ix = pd.date_range("2024-01-08 08:00",periods=3,freq="min")
        a = Tape(make_q(ix,[1000,1001,1002]))
        end = pd.Timestamp("2024-01-09")
        f,r = a.trade(ix[0],1,910,end,CFG)
        self.assertEqual(r,"filled")
        self.assertEqual(f["entry"],1010)
        self.assertAlmostEqual(f["net_r"],-0.19)
        self.assertAlmostEqual(f["stress_r"],-0.30)
        self.assertEqual(a.trade(ix[0],1,910,end,CFG,True)[1],"insufficient_room")
        self.assertEqual(a.trade(ix[0]-pd.Timedelta(minutes=1),1,910,end,CFG)[1],"no_next_open")

    def test_drawdown_includes_origin(self):
        f = pd.DataFrame(dict(exited=[1,2],pair=['a','a'],net_r=[-1,-2],outcome=['stop']*2,
                              spread_only_r=[-1,-1],stress_r=[-1,-3],ambiguous=[False,False]))
        self.assertEqual(summary(f)['drawdown_r'],3)

    def test_summer_session_corrected_in_followup(self):
        from alex.follow import ny_clock, utc
        ix = pd.to_datetime(['2025-07-06 21:00','2025-07-07 20:59','2025-07-07 21:00'])
        adjusted = ny_clock(make_q(ix,[110,111,112]))
        self.assertEqual(candles(adjusted,1440).c.tolist(),[111,112])
        self.assertEqual(utc(pd.Series(adjusted.index)).tolist(),ix.tolist())

    def test_all_recorded_fills(self):
        from alex.data import OUT
        if not (OUT/'follow_fills.csv').exists():
            self.skipTest("follow-up not yet built")
        a = pd.concat(pd.read_csv(OUT/f) for f in ['fills.csv','follow_fills.csv'])
        prior = a.groupby(['variant','pair']).exited.shift()
        self.assertTrue((prior.isna()|(prior<a.entered)).all())
        self.assertTrue(((a.entered>a.shift_at)&(a.entered<=a.exited)).all())
        cost = (1.1+0.5*a.nights)/a.risk_pips
        np.testing.assert_allclose(a.net_r,a.spread_only_r-cost,atol=1.1e-6)
        np.testing.assert_allclose(a.stress_r,a.spread_only_r-2*cost,atol=1.1e-6)
        s = pd.concat([pd.read_csv(OUT/'performance.csv').query("pair=='all'"),pd.read_csv(OUT/'follow.csv')])
        for r in s.itertuples():
            f = a[(a.variant==r.variant)&((a.split==r.split)|(r.split=='all'))]
            self.assertEqual(len(f),r.trades)
            self.assertAlmostEqual(f.net_r.sum(),r.net_r,delta=.0001)
