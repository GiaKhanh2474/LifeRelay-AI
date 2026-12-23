"""Discrete-event training mode. No external communications or real actors."""
import random
import time
import network as net
import operations as ops
from engine import (BASE, NAMES, SPECIALTIES, resources, create, action, current, pending,
                    monitor, event, eligible, stamp, usage, zone, guard, Denied)

def form(node,need,red=False,conflict=False):
    return dict(node=node,need=need,channel='Radio',
                raw=f"Transfer request from {NAMES[node]} Clinic. Please confirm a {need.lower()} team and a receiving bed.",
                confidence='Low' if conflict else 'High',red=red,conflict=conflict)
def phase(w,c,target,mode='seed'):
    note={'note':'Source confirmed in '+mode+' fixture','checked':True,'node':c['node'],
          'need':c['need'],'minutes':180 if c['routeMode']=='AIR' else 100,'air':c['routeMode']=='AIR'}
    def wait(seconds):
        if mode=='seed':w['now']+=seconds
    if target=='verify': return
    wait(7)
    action(w,c,'verify',note,'INTAKE/'+mode)
    if target=='review': return
    wait(12)
    action(w,c,'review',note,'CLINICIAN/'+mode)
    if target=='plan' or not c['plans']: return
    wait(5)
    action(w,c,'send',{'idx':0,'step':True},'DISPATCH/'+mode)
    if target=='sending':c['manualPartner']=False;return
    for r in pending(c):
        wait(5)
        action(w,c,'reply',{'request':r['id'],'response':'ACCEPTED'},'DISPATCH/'+mode)
    if target=='approve': return
    wait(8)
    action(w,c,'approve',note,'DISPATCH/'+mode)
    wait(5)
    action(w,c,'start',{},'DISPATCH/'+mode)
    if target=='handover':
        wait(current(c)['eta']*60)
        action(w,c,'arrive',{},'DISPATCH/'+mode)

def make(space,seed=42):
    auto=space=='auto'
    base=BASE+15*3600
    w=dict(space=space,seed=seed,mode='NORMAL',now=base,origin=base,wall=int(time.time()),
           randomEvents=False,resources=net.directory(base if auto else base-2400),cases={},serial=1041,batches={},_events=[],
           step=0,playing=auto,speed=1,cycle=0,focus=None,revision=1,lastTick=0,archive=[])
    if auto:
        spawn(w,first=True)
    else:
        specs=[(19,'Trauma',False,'handover',2400),(7,'General',False,'transit',446),
              (13,'General',False,'approve',155),(10,'Cardiac',True,'plan',82),
              (2,'Trauma',True,'review',47),(20,'General',False,'verify',30),
              (0,'General',False,'sending',24)]
        for i,(n,k,red,target,age) in enumerate(specs):
            w['now']=base-age
            d=form(n,k,red,i==5)
            if i==5: d['confidence']='Low'
            if i==6: d.update(routeMode='AIR',target='East',support=True,funding=True)
            c=create(w,d,'INTAKE/seed')
            phase(w,c,target)
            if i==6: w['focus']=c['id']
        w['now']=base
    event(w,None,'SYSTEM/twin','FIXTURE_LOADED','Seed '+str(seed))
    return w

