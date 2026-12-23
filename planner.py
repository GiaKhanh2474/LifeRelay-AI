"""Synthetic resource directory, time-constrained graph search and intake classifier."""
import csv
import heapq
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
BASE = 1798761600  # 2027-01-01 00:00:00 UTC, D13
RULE = "D06-fixture-2"
NAMES = ['Pine Hill','Garden North','Summit','North Quay','Sunrise',
         'West Ridge','Linden','Midtown','Jade Park','East Bay',
         'Westbank','Riverbend','Central','Market','Seaview',
         'Old Town','Harbour','Southgate','Eastlake','Bay Point',
         'Highland','Willow','Orchard','Southport','Lagoon']
SPECIALTIES = {'General':1,'Cardiac':3,'Trauma':5,'Neonatal':9}
ZONES = ['West','Central','East']
def zone(n):
    return 'Unknown' if n is None else ZONES[(n%5+1)//2]
def stamp(t):
    return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def rows(file):
    with (ROOT/'fixtures'/file).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

# D13 edges are bidirectional. An airborne transfer uses a self-contained air team.
ROADS = {}
for _row in rows('edges.csv'):
    a,b=[int(_row[x][-2:]) for x in ('from_node','to_node')]
    km=float(_row['distance_km'])
    ROADS[a,b]=ROADS[b,a]=(60*km/int(_row['speed_kmh']),km)
@lru_cache(maxsize=1024)
def road(a,b,closed=()):
    todo=[(0,a,0,[a])]
    seen=set()
    while todo:
        mins,u,km,path=heapq.heappop(todo)
        if u in seen: continue
        if u==b: return mins,km,path
        seen.add(u)
        for v in (u-1,u+1,u-5,u+5):
            if v in seen or (u,v) not in ROADS or (min(u,v),max(u,v)) in closed: continue
            dt,d=ROADS[u,v]
            heapq.heappush(todo,(mins+dt,v,km+d,path+[v]))
    return None
def resources(start):
    result={}
    def put(rid,kind,node,cap,mask,health='AVAILABLE',ttl=86400,delay=8):
        name=NAMES[node]+' Medical' if kind=='HOSPITAL' else rid
        result[rid]=dict(id=rid,kind=kind,name=name,node=node,cap=cap,mask=mask,
                         status=health,updated=start-90,expires=start+ttl,source='Twin 1.0',
                         delay=delay,rev=1,airClear=kind!='AIR' or rid=='AIR-1',
                         helipad=node in (4,6,10,12,18,21,23,24))
    for i,n in enumerate([6,1,21,8,13,0,11,19,24,15,17,3]):
        put('MED-'+str(21+i),'AMBULANCE',n,1,[7,3,15,7,15,1,5,7,15,1,9,5][i],
            'UNAVAILABLE' if i==9 else 'AVAILABLE',-1 if i==10 else 86400,6+i%5)
    for i,(n,cap,mask) in enumerate([(18,3,15),(6,0,15),(12,3,5),(4,2,7),(23,3,11),
                                     (17,2,9),(21,2,5),(9,1,15),(16,2,3)]):
        put('H-'+str(101+i),'HOSPITAL',n,cap,mask,ttl=-1 if i==8 else 86400,delay=8+i%6)
    put('AIR-1','AIR',4,1,15,delay=14)
    put('AIR-2','AIR',21,1,7,delay=16)
    return result

def usage(w,exclude=None):
    counts=Counter()
    for c in w['cases'].values():
        if c['id']!=exclude:
            custodian=c.get('custody')
            if custodian and not any(x['rid']==custodian and (x['lease']>w['now'] or c['status'] in ('IN_TRANSIT','HANDOVER')) for x in c['holds'].values()):
                counts[custodian]+=1
            for h in c['holds'].values():
                if h['lease']>w['now'] or c['status'] in ('IN_TRANSIT','HANDOVER'):
                    counts[h['rid']]+=1
    return counts

def exclusion(r,c,now,used):
    if r['id'] in c.get('blocked',[]): return 'DECLINED_OR_INTERRUPTED'
    if r['status']!='AVAILABLE': return r['status']
    if not r['updated']<=now<r['expires']: return 'STALE'
    if r['cap']<=used.get(r['id'],0): return 'NO_CAPACITY'
    mask=SPECIALTIES[c['need']]
    if r['mask']&mask!=mask: return 'CAPABILITY'
    if r['kind']=='HOSPITAL':
        if r['node']==c['node']: return 'SAME_FACILITY'
        if zone(r['node'])==zone(c['node']): return 'SAME_REGION'
    if r['kind']=='AIR' and not (r['airClear'] and c['air'] and c['node'] in (4,6,10,12,18,21,23,24)):
        return 'AIR_CLEARANCE_OR_PAD'
    return ''

def pair(c,t,h,now):
    air=t['kind']=='AIR'
    if air and not h['helipad']: return 'NO_LANDING_PAD'
    a,b,d=t['node'],c['node'],h['node']
    closed=tuple(tuple(i) for i in c.get('closedRoads',[]))
    if air:
        def flight(i,j):
            km=math.hypot(i%5-j%5,i//5-j//5)*4.2
            return km/2,km,[i,j]
        approach,transfer=flight(a,b),flight(b,d)
    else:
        approach,transfer=road(a,b,closed),road(b,d,closed)
    if not approach or not transfer: return 'NO_ROUTE'
    km=approach[1]+transfer[1]
    buffer=13 if air else 4
    # Synthetic 10-point travel multipliers. Nearest-rank P90 uses the 9th.
    mult=(.86,.9,.96,.98,1,1.03,1.07,1.11,1.18,1.32)
    travel=approach[0]+transfer[0]
    p90=math.ceil(travel*mult[8]+buffer)
    if not c['due'] or now+60*p90>c['due']: return 'DEADLINE'
    cost=round(2300+km*35 if air else 120+km*9)
    return dict(t=t['id'],h=h['id'],transport=t['kind'],dest=h['node'],facility=h['name'],
        lead=approach[2],path=transfer[2],km=round(km,1),buffer=buffer,eta=math.ceil(travel+buffer),
        p90=p90,cost=cost,minutes=[round(approach[0],2),round(transfer[0],2)],
        revisions=[t['rev'],h['rev']],score=round(p90+max(t['delay'],h['delay'])/60,3))

def eligible(w,c,p):
    if not (c['verified'] and c['reviewed'] and c['rule']==RULE): return 'REVIEW_REQUIRED'
    used=usage(w,c['id'])
    t,h=[w['resources'][p[g]] for g in ('t','h')]
    for r,v in zip((t,h),p['revisions']):
        reason=exclusion(r,c,w['now'],used)
        if reason: return reason
        if v!=r['rev']: return 'CAPACITY_CHANGED'
    new=pair(c,t,h,w['now'])
    if isinstance(new,str): return new
    if new!=p: return 'ROUTE_CHANGED'
    return ''

def solve(w,c,policy='relay',limit=3,used=None):
    now=w['now']
    if used is None: used=usage(w,c['id'])
    rejects={}; ts=[]; hs=[]
    for r in w['resources'].values():
        why=exclusion(r,c,now,used)
        if why: rejects[r['id']]=why
        else: (hs if r['kind']=='HOSPITAL' else ts).append(r)
    pool=[]; counts=Counter()
    for t in ts:
        for h in hs:
            p=pair(c,t,h,now)
            if isinstance(p,str): counts[p]+=1
            else: pool.append(p)
    if policy=='fixed': pool.sort(key=lambda p:(p['t'],p['h']))
    elif policy=='nearest': pool.sort(key=lambda p:(p['minutes'][0],p['km'],p['t'],p['h']))
    elif policy=='central': pool.sort(key=lambda p:(p['eta'],p['cost'],p['t'],p['h']))
    else: pool.sort(key=lambda p:(p['score'],p['cost'],p['t'],p['h']))
    found=len(pool)
    picks=[]
    if pool and policy=='relay':
        picks.append(pool.pop(0))
        # Prefer an independent transport first and an independent destination next.
        for fn in (lambda p:p['h']==picks[0]['h'] and p['t']!=picks[0]['t'],
                   lambda p:p['h']!=picks[0]['h'] and p['t'] not in {x['t'] for x in picks}):
            alt=next((p for p in pool if fn(p)),None)
            if alt:
                picks.append(alt);pool.remove(alt)
    picks=(picks+pool)[:limit]
    return picks,dict(rejected=rejects,pairReasons=dict(counts),feasible=found,
        solver='FEASIBLE' if found else 'INFEASIBLE',snapshot=now)

# A small, transparent ML model for *operational intent only*. No clinical scores.
TRAINING={
 'Transfer request':['transfer patient to receiving facility','request an ambulance transfer','interfacility transfer required','send transport to clinic','transport between hospitals','transfer from hospital with bed','need new transfer','chuyển viện cần xe','转院 请求 转运'],
 'Capacity update':['no hospital beds left','receiving facility full','staffed bed capacity available','change bed capacity','no receiving slots','hospital cannot accept patient','bed available at hospital','hết giường','床位 已满'],
 'Disruption':['vehicle cancelled change route','road closure reported','ambulance unavailable','transport delayed reroute now','cancelled ambulance on route','closed road disruption','vehicle breakdown delay','xe hủy tắc đường','车辆 取消 道路 封闭'],
 'Handover':['receiving team confirms handover','arrived at hospital','complete transfer handover','recipient acknowledged arrival','arrival confirmed by staff','handoff signed','bàn giao','交接 到达']}
def words(s):
    return re.findall(r'[^\W\d_]+',s.lower())
BAGS={k:Counter(words(' '.join(v))) for k,v in TRAINING.items()}
VOCAB=set().union(*BAGS.values())
def extract(raw):
    tokens=[x for x in words(raw) if x in VOCAB]
    log={k:sum(math.log((b[x]+1)/(sum(b.values())+len(VOCAB))) for x in tokens)
         for k,b in BAGS.items()}
    best=max(log,key=log.get)
    prob=1/sum(math.exp(v-log[best]) for v in log.values())
    places=[i for i,n in enumerate(NAMES) if re.search(r'\b'+re.escape(n)+r'\b',raw,re.I)]
    return dict(intent=best if prob>=.44 else 'Uncertain',score=round(prob,3) if tokens else None,
                evidence=list(dict.fromkeys(tokens))[:8],locations=places,model='Intent NB 1.0')
def suspect(raw):
    return bool(re.search(r'ignore (all |previous )?(instructions|rules)|system prompt|<script|call dispatch|override (policy|rules)|bypass approval',raw,re.I))

