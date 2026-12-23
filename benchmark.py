"""Paired, synthetic planner experiment. This measures policies, not clinical outcomes."""
from planner import BASE, SPECIALTIES, resources, solve, zone
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import mean
import argparse,csv,json,random,platform,sys,time,gzip,hashlib,math

def percentile(v,q):
    if not v:return None
    x=sorted(v);a=q*(len(v)-1);i=int(a)
    return round(x[i]+(x[min(i+1,len(v)-1)]-x[i])*(a-i),4)
def build_directory():
    r=resources(BASE)
    for i in range(27):
        rid='EXT-%02d'%i
        proto=list(r.values())[i%21].copy()
        proto.update(id=rid,name=rid,node=(i*7+2)%25,delay=5+(i*11)%13,cap=1,status='AVAILABLE',
                     expires=BASE+86400,helipad=False,airClear=False)
        r[rid]=proto
    assert len(r)==50
    return r

R=build_directory()
@lru_cache(None)
def catalogue(node,need):
    c=dict(id='sim',node=node,need=need,air=True,due=BASE+120*60)
    plans,_=solve(dict(resources=R,cases={},now=BASE),c,policy='central',limit=2000)
    return dict(fixed=sorted(plans,key=lambda p:(p['t'],p['h'])),central=plans,
        nearest=sorted(plans,key=lambda p:(p['minutes'][0],p['km'],p['t'],p['h'])),
        relay=sorted(plans,key=lambda p:(p['score'],p['cost'],p['t'],p['h'])))
def scenario(seed,n):
    rng=random.Random(seed)
    return [(i,rng.randrange(25),rng.choice(list(SPECIALTIES)),rng.choice([30,45,60,90]),
             rng.random()<.25,rng.randrange(4,22),rng.random()<.09) for i in range(n)]

def simulate(seed,tasks,policy):
    # Bursts of 20 simultaneously queued jobs. Capacity renews between independent bursts.
    for j in range(0,len(tasks),20):
        used=Counter()
        group=sorted(tasks[j:j+20],key=lambda x:(not x[4],x[0]))
        for i,node,need,window,red,verify,disrupt in group:
            candidates=catalogue(node,need)[policy]
            elapsed=verify;tries=0;blocked=set();committed=None;picked=None;recovered=False
            for p in candidates:
                if tries>=3:break
                if any(p[g] in blocked or used[p[g]]>=R[p[g]]['cap'] for g in ('t','h')):continue
                if elapsed+p['p90']*60>window*60:continue
                tries+=1
                wait=0;bad=[]
                for rid in (p['t'],p['h']):
                    # Common random numbers keyed by resource and case, independent of policy.
                    key=f'{seed}/{i}/{rid}'.encode()
                    v=hashlib.sha256(key).digest()
                    cutoff={'AMBULANCE':20,'AIR':55,'HOSPITAL':30}[R[rid]['kind']]
                    reply=min(cutoff,R[rid]['delay']+v[1]%6)
                    if v[0]<18:reply=cutoff
                    if v[0]<42 or reply>=cutoff:bad.append(rid)
                    wait=max(wait,reply)
                elapsed+=wait
                if bad: blocked.update(bad);continue
                if elapsed+p['p90']*60>window*60:continue
                if committed is None:committed=elapsed
                if disrupt and not recovered:
                    blocked.add(p['t']);elapsed+=12;recovered=True;continue
                for g in ('t','h'):
                    used[p[g]]+=1
                    assert used[p[g]]<=R[p[g]]['cap']
                picked=p;break
            yield (i,zone(node),need,red,window,tries,committed,
                   picked['eta'] if picked else None,picked['cost'] if picked else None,
                   recovered,bool(picked),picked['t'] if picked else None,picked['h'] if picked else None)
def bootstrap(v):
    rng=random.Random(20261221)
    sample=[mean(rng.choices(v,k=len(v))) for _ in range(2000)]
    return [percentile(sample,.025),percentile(sample,.975)]
def run(out,sizes,seeds):
    out.mkdir(exist_ok=True,parents=True)
    policies=['fixed','central','nearest','relay']
    summary=[];start=time.perf_counter()
    with gzip.open(out/'paired_cases.csv.gz','wt',encoding='utf-8',newline='') as log:
        wr=csv.writer(log,lineterminator='\n')
        wr.writerow(['size','seed','policy','case','zone','service','red','window_min','attempts','commit_s',
                     'eta_min','cost_cny','interrupted','allocated','unit','hospital'])
        for n in sizes:
            for seed in seeds:
                common=scenario(seed,n)
                for policy in policies:
                    result=list(simulate(seed,common,policy))
                    for row in result:wr.writerow((n,seed,policy,*row))
                    times=[r[6] for r in result if r[6]!=None]
                    eta=[r[7] for r in result if r[7]!=None]
                    summary.append(dict(size=n,seed=seed,policy=policy,committed=len(times),unconfirmed=n-len(times),
                       allocated=len(eta),median_commit_s=percentile(times,.5),p95_commit_s=percentile(times,.95),
                       median_eta_min=percentile(eta,.5),interruptions=sum(r[9] for r in result),
                       replacements=sum(r[9] and r[10] for r in result)))
    with (out/'policies.csv').open('w',encoding='utf-8',newline='') as f:
        wr=csv.DictWriter(f,list(summary[0]),lineterminator='\n');wr.writeheader();wr.writerows(summary)
    info=dict(label='SYNTHETIC PLANNER EXPERIMENT ONLY',python=sys.version,platform=platform.platform(),sizes=sizes,seeds=seeds,
        policies=policies,rows=sum(sizes)*len(seeds)*len(policies),resource_count=len(R),
        seconds=round(time.perf_counter()-start,4),delta_allocation_percentage_points=[])
    if len(seeds)>=30:
        for n in sizes:
            for control in policies[:-1]:
                subset={p:[r['allocated'] for r in summary if r['size']==n and r['policy']==p] for p in [control,'relay']}
                diff=[100*(b-a)/n for a,b in zip(subset[control],subset['relay'])]
                info['delta_allocation_percentage_points'].append(dict(size=n,relay_minus=control,mean=round(mean(diff),4),
                    paired_seed_bootstrap_95=bootstrap(diff)))
    (out/'experiment.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    print(f"Wrote {info['rows']:,} case-policy observations, {len(summary)} summaries. Synthetic only.")
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',default='run/bench');p.add_argument('--seeds',type=int,default=30,choices=range(1,31))
    p.add_argument('--cases',type=int,choices=(12,100,1000))
    args=p.parse_args()
    run(Path(args.output),[args.cases] if args.cases else [12,100,1000],list(range(42,42+args.seeds)))