def spawn(w,first=False):
    w['cycle']+=1
    rng=random.Random(w['seed']*10000+w['cycle'])
    # Each new wave is a fresh availability snapshot. Only roll after active transfers end.
    if w['cycle']>1:
        w['resources']=net.directory(w['now'])
        for rid,r in w.get('custom',{}).items():w['resources'][rid]=r.copy()
        for cid,c in list(w['cases'].items()):
            if c['status']=='ESCALATED' or (c['status']=='CLOSED' and len(w['cases'])>10):
                # Independent training waves share no physical assets. Keep exceptions unresolved in the audit.
                if c['status']=='ESCALATED':
                    event(w,c,'SYSTEM/twin','WAVE_EXCEPTION_ARCHIVED','Unresolved at wave boundary / no closure assumed',outcome='ARCHIVED')
                w['archive'].append({k:c.get(k) for k in ('id','node','created','firstCommit','closed','due','status','custody','escalation')})
                del w['cases'][cid]
        w['archive']=w['archive'][-2000:]
    for i,n in enumerate(rng.sample([0,1,2,4,5,7,9,10,11,13,14,15,18,19,20,21,22,24],rng.randint(3,5))):
        k=rng.choice(list(SPECIALTIES))
        d=form(n,k,i==0 or rng.random()<.25)
        d['channel']=rng.choice(['Radio','Phone','Portal'])
        d['funding']=rng.random()<.12
        if i==1:
            d.update(node=0,need='General',raw='Transfer request from Pine Hill to East Province',routeMode='AIR',target='East',support=True)
        c=create(w,d,'INTAKE/auto')
        c['autoFault']=rng.choice(['road','vehicle','hospital','relay','traffic']) if i==0 else rng.choice(['weather','airport',None,None]) if i==1 else rng.choice(['reject','timeout',None,None,None])
        if i==0: w['focus']=c['id']
        if first and i<2: phase(w,c,'plan' if not i else 'review','auto')

def tick(w):
    w['step']+=1
    active=sorted([c for c in w['cases'].values() if c['status'] not in ('CLOSED','ESCALATED')],
                  key=lambda c:(not c['red'],c['created'],c['id']))
    if not active:
        w['now']+=15;spawn(w);return
    travelling=all(c['status']=='IN_TRANSIT' for c in active)
    if travelling:
        times=[c['started']+current(c)['eta']*60 for c in active]
        times.extend(c['scheduled']['at'] for c in active if c.get('scheduled'))
        w['now']+=max(1,min(180,min(times)-w['now']))
    else: w['now']+=6
    for c in active:
        d=dict(checked=True,note='Training actor · fixture reviewed',node=c['node'],need=c['need'],
               minutes=200 if c['routeMode']=='AIR' else 120,air=c['routeMode']=='AIR')
        s=c['status'];p=current(c)
        def act(op,body=None,who='DISPATCH/auto'):
            action(w,c,op,body if body is not None else d,who)
        fault=c.get('autoFault')
        if s=='VERIFYING':act('verify',who='INTAKE/auto')
        elif s=='TRIAGE_REVIEW':act('review',who='CLINICIAN/auto')
        elif s=='PLANNING':
            if c['plans']:act('send',{'idx':0,'step':fault=='timeout'})
            else:act('plan')
        elif s=='REPLAN_REQUIRED':act('plan')
        elif s=='AWAITING_CONFIRMATION':
            if c['committed']:
                monitor(w,c)
                if c['committed']: act('approve')
            elif fault=='reject' and pending(c):
                c['autoFault']=None
                act('reply',dict(request=pending(c)[0]['id'],response='REJECTED'))
            else:
                monitor(w,c)
                if fault=='timeout' and c['pv']>1:
                    c['manualPartner']=False;c['autoFault']=None
        elif s=='APPROVED': act('start')
        elif s=='IN_TRANSIT':
            elapsed=w['now']-c['started']
            ops.drive(w,c)
            if c['status']=='IN_TRANSIT' and elapsed>=p['eta']*60:act('arrive')
        elif s=='HANDOVER':
            if not c['giving']:act('give',who='TRANSPORT/'+net.final_team(p))
            elif not c['receiving']:act('receive',who='HOSPITAL/'+p['h'])
            else:act('close')
    if w['focus'] not in w['cases'] or w['cases'][w['focus']]['status'] in ('ESCALATED','CLOSED'):
        w['focus']=next((c['id'] for c in active if c['status'] not in ('CLOSED','ESCALATED')),w['focus'])

def advance(w,now):
    if w['space']=='desk':
        w['now']=w['origin']+max(0,int(now)-w['wall'])
        for c in w['cases'].values():
            ops.drive(w,c)
            monitor(w,c)
    elif w['playing'] and now-w['lastTick']>=2.6/w['speed']:
        tick(w)
        w['lastTick']=now

