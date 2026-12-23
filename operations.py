"""Versioned resource editor, travel checkpoints and seeded disruption recovery."""
import re
import random
from copy import deepcopy
import planner as base
import network as net
import engine as eng

def resource(w,d,actor):
    n=eng.integer(d.get('node'),0,24)
    rid=d.get('rid')
    eng.guard(isinstance(rid,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{1,54}',rid),'Use a unique ID with 2–55 letters, digits, hyphens or underscores.',400)
    original=w['resources'].get(rid)
    kind=d.get('kind')
    eng.guard(kind in net.KINDS,'Unknown resource type.',400)
    if d['op']=='addResource':
        eng.guard(not any(k.lower()==rid.lower() for k in w['resources']),'Resource ID already in use.')
        eng.guard(len(w['resources'])<250,'Directory has reached 250 entries.')
        rev=1
    else:
        eng.guard(original and original['rev']==d.get('rev'),'Record changed. Open the latest version.')
        eng.guard(kind==original['kind'],'Resource type cannot be changed.')
        eng.guard(not base.usage(w)[rid],'This unit has a live assignment. Record an incident on its case first.')
        rev=original['rev']+1
    status=d.get('status','AVAILABLE')
    eng.guard(status in ('UNKNOWN','AVAILABLE','UNAVAILABLE'),'Invalid operating status.',400)
    reply=d.get('reply','ACCEPTED');night=d.get('night','ACCEPTED')
    eng.guard(all(v in ('ACCEPTED','REJECTED','TIMED_OUT') for v in [reply,night]),'Invalid response mode.',400)
    mask=0 if kind in ('AIRPORT','VOLUNTEER') else eng.integer(d.get('mask'),1,15)
    eng.guard(mask==0 or mask&1,'General capability is required.',400)
    ttl=eng.integer(d.get('ttl',1440),1,10080)
    r=dict(id=rid,kind=kind,name=eng.check_text(d.get('name'),64),cap=eng.integer(d.get('cap'),0,999),
           mask=mask,node=n,delay=eng.integer(d.get('delay',8),1,120),source='Operator fixture',status=status,
           reply=reply,night=night,rev=rev,updated=w['now'],expires=w['now']+ttl*60,
           opens=eng.integer(d.get('opens',0),0,1439),closes=eng.integer(d.get('closes',0),0,1439),
           airClear=d.get('airClear') is True,weather=d.get('weather') is True,helipad=False)
    w['resources'][rid]=r
    eng.event(w,None,actor,'RESOURCE_ADDED' if rev==1 else 'RESOURCE_UPDATED',
              rid+' / '+kind+' / '+base.zone(n)+' Province / v'+str(rev),resource_id=rid)
    return rid

def stage(w,c):
    p=eng.current(c);at=net.position(c,w['now'])
    for i,point in enumerate(c['journey']):
        if i<=c.get('lastPoint',-1) or i>at['index']:continue
        c['lastPoint']=i
        if not i or c['journey'][i-1]['leg']!=point['leg']:
            leg=p['legs'][point['leg']]
            eng.event(w,c,'TRACK/agent','LEG_STARTED',leg['name']+' / '+leg['rid']+' / '+base.NAMES[point['node']])
            if point['leg']==1 and c.get('custody'):
                if c['custody']!=p['t']:
                    eng.event(w,c,'TRANSPORT/'+c['custody'],'RELAY_RELEASED','Crew handoff at '+base.NAMES[point['node']])
                    eng.event(w,c,'TRANSPORT/'+p['t'],'RELAY_RECEIVED','Replacement team at '+base.NAMES[point['node']])
                c['custody']=None
            if point['leg'] in (2,3):
                eng.event(w,c,'AIRPORT/'+p['a' if point['leg']==2 else 'b'],'AIRPORT_TRANSFER',
                          p['legs'][point['leg']-1]['rid']+' to '+leg['rid']+' at '+base.NAMES[point['node']])
    return at

def incident(w,c,fault,actor,automatic=False):
    p=eng.current(c)
    eng.guard(c['status'] in ('IN_TRANSIT','APPROVED','AWAITING_CONFIRMATION','PLANNING') and p,'Select an active route.')
    labels={'road':'Road closure','traffic':'Traffic jam','vehicle':'Vehicle breakdown','hospital':'Intake suspended',
            'expiry':'Capacity expired','blackout':'All partners unavailable','decline':'Route declined',
            'weather':'Flight suspended','airport':'Arrival airport closed','relay':'Crew change requested'}
    eng.guard(fault in labels,'Unknown disruption.',400)
    eng.guard(fault not in ('weather','airport') or 'a' in p,'An air route is required.')
    live=c['status']=='IN_TRANSIT'
    pos=stage(w,c) if live else None
    if pos and pos['mode']=='AIR' and pos['next'] and pos['next']['mode']=='AIR':
        eng.guard(fault in ('weather','airport','blackout','hospital'),'No ground event can be injected in flight.')
        if fault in ('weather','airport','blackout'):
            eng.event(w,c,actor,'IN_FLIGHT_EXCEPTION',labels[fault]+' / flight crew retains control')
            c['custody']=p['f'];c['flightHold']=True
            eng.escalate(w,c,'In-flight disruption. Defer diversion to the flight supervisor. No simulated landing assumed.')
            return
        eng.guard(False,'Wait for confirmed touchdown before changing the receiving team.')
    if pos and pos['leg']>=1:
        if pos['leg']>=3:
            eng.guard(fault not in ('airport','weather'),'Flight already completed. Select a road incident.')
        c['checkpoint']=pos['node']
        c['onboard']=pos['team']
        c['custody']=pos['team']
        if 'a' in p and (pos['leg']>=3 or (pos['leg']==2 and pos['node']==w['resources'][p['b']]['node'])):
            c['routeMode']='ROAD'
    # Before pickup the patient remains at the last confirmed location, never at the vehicle depot.
    n=net.loc(c);detail=base.NAMES[n]
    if fault in ('road','traffic'):
        index=pos['index'] if pos else 0
        points=(c.get('journey') if live else net.milestones(c,p))[index:]
        edge=next(((a['node'],b['node']) for a,b in zip(points,points[1:]) if a['mode']==b['mode']=='ROAD' and a['node']!=b['node']),None)
        eng.guard(edge,'No remaining road segment. Record arrival or another incident.')
        c['closedRoads'].append(sorted(edge))
        detail+=' / avoid '+base.NAMES[edge[0]]+' to '+base.NAMES[edge[1]]
    elif fault=='blackout':c['blocked']=list(w['resources'])
    else:
        rid=p['h'] if fault in ('hospital','expiry') else p['f'] if fault=='weather' else p['b'] if fault=='airport' else p['u'] if pos and c['routeMode']=='ROAD' and 'u' in p else p['t']
        detail+=' / '+rid
        if fault=='vehicle':
            vehicle=w['resources'][rid]
            vehicle.update(status='UNAVAILABLE',rev=vehicle['rev']+1,updated=w['now'])
            eng.event(w,c,actor,'RESOURCE_SUSPENDED',rid+' / breakdown recorded',resource_id=rid)
        if fault=='expiry':
            w['resources'][rid]['expires']=w['now'];w['resources'][rid]['rev']+=1
        if rid not in c['blocked']:c['blocked'].append(rid)
    why=labels[fault]+' at '+detail
    c.setdefault('disruptions',[]).append(dict(at=w['now'],fault=fault,why=why,checkpoint=n,pv=c['pv'],progress=pos))
    eng.event(w,c,actor,'JOURNEY_INCIDENT',why)
    eng.invalidate(w,c,why)
    c['standby']=None
    if w['mode']=='NORMAL':
        eng.build(w,c,'RISK/agent')
        if automatic and c['plans']:
            c['manualPartner']=False
            eng.launch(w,c,0)

def schedule(w,c):
    p=eng.current(c)
    c['journey']=net.milestones(c,p);c['lastPoint']=-1
    stage(w,c)
    c['scheduled']=None
    if not (w['space']=='auto' or w.get('randomEvents')) or c.get('disruptions'):return
    rng=random.Random(w['seed']*100000+c['created']+sum((i+1)*ord(x) for i,x in enumerate(c['id'])))
    fault=c.get('autoFault')
    if fault not in ('traffic','vehicle','hospital','road','relay','weather','airport'):
        if rng.random()>.46:return
        fault=rng.choice(['traffic','vehicle','road','hospital','relay']+(['weather','airport'] if 'a' in p else []))
    points=c['journey']
    choices=[x for i,x in enumerate(points[:-1]) if x['leg']==1 and points[i+1]['node']!=x['node'] and points[i+1]['mode']=='ROAD']
    if not choices:
        choices=[points[0]]
        if fault in ('road','traffic'):fault='vehicle'
    point=rng.choice(choices[1:] or choices)
    c['scheduled']=dict(at=c['started']+point['s']+1,fault=fault)
def drive(w,c):
    if c['status']!='IN_TRANSIT':return
    task=c.get('scheduled')
    if task and w['now']>=task['at']:
        # Sample at the scheduled instant even when a renderer skips a frame.
        end=w['now'];w['now']=task['at']
        c['scheduled']=None;c['autoFault']=None
        try:incident(w,c,task['fault'],'ROAD/twin',True)
        finally:w['now']=end
        return
    stage(w,c)
def validate_route(d):
    kind=d.get('routeMode','ROAD');target=d.get('target','ANY')
    eng.guard(kind in ('ROAD','AIR') and target in ['ANY']+base.ZONES,'Unknown route preference.',400)
    eng.guard(target=='ANY' or d.get('node') is None or base.zone(d['node'])!=target,'Choose a different destination province.',400)
    return dict(routeMode=kind,target=target,support=d.get('support') is True)

