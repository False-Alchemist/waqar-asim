"""Compare actual choices to model states, without changing any orders."""
from collections import Counter
from phase3.score import records,minute,clock,OUT,write,bykey,matching,diagnose,windows,pd

def audit():
    calls=records('data/claims.csv')
    rationale=records("data/rationales.csv")
    fills=records(OUT/'proof_fills.csv')
    events=bykey(records(OUT/'proof_events.csv'))
    rep=records(OUT/'replication.csv')
    led=[]
    for x,c,r in zip(rep,calls,rationale,strict=True):
        assert x["id"]==c["id"]==r["id"]
        t=minute(x['post_utc'])
        same=[f for f in fills if f['date']==x['date'] and f['pair']==x['pair']]
        earlier=[f for f in same if int(f['entry'])<t]
        order="unmatched"
        leave=""
        if x['matched']=='1':
            trade=fills[int(x['fill_id'])-1]
            leave=clock(trade['exit'])
            order=('entered later' if int(trade['entry'])>t else 'closed earlier' if int(trade['exit'])<t else 'overlaps post minute')
        inside=any(a<=t<b for _,a,b in windows(pd.Timestamp(x['date'])))
        led.append(dict(**x,post_in_window=int(inside),at_post=order,exit_utc=leave,prior_pair_entries=len(earlier),
            earlier_entry_times=' '.join(clock(e['entry']) for e in earlier),support=r['support'],reason_reported=r['reported_logic'],
            uncertainty=r['unresolved'],printed_page=c['page']))
    write('case_audit',led)
    g=bykey(fills)
    reported=[]
    for a in records("data/alternatives.csv"):
        c=calls[int(a['id'])-1]
        if not a['utc']:
            reported.append(dict(**a,model='No exact timestamp',nearby_fill=''))
            continue
        y=dict(c,time=minute(a['utc']))
        f=matching([y],g.get((c['date'],c['pair'],c['side']),[]),-5,5).get(c['id'])
        reason,e=diagnose(y,events,f,-5,5)
        reported.append(dict(**a,model=reason,nearby_fill=clock(f['entry']) if f else ''))
    write("decisions",reported)
    for group in ('design','evaluation'):
        print(group,Counter(r['at_post'] for r in led if r['group']==group))
    print("caps with two earlier same-pair fills",sum(x['prior_pair_entries']>=2 and x['diagnosis']=='position cap' for x in led))
    print("inside window",sum(x['post_in_window'] for x in led))
if __name__=='__main__':
    audit()
