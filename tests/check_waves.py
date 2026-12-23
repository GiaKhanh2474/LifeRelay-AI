"""Reproduce the 50-seed, 250-step synthetic automatic portal safety checks."""
import json,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from twin import make,tick,usage
def run():
    totals=Counter();faults=Counter();night=Counter()
    for seed in range(42,92):
        w=make('auto',seed)
        for _ in range(250):
            tick(w)
            assert all(n<=w['resources'][rid]['cap'] for rid,n in usage(w).items())
            for c in w['cases'].values():
                if c['status']=='CLOSED':
                    assert c['giving'] and c['receiving'] and not c['holds']
                if c['status'] in ('APPROVED','IN_TRANSIT','HANDOVER','CLOSED'):
                    assert c['approval'] and c['approval']['pv']==c['pv']
                if c['status']=='ESCALATED':
                    assert not c['holds'] and not c['closed']
        actions=Counter(e['action'] for e in w['_events'])
        assert actions['CASE_CLOSED'] and actions['APPROVAL_INVALIDATED']
        totals.update(actions)
        for e in w['_events']:
            if e['action']=='JOURNEY_INCIDENT':faults[e['note'].split(' at ')[0]]+=1
            if e.get('night') and e.get('direction'):night[e['direction']]+=1
    print(json.dumps(dict(simulation_only=True,seed_first=42,seed_last=91,
          steps_per_seed=250,disruptions=dict(sorted(faults.items())),after_hours_messages=dict(night),actions=dict(sorted(totals.items()))),indent=2))
if __name__=='__main__':run()
