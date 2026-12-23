import csv
import unittest
from pathlib import Path
import numpy as np
from phase3.model import manage, try_fill, oriented, replay, trigger
from phase3.score import matching,records,OUT,minute
from phase3.prices import load

class Mechanics(unittest.TestCase):
    def test_pair_matching_maximum_then_nearest(self):
        c=[dict(id=1,time=60),dict(id=2,time=70)]
        f=[dict(entry=34),dict(entry=62)]
        self.assertEqual(matching(c,f),{1:f[0],2:f[1]})
        self.assertEqual(matching(c,f[1:]),{1:f[1]})
        self.assertEqual(matching(c,[dict(entry=76)]),{})

    def test_unique(self):
        a=records(OUT/'replication.csv')
        ids=[r['fill_id'] for r in a if r['matched']=='1']
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(len(a),105)
        for r in a:
            if r['fill_id']:
                self.assertTrue(-30<=int(r['delta'])<=5)

    def test_signed_short(self):
        q=np.array([[100,104,94,95,102,106,96,97]],float)
        x=oriented(q,-1)
        self.assertEqual(try_fill(x,'market',None,0),-99)
        self.assertEqual(try_fill(x,'stop',-97,0),-96)
        self.assertEqual(try_fill(x,'limit',-103,0),-103)
        self.assertEqual(x[10,0],-106)

    def test_two_legs(self):
        x=np.zeros((4,12))
        x[:,:]=np.array([[100],[104],[95],[101]])
        x[2,5]=90
        x[3,6:9]=104,100,105
        self.assertEqual(trigger(x,8,5,False,np.full(12,104)),'two_leg')
        x[2,7]=89
        self.assertEqual(trigger(x,8,5,False,np.full(12,104)),'M1_break')

    def test_protection_next_bar(self):
        x=np.full((12,3),1000.)
        x[9,0]=1020
        x[11,0]=1010
        x[10,0]=980
        x[10,1]=999
        tr=manage(x,0,1000,30,1009,'market',3)
        self.assertEqual((tr['protected'],tr['exit'],tr['why']),(1,1,'protected'))
        self.assertAlmostEqual(tr['net_r'],-8/30)

    def test_ambiguous_stop_first(self):
        x=np.full((12,3),1000.)
        x[9,0]=1350
        x[10,0]=960
        tr=manage(x,0,1000,30,1009,'market',3)
        self.assertEqual((tr['why'],tr['partial']),('stop',None))

    def test_limits_and_accounting(self):
        rows=records(OUT/'forward_fills.csv')
        for i,r in enumerate(rows):
            active=[z for z in rows[:i] if z['date']==r['date'] and int(z['exit'])>=int(r['entry'])]
            self.assertLess(len(active),2)
            self.assertTrue(all(z['protected'] and int(z['protected'])<=int(r['entry']) for z in active))
            self.assertTrue(30<=int(r['risk_ticks'])<=70)
            self.assertAlmostEqual(float(r['pre_commission_r'])-7/int(r['risk_ticks']),float(r['net_r']))
            self.assertGreater(int(r['entry']),int(r['signal']))
            if r['date']=='2026-11-18':
                self.assertGreaterEqual(int(r['sweep']),881)
            if r['date']=='2026-12-23':
                self.assertLess(int(r['exit']),604)

    @unittest.skipUnless(Path('private/phase3/forward.npy').exists(),'Local price inventory')
    def test_no_later_bars_in_entries(self):
        dates,a=load(True)
        for i in [2,3,6]:
            baseline=replay(dates[i],a[i],a[i-1])[1]
            q=a[i].copy()
            q[:,510:]=np.nan
            cut=replay(dates[i],q,a[i-1])[1]
            def before(rows):
                return [(x['entry'],x['pair'],x['side'],x['risk_ticks']) for x in rows if x['entry']<510]
            self.assertEqual(before(baseline),before(cut))
