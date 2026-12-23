"""Inter-province route compiler. All names, times and capacity records are synthetic."""
import math
from collections import Counter
from itertools import product
import planner as base

KINDS=('AMBULANCE','HOSPITAL','AIRPORT','AIR','VOLUNTEER')
GROUP={'t':'Pickup ambulance','h':'Receiving hospital','a':'Departure airport','b':'Arrival airport',
       'f':'Flight crew','u':'Last-mile ambulance','vol':'Volunteer support'}
TIMEOUT={'AMBULANCE':20,'AIR':55,'AIRPORT':45,'VOLUNTEER':30,'HOSPITAL':30}
def local_minute(at):return ((at//60)+480)%1440
def off_hours(r,at):
    m=local_minute(at);a=r.get('opens',0);b=r.get('closes',0)
    return not (a==b or (a<=m<b if a<b else m>=a or m<b))
def directory(start):
    rs=base.resources(start)
    for x in rs.values():
        x.update(reply='ACCEPTED',night='ACCEPTED',weather=True,opens=0,closes=0)
    def add(rid,kind,name,n,cap=1,delay=9):
        rs[rid]=dict(id=rid,kind=kind,name=name,node=n,cap=cap,mask=15 if kind in ('AIR','AMBULANCE') else 0,
            status='AVAILABLE',updated=start-90,expires=start+86400,source='Training network',delay=delay,
            rev=1,airClear=True,helipad=False,opens=420 if kind=='AIRPORT' else 0,
            closes=1260 if kind=='AIRPORT' else 0,reply='ACCEPTED',night='ACCEPTED',weather=True)
    for n,rid in [(5,'WST'),(15,'OLD'),(6,'LIN'),(17,'SGT'),(8,'JAD'),(24,'LAG')]:
        add(rid,'AIRPORT',base.NAMES[n]+' Airport',n,2,12)
        add('FLT-'+rid,'AIR',base.NAMES[n]+' Air Rescue',n,1,10)
    for n in (0,12,19):
        add('VOL-'+str(n+1).zfill(2),'VOLUNTEER',base.NAMES[n]+' Support',n,2)
    return rs

def groups(plan):
    return list(plan.get('groups',('t','h')))
def final_team(plan):return plan.get('u',plan['t'])
def loc(c):return c.get('checkpoint',c['node'])
def gate(r,c,now,used):
    rid=r['id'];kind=r['kind'];n=r['node']
    if rid in c.get('blocked',[]): return 'DECLINED_OR_INTERRUPTED'
    if r['status']!='AVAILABLE':return r['status']
    if not r['updated']<=now<r['expires']:return 'STALE'
    if r['cap']<=used.get(rid,0):return 'NO_CAPACITY'
    target=c.get('target','ANY');origin=base.zone(c['node'])
    if kind in ('AMBULANCE','AIR','HOSPITAL'):
        need=base.SPECIALTIES[c['need']]
        if r['mask'] & need!=need:return 'CAPABILITY'
    if kind=='HOSPITAL':
        if n==loc(c):return 'SAME_FACILITY'
        if base.zone(n)==origin:return 'SAME_REGION'
        if target!='ANY' and base.zone(n)!=target:return 'DESTINATION_PROVINCE'
    if kind in ('AIRPORT','AIR'):
        if not c.get('air') or c.get('routeMode')!='AIR':return 'AIR_NOT_AUTHORIZED'
        if not r.get('weather'):return 'WEATHER_HOLD'
        if kind=='AIR' and not r['airClear']:return 'AIRSPACE_HOLD'
    if kind=='VOLUNTEER':
        if not c.get('support'):return 'SUPPORT_NOT_REQUESTED'
        if base.zone(n)!=base.zone(loc(c)):return 'OUTSIDE_SUPPORT_AREA'
    return ''

def road(c,a,b):
    return base.road(a,b,tuple(tuple(x) for x in c.get('closedRoads',[])))
def leg(name,mode,route,rid):
    return dict(name=name,mode=mode,nodes=route[2],minutes=round(route[0],3),km=round(route[1],2),rid=rid)
def pickup(c,t):
    n=loc(c)
    if c.get('onboard')==t['id']:return (0,0,[n])
    return road(c,t['node'],n)
def combine(c,rs,now):
    """Rebuild from resource references, including times at which the two slots are needed."""
    t,h=rs['t'],rs['h'];n=loc(c);dest=h['node']
    lead=pickup(c,t)
    if not lead:return 'NO_PICKUP_PATH'
    legs=[leg('Rendezvous' if c.get('onboard') else 'Approach','ROAD',lead,t['id'])]
    minimum=4;slots={};distance=0
    handoff=3 if c.get('onboard') and t['id']!=c['onboard'] else 0
    if 'a' in rs:
        a,b,f,u=[rs[k] for k in ('a','b','f','u')]
        if not c['air'] or f['node']!=a['node'] or base.zone(n)!=base.zone(a['node']) or base.zone(b['node'])!=base.zone(dest) or base.zone(u['node'])!=base.zone(dest) or base.zone(t['node'])!=base.zone(n) or base.zone(n)==base.zone(dest):return 'CORRIDOR_MISMATCH'
        out=road(c,n,a['node']);last=road(c,b['node'],dest);meet=road(c,u['node'],b['node'])
        if not (out and last and meet):return 'NO_ROUTE'
        # Deliberately fictional corridor distances, with 4 km per grid unit for local offsets.
        distance=140*abs(base.ZONES.index(base.zone(n))-base.ZONES.index(base.zone(dest)))+4*abs(a['node']//5-b['node']//5)
        flight=(distance/5,distance,[a['node'],b['node']])
        legs.extend([leg('To airport','ROAD',out,t['id']),leg('Inter-province flight','AIR',flight,f['id']),leg('To hospital','ROAD',last,u['id'])])
        # Arrival ambulance can position while the inbound transfer is under way.
        if meet[0]>lead[0]+out[0]+flight[0]+9:return 'LAST_MILE_LATE'
        minimum=18
        depart=lead[0]+out[0]+9+handoff;land=depart+flight[0]
        for g,offset in [('a',depart),('b',land)]:
            at=now+math.ceil(offset*60);r=rs[g]
            if r['expires']<=at:return 'SLOT_EXPIRED'
            slots[g]=dict(offset=math.ceil(offset*60),night=off_hours(r,at),
                          station=r['id'],province=base.zone(r['node']))
        cost=round(2300+35*distance+240+9*(lead[1]+out[1]+last[1]+meet[1]))
    else:
        direct=road(c,n,dest)
        if not direct:return 'NO_ROUTE'
        legs.append(leg('Hospital transfer','ROAD',direct,t['id']))
        cost=round(120+9*(lead[1]+direct[1]))
    minimum+=handoff
    total=sum(x['minutes'] for x in legs)
    eta=math.ceil(total+minimum);p90=math.ceil(total*1.18+minimum)
    if not c['due'] or now+p90*60>c['due']:return 'DEADLINE'
    path=[n]
    for x in legs[1:]:path+=x['nodes'][1:]
    if 'vol' in rs and base.zone(rs['vol']['node'])!=base.zone(n):return 'OUTSIDE_SUPPORT_AREA'
    outp={g:r['id'] for g,r in rs.items()}
    outp.update(groups=list(rs),transport='AIR' if 'a' in rs else 'AMBULANCE',dest=dest,facility=h['name'],
        lead=lead[2],path=path,legs=legs,slots=slots,km=round(sum(x['km'] for x in legs),1),buffer=minimum,
        eta=eta,p90=p90,cost=cost,minutes=[legs[0]['minutes'],round(total-legs[0]['minutes'],3)],
        revisions={g:r['rev'] for g,r in rs.items()},score=round(p90+max(r['delay'] for r in rs.values())/60,3))
    if 'a' in rs:outp.update(positioning=leg('Arrival crew positioning','ROAD',meet,u['id']))
    return outp

def solve(w,c):
    now=w['now'];used=base.usage(w,c['id']);rejects={};reasons=Counter()
    sets={k:[] for k in KINDS}
    for r in w['resources'].values():
        why=gate(r,c,now,used)
        if why:rejects[r['id']]=why
        else:sets[r['kind']].append(r)
    n=loc(c);z=base.zone(n)
    def near(rows,at):
        def rank(r):
            path=road(c,r['node'],at)
            return (0 if r['id']==c.get('onboard') else 1,path[0] if path else 1e9,r['delay'],r['id'])
        return sorted(rows,key=rank)
    support=near(sets['VOLUNTEER'],n)[:1] if c.get('support') else [None]
    pool=[]
    def attempt(rs):
        if not support:reasons['NO_LOCAL_VOLUNTEER']+=1;return
        if support[0]:rs['vol']=support[0]
        p=combine(c,rs,now)
        if isinstance(p,str):reasons[p]+=1
        else:pool.append(p)
    if c.get('routeMode')=='AIR':
        if not c.get('air'):reasons['AIR_NOT_AUTHORIZED']+=1
        else:
            # Bound combinatorics on a local machine. Per province, three nearest crews and hubs.
            for province in base.ZONES:
                if province==z or c.get('target','ANY') not in ('ANY',province):continue
                def local(k,which):return [r for r in sets[k] if base.zone(r['node'])==which]
                for a in near(local('AIRPORT',z),n)[:3]:
                    planes=[f for f in sets['AIR'] if f['node']==a['node']][:2]
                    for b in sorted(local('AIRPORT',province),key=lambda r:(r['delay'],r['id']))[:3]:
                        for t,f,u,h in product(near(local('AMBULANCE',z),n)[:3],planes,
                          near(local('AMBULANCE',province),b['node'])[:3],near(local('HOSPITAL',province),b['node'])[:5]):
                            attempt(dict(t=t,a=a,f=f,b=b,u=u,h=h))
            if not pool:reasons['NO_COMPLETE_AIR_CORRIDOR']+=1
    else:
        for t,h in product(sets['AMBULANCE'],sets['HOSPITAL']):attempt(dict(t=t,h=h))
    def rank(p):
        return (p['score'],p['cost'],tuple(p[g] for g in groups(p)))
    pool.sort(key=rank)
    picks=[]
    if pool:
        first=pool[0];picks.append(first)
        for test in [lambda x:x['t']!=first['t'] and x['h']==first['h'],
                     lambda x:(x.get('a'),x.get('b'))!=(first.get('a'),first.get('b')) if 'a' in first else x['h']!=first['h'] and x['t'] not in {p['t'] for p in picks}]:
            other=next((x for x in pool if x not in picks and test(x)),None)
            if other:picks.append(other)
        for p in pool:
            if len(picks)>=3:break
            if p not in picks:picks.append(p)
    return picks,dict(rejected=rejects,pairReasons=dict(reasons),feasible=len(pool),
          solver='FEASIBLE' if pool else 'INFEASIBLE',snapshot=now)
def eligible(w,c,p):
    if not (c['verified'] and c['reviewed'] and c['rule']==base.RULE):return 'REVIEW_REQUIRED'
    used=base.usage(w,c['id']);rs={}
    for g in groups(p):
        r=w['resources'].get(p[g])
        if not r:return 'RESOURCE_MISSING'
        reason=gate(r,c,w['now'],used)
        if reason:return reason
        if r['rev']!=p['revisions'][g]:return 'CAPACITY_CHANGED'
        rs[g]=r
    new=combine(c,rs,w['now'])
    if isinstance(new,str):return new
    return '' if new==p else 'ROUTE_OR_SLOT_CHANGED'

def milestones(c,p):
    """Time to each checkpoint in seconds. Includes loading and airside dwell times."""
    seconds=0
    points=[]
    for i,l in enumerate(p['legs']):
        if i==1:seconds+=180 if c.get('onboard') and p['t']!=c['onboard'] else 0
        if p['transport']=='AIR' and i in (2,3):seconds+=540
        if p['transport']!='AIR' and i==1:seconds+=240
        nodes=l['nodes']
        points.append(dict(s=round(seconds),node=nodes[0],leg=i,mode=l['mode'],team=l['rid']))
        for a,b in zip(nodes,nodes[1:]):
            seconds+=60*(l['minutes'] if l['mode']=='AIR' else base.ROADS[a,b][0])
            points.append(dict(s=round(seconds),node=b,leg=i,mode=l['mode'],team=l['rid']))
    return points
def position(c,now):
    p=c['plans'][c['selected']]
    elapsed=max(0,now-c['started'])
    steps=c['journey'];i=max(i for i,x in enumerate(steps) if x['s']<=elapsed)
    point=steps[i];nxt=steps[i+1] if i+1<len(steps) else None
    return dict(**point,index=i,elapsed=elapsed,next=nxt,remaining=max(0,p['eta']*60-elapsed),
                fraction=round(min(1,elapsed/(60*p['eta'])),4))

