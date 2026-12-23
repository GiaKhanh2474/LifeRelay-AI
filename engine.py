"""LifeRelay digital twin. The only adapters are simulated actors in this process."""
import csv
import io
import hashlib
import json
import re
import random
from datetime import datetime
from copy import deepcopy
import network as net
import operations as ops
from planner import (RULE,BASE,NAMES,SPECIALTIES,resources,extract,suspect,
                     usage,exclusion,stamp,zone)
from network import solve,eligible

class Denied(Exception):
    def __init__(self,msg,code=409):
        super().__init__(msg)
        self.code=code

def guard(ok,msg,code=409):
    if not ok: raise Denied(msg,code)
def check_text(v,limit=140):
    guard(isinstance(v,str) and 1<=len(v.strip())<=limit and '\0' not in v,'Enter a valid note.',400)
    return v.strip()
def integer(v,lo,hi):
    guard(type(v)==int and lo<=v<=hi,f'Expected an integer from {lo} to {hi}.',400)
    return v
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def event(w,c,actor,action,note='',to=None,outcome='SUCCESS',**meta):
    old=c['status'] if c else None
    if c and outcome=='SUCCESS':
        c['v']+=1
        c['updated']=w['now']
        if to: c['status']=to
    w['_events'].append(dict(case_id=c['id'] if c else None,actor_id=actor,role=actor.split('/')[0],
        action=action,note=note,at=w['now'],timestamp_utc=stamp(w['now']),outcome=outcome,
        from_status=old,to_status=c['status'] if c else None,mode=w['mode'],case_version=c['v'] if c else None,
        plan_version=c['pv'] if c else None,rule_version=RULE,simulation=True,**meta))

def create(w,d,actor='INTAKE/01',cid=None):
    node=d.get('node')
    if node is not None: integer(node,0,24)
    need=d.get('need')
    guard(need is None or need in SPECIALTIES,'Unknown capability.',400)
    raw=d.get('raw','')
    guard(isinstance(raw,str) and len(raw)<=1000 and '\0' not in raw,'Invalid fixture note.',400)
    guard(d.get('channel','Phone') in ('Phone','Radio','Portal','CSV_SIM','MANUAL_SIM'),'Invalid channel.',400)
    w['serial']+=1
    cid=cid or 'LR-'+str(w['serial'])
    guard(cid not in w['cases'],'Duplicate case.')
    flags=[]
    cfg=w['mode']=='NORMAL'
    attack=suspect(raw)
    analysis=None
    if cfg and not attack:
        try:
            analysis=extract(raw)
        except Exception:
            # This optional classifier must never prevent a new source record.
            w['mode']='MANUAL_MODE'
            flags.append('Intent model unavailable')
            event(w,None,'SYSTEM/desk','MANUAL_ENABLED','Intent model unavailable. Review the source manually.')
    if attack: flags.append('Untrusted instructions isolated')
    if d.get('conflict') or (analysis and any(x!=node for x in analysis['locations'])): flags.append('Conflicting source')
    if node is None: flags.append('Location missing')
    if not raw.strip(): flags.append('Source note missing')
    if not need: flags.append('Capability unknown')
    red=d.get('red') is True
    if red: flags.insert(0,'R01 · Review required')
    if d.get('confidence','Unknown') not in ('Low','High','Unknown'): raise Denied('Invalid confidence.',400)
    if d.get('confidence')=='Low': flags.append('Low source confidence')
    c=dict(id=cid,v=0,pv=0,status='NEW',created=w['now'],updated=w['now'],node=node,need=need,
           raw=raw,sourceNode=node,sourceNeed=need,sourceTime=d.get('sourceTime'),analysis=analysis,
           channel=d.get('channel','Phone'),confidence=d.get('confidence','Unknown'),red=red,flags=flags,
           funding=d.get('funding') is True,rule=RULE,verified=None,reviewed=None,due=None,air=False,
           blocked=[],closedRoads=[],plans=[],check={},selected=0,history=[],holds={},requests=[],
           committed=None,firstCommit=None,approval=None,started=None,giving=None,receiving=None,
           closed=None,incident=None,escalation=None,rounds=0,reason=None,hedge=False)
    c.update(ops.validate_route(d))
    w['cases'][cid]=c
    event(w,c,actor,'CASE_CREATED',c['channel']+' · Original preserved','VERIFYING',input_ref='fixture/'+cid)
    if analysis: event(w,c,'INTAKE/agent','INTENT_PROPOSED',analysis['intent']+' · Suggestion only')
    if attack: event(w,c,'RULE/01','UNTRUSTED_INPUT','Free text isolated from tools')
    if red: event(w,c,'RULE/01','REVIEW_REQUIRED','R01 · Increased alert. Review required.')
    if flags: event(w,c,'RULE/01','VERIFY_FIELDS',', '.join(flags))
    if c['funding']: event(w,c,'FUNDING/agent','FUNDING_REVIEW','Finance queue notified in simulation. Priority unchanged.')
    return c

def current(c):
    return c['plans'][c['selected']] if c['plans'] else None
def pending(c):
    return [r for r in c['requests'] if r['state']=='PENDING']
def release(w,c,why):
    for r in pending(c):
        r['state']='CANCELLED'
        event(w,c,'COMMS/agent','CANCEL_HOLD',r['rid']+' · '+why,request_id=r['id'])
    for h in c['holds'].values():
        event(w,c,'COMMS/agent','HOLD_RELEASED',h['rid']+' · '+why,request_id=h['request'])
    c['holds']={}; c['committed']=None
def invalidate(w,c,why):
    if current(c):
        c['history'].append(dict(plan=current(c),pv=c['pv'],approval=c['approval'],cause=why,
                                 committed=c['committed'],at=w['now'],holds=deepcopy(c['holds'])))
    if c['approval']: event(w,c,'RISK/agent','APPROVAL_INVALIDATED',why)
    release(w,c,why)
    c.update(approval=None,started=None,plans=[],selected=0,incident=why)
    event(w,c,'RISK/agent','REPLAN_REQUIRED',why,'REPLAN_REQUIRED')

def escalate(w,c,why,actor='RULE/01'):
    if current(c): invalidate(w,c,why)
    c['escalation']=dict(reason=why,owner='Duty supervisor',at=w['now'])
    event(w,c,actor,'ESCALATED',why+' · Duty supervisor','ESCALATED')

def build(w,c,actor,standby=None):
    guard(c['reviewed'] and c['verified'] and c['rule']==RULE,'Clinical review required.')
    plans,check=solve(w,c)
    c['pv']+=1
    if standby and not eligible(w,c,standby):
        plans=([standby]+[p for p in plans if p!=standby])[:3]
        check['standby']=True
    c.update(plans=plans,check=check,selected=0,hedge=False,rounds=0,escalation=None)
    if not plans:
        escalate(w,c,'No feasible combination. Review constraints and availability.')
        return
    event(w,c,actor,'PLAN_PROPOSED',f"v{c['pv']} · {check['feasible']} feasible combinations",'PLANNING')

def guard_plan(w,c):
    p=current(c)
    if not p: return 'PLAN_MISSING'
    for g,h in c['holds'].items():
        if h['lease']<=w['now']: return 'LEASE_EXPIRED'
        if g in ('a','b') and not any(x['id']==h['request'] and x['pv']==c['pv'] and x['rid']==p[g] and x['state']=='ACCEPTED' and x.get('clearance') and x['night']==p['slots'][g]['night'] for x in c['requests']):return 'AIRPORT_CLEARANCE_REQUIRED'
        if h['rid']!=p[g] or h['pv']!=c['pv']: return 'INVALID_HOLD'
    return eligible(w,c,p)
def request(w,c,g,idx):
    p=c['plans'][idx]
    guard(not eligible(w,c,p),'Candidate no longer available.')
    now=w['now']; rid=p[g]; res=w['resources'][rid]
    timeout=net.TIMEOUT[res['kind']]
    slot=p['slots'].get(g)
    night=bool(slot and slot['night'])
    task=('After-hours clearance' if night else 'Slot clearance') if slot else net.GROUP[g]
    response=res.get('night' if night else 'reply','ACCEPTED')
    req=dict(id=f"{c['id']}.{c['pv']}.{len(c['requests'])+1}",pv=c['pv'],group=g,
             idx=idx,rid=rid,at=now,deadline=now+timeout,state='PENDING',due=now+res['delay'],
             task=task,night=night,response=response,slot=now+slot['offset'] if slot else None)
    c['requests'].append(req)
    event(w,c,'COMMS/agent','HANDSHAKE_REQUESTED',rid+' / '+task+' / '+str(timeout)+'s',request_id=req['id'],resource_id=rid,direction='SEND',task=task,night=night,group=g)
def launch(w,c,idx,hedge=False):
    integer(idx,0,len(c['plans'])-1)
    c['selected']=idx
    if guard_plan(w,c):
        invalidate(w,c,'Candidate changed. Recheck capacity or deadline.')
        return
    c['rounds']+=1
    c['hedge']=hedge and len(net.groups(current(c)))==2
    event(w,c,'COMMS/agent','CONFIRMATION_STARTED',str(len(net.groups(current(c))))+' partner requests','AWAITING_CONFIRMATION')
    for g in net.groups(current(c)):request(w,c,g,idx)
def hedge_second(w,c):
    reqs=[r for r in pending(c) if r['group']=='t']
    if not c['hedge'] or len(reqs)!=1 or w['now']-reqs[0]['at']<8: return
    if len([r for r in c['requests'] if r['pv']==c['pv'] and r['group']=='t'])>=2: return
    p=current(c)
    for i,alt in enumerate(c['plans']):
        if alt['h']==p['h'] and alt['t']!=p['t'] and not eligible(w,c,alt):
            request(w,c,'t',i);return

def retry(w,c,reason):
    # A different pair always gets a new version and fresh consent from both groups.
    backups=[p for p in c['plans'] if p!=current(c) and not eligible(w,c,p)]
    rounds=c['rounds']
    invalidate(w,c,reason)
    if rounds>=3:
        escalate(w,c,'Confirmation limit reached. Supervisor review required.'); return
    build(w,c,'PLANNER/agent',next(iter(backups),None))
    c['rounds']=rounds
    if c['plans']: launch(w,c,0)
def respond(w,c,rid,state,actor='PARTNER/twin'):
    r=next((r for r in c['requests'] if r['id']==rid),None)
    guard(r and r['state']=='PENDING' and r['pv']==c['pv'] and c['status']=='AWAITING_CONFIRMATION',
          'Late or duplicate response. No new hold.')
    guard(state in ('ACCEPTED','REJECTED','TIMED_OUT'),'Invalid response.',400)
    if w['now']>=r['deadline']: state='TIMED_OUT'
    g=r['group']; res=r['rid']; p=c['plans'][r['idx']]
    if state=='ACCEPTED' and eligible(w,c,p): state='REJECTED'
    r.update(state=state,answered=w['now'])
    if state=='ACCEPTED' and r['group'] in ('a','b'):
        r['clearance']=('NIGHT-' if r['night'] else 'SLOT-')+res+'-'+r['id']
    event(w,c,actor,'HANDSHAKE_'+state,res+' / '+r['task']+' / '+state.replace('_',' ').lower(),
          request_id=rid,resource_id=res,direction='TIMEOUT' if state=='TIMED_OUT' else 'RECEIVE',
          group=g,task=r['task'],night=r['night'],clearance=r.get('clearance'))
    if state!='ACCEPTED':
        c['blocked'].append(res)
        if not any(x['group']==g for x in pending(c)): retry(w,c,res+' · '+state)
        return
    if g=='t': c['selected']=r['idx']
    for other in pending(c):
        if other['group']==g:
            other['state']='CANCELLED'
            event(w,c,'COMMS/agent','CANCEL_HOLD',other['rid']+' · Winner selected',request_id=other['id'])
    lease=w['now']+300
    c['holds'][g]=dict(rid=res,lease=lease,pv=c['pv'],request=rid)
    event(w,c,'COMMS/agent','HOLD_CREATED',res+' · 5 min lease',request_id=rid,lease_expires_at=stamp(lease))
    if set(c['holds'])==set(net.groups(current(c))):
        err=guard_plan(w,c)
        if err: invalidate(w,c,err);return
        c['committed']=w['now']
        if c['firstCommit'] is None: c['firstCommit']=w['now']
        event(w,c,'COMMS/agent','COMMITTED_SIM','All partners confirmed / Approval needed')
def monitor(w,c):
    if c['status'] not in ('AWAITING_CONFIRMATION','APPROVED'): return
    if any(h['lease']<=w['now'] for h in c['holds'].values()):
        invalidate(w,c,'LEASE_EXPIRED');return
    if c['committed']:
        issue=guard_plan(w,c)
        if issue: invalidate(w,c,issue)
        return
    hedge_second(w,c)
    for r in pending(c):
        if r['state']!='PENDING': continue
        if w['now']>=r['deadline']: respond(w,c,r['id'],'TIMED_OUT')
        elif w['now']>=r['due'] and not c.get('manualPartner'):
            if r['response']!='TIMED_OUT':respond(w,c,r['id'],r['response'],'PARTNER/'+r['rid'])

RIGHTS={'advance':'DISPATCH','decision':'DISPATCH INTAKE CLINICIAN','addResource':'DISPATCH','editResource':'DISPATCH','randomEvents':'DISPATCH','create':'INTAKE','verify':'INTAKE','review':'CLINICIAN','downgrade':'CLINICIAN',
        'plan':'DISPATCH','send':'DISPATCH','reply':'DISPATCH','approve':'DISPATCH','start':'DISPATCH',
        'incident':'DISPATCH','arrive':'DISPATCH','give':'TRANSPORT','receive':'HOSPITAL','close':'DISPATCH',
        'escalate':'INTAKE CLINICIAN DISPATCH','reopen':'DISPATCH','mode':'INTAKE DISPATCH','import':'INTAKE DISPATCH',
        'reset':'DISPATCH','control':'DISPATCH','profile':'DISPATCH'}
def authorize(role,op):
    guard(op in RIGHTS and role in RIGHTS[op].split(),'Access denied for this role.',403)

def action(w,c,op,d,actor):
    role=actor.split('/')[0];authorize(role,op)
    status=c['status']; now=w['now']
    guard(status!='CLOSED','This case is closed.')
    if op=='downgrade': raise Denied('R04 locked. No approved exclusion checklist.',403)
    if op=='decision':
        eng_role={'VERIFYING':'INTAKE','TRIAGE_REVIEW':'CLINICIAN','AWAITING_CONFIRMATION':'DISPATCH'}.get(status)
        guard(role==eng_role,'Decision outside this review role.',403)
        guard(type(d.get('yes')) is bool,'Select Confirm or Decline.',400)
        if status=='AWAITING_CONFIRMATION':guard(c['committed'],'Wait for all replies.')
        if not d['yes']:
            event(w,c,actor,'MANUAL_DECLINED','Operator declined '+status)
            escalate(w,c,'Decision declined. Supervisor follow-up required.',actor)
            return
        note=dict(checked=True,note='Confirmed in training console: '+status)
        if status=='VERIFYING':
            node=d.get('node',c['node']);need=d.get('need',c['need'])
            guard(node is not None and need in SPECIALTIES,'Complete the two source fields first.')
            guard(c['target']=='ANY' or zone(node)!=c['target'],'Destination must be in a different province.')
            action(w,c,'verify',dict(note,node=node,need=need),actor)
        elif status=='TRIAGE_REVIEW':
            action(w,c,'review',dict(note,minutes=d.get('minutes',180 if c['routeMode']=='AIR' else 100),air=c['routeMode']=='AIR'),actor)
            if c['plans'] and w['mode']=='NORMAL':launch(w,c,0)
        else:action(w,c,'approve',note,actor)
    elif op=='verify':
        guard(status=='VERIFYING','Verification is not open.')
        n=integer(d.get('node'),0,24)
        guard(d.get('need') in SPECIALTIES and d.get('checked') is True,'Confirm the source, location and required service.')
        evidence=check_text(d.get('note'))
        guard(c.get('target','ANY')=='ANY' or zone(n)!=c['target'],'Choose a different receiving province.')
        guard(not c.get('custody') or n==c['node'],'Original location is locked while a team retains custody.')
        c.update(node=n,need=d['need'],verified=dict(actor=actor,note=evidence,at=now))
        event(w,c,actor,'FIELD_VERIFIED',NAMES[n]+' · '+c['need'],'TRIAGE_REVIEW')
    elif op=='review':
        guard(status=='TRIAGE_REVIEW' and c['verified'] and d.get('checked') is True,'Review all alerts first.')
        mins=integer(d.get('minutes'),1,360)
        c.update(reviewed=dict(actor=actor,note=check_text(d.get('note')),at=now),
            due=now+60*mins,air=d.get('air') is True)
        event(w,c,actor,'RULE_REVIEWED',f'{mins} min window · Alert retained','PLANNING')
        if w['mode']=='NORMAL': build(w,c,'PLANNER/agent')
    elif op=='plan':
        guard(status in ('PLANNING','REPLAN_REQUIRED'),'Planning is locked.')
        old=c.get('standby')
        if c['plans']:
            prior=c.get('incident')
            invalidate(w,c,'Dispatcher requested a new comparison')
            c['incident']=prior
        build(w,c,actor,old);c['standby']=None
    elif op=='send':
        guard(status=='PLANNING' and c['plans'] and not c['holds'],'A verified current plan is required.')
        c['manualPartner']=d.get('step') is True
        c['rounds']=0
        launch(w,c,d.get('idx'),d.get('hedge') is True)
    elif op=='reply':
        guard(status=='AWAITING_CONFIRMATION','No confirmation pending.')
        respond(w,c,d.get('request'),d.get('response'),'PARTNER/injected')
    elif op=='approve':
        guard(status=='AWAITING_CONFIRMATION' and c['committed'] and set(c['holds'])==set(net.groups(current(c))),'All assigned parties must confirm.')
        guard(d.get('checked') is True,'Review the plan and any changes.')
        err=guard_plan(w,c)
        if err: invalidate(w,c,err);return
        c['approval']=dict(actor=actor,at=now,pv=c['pv'],reason=check_text(d.get('note')),rule=RULE,plan=digest(current(c)))
        event(w,c,actor,'APPROVAL_GRANTED',f"Plan v{c['pv']} · All holds validated",'APPROVED')
    elif op=='start':
        guard(status=='APPROVED' and c['approval'] and c['approval']['pv']==c['pv'] and set(c['holds'])==set(net.groups(current(c))),
              'Active approval required.')
        err=guard_plan(w,c)
        if err: invalidate(w,c,err);return
        guard(c['approval']['plan']==digest(current(c)),'Approval does not match route.')
        c['started']=now
        event(w,c,actor,'TRANSFER_STARTED',current(c)['t']+' assigned','IN_TRANSIT')
        if 'vol' in current(c):
            event(w,c,'VOLUNTEER/'+current(c)['vol'],'LOGISTICS_ASSIGNED','Non-clinical support at '+NAMES[net.loc(c)])
        ops.schedule(w,c)
    elif op=='incident':
        ops.incident(w,c,d.get('fault'),actor,d.get('autoSend') is True)
    elif op=='arrive':
        guard(status=='IN_TRANSIT','Transfer not active.')
        ops.stage(w,c)
        guard(not c.get('scheduled'),'A random event is pending. Advance the clock first.')
        guard(c.get('lastPoint',-1)>=len(c['journey'])-1 or (not d.get('advance') and 'a' not in current(c) and not c.get('custody')),'Arrival checkpoint not reached.')
        if c.get('lastPoint',-1)<len(c['journey'])-1:
            event(w,c,actor,'ARRIVAL_OVERRIDE','Operator recorded an early simulated arrival')
        if c.get('custody') and c.get('custody')!=current(c)['t']:
            guard(False,'Wait for the replacement crew to reach the transfer point.')
        c['custody']=None
        c['arrival']=now
        event(w,c,actor,'ARRIVED','Simulated arrival logged','HANDOVER')
    elif op in ('give','receive'):
        guard(status=='HANDOVER','Handover has not begun.')
        side='giving' if op=='give' else 'receiving'
        guard(not c[side],'Already confirmed.')
        guard(actor.split('/')[1]==(net.final_team(current(c)) if op=='give' else current(c)['h']),'Partner outside this assignment.',403)
        c[side]=dict(actor=actor,at=now,pv=c['pv'])
        event(w,c,actor,'HANDOVER_'+side.upper(),'Confirmed by assigned partner')
    elif op=='close':
        guard(status=='HANDOVER' and c['giving'] and c['receiving'] and
              c['giving']['actor']!=c['receiving']['actor'] and
              c['giving']['pv']==c['pv']==c['receiving']['pv'],'Both independent confirmations required.')
        c['outcome']=check_text(d.get('note'));c['closed']=now
        release(w,c,'Handover complete')
        event(w,c,actor,'CASE_CLOSED','Two-sided handover complete','CLOSED')
    elif op=='escalate':
        guard(status not in ('HANDOVER','ESCALATED'),'Use the handover or review workflow.')
        reasons=['Missing information','Safety review','Partner unavailable','Operational exception']
        guard(d.get('reason') in reasons,'Choose an escalation reason.',400)
        if status=='IN_TRANSIT':
            pos=ops.stage(w,c)
            if pos['leg']>=1:
                c['custody']=c['onboard']=pos['team'];c['checkpoint']=pos['node']
                if pos['mode']=='AIR' and pos['next'] and pos['next']['mode']=='AIR':c['flightHold']=True
                elif pos['leg']>=2:c['routeMode']='ROAD'
        escalate(w,c,d['reason'],actor)
    elif op=='reopen':
        guard(status=='ESCALATED','Case is not escalated.')
        guard(not c.get('flightHold'),'Flight supervisor required. This exercise cannot resolve in-flight diversions.')
        c.update(escalation=None,blocked=[] if not c.get('custody') else c['blocked'],verified=None,reviewed=None,due=None,standby=None)
        event(w,c,actor,'SUPERVISOR_REVIEW','New verification required','VERIFYING')
    else: raise Denied('Unsupported action.',400)

CASE_FIELDS='schema_version,case_id,source,raw_ref,created_at,location_node_id,simulation'.split(',')
RES_FIELDS='schema_version,resource_id,kind,status,location_node_id,capacity_units,updated_at,expires_at,simulation'.split(',')
def csv_batch(w,d,actor):
    kind=d.get('kind')
    guard(kind in ('case','resource'),'Unknown CSV kind.',400)
    guard(actor.split('/')[0]==('INTAKE' if kind=='case' else 'DISPATCH'),'Wrong import role.',403)
    text=d.get('text')
    guard(isinstance(text,str) and len(text.encode())<=1048576,'Use UTF-8 up to 1 MiB.',400)
    batch=d.get('batch')
    guard(isinstance(batch,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',batch),'Invalid batch ID.',400)
    sha=digest([kind,text])
    if batch in w['batches']:
        guard(w['batches'][batch]['sha']==sha,'Batch ID reused with different data.')
        return w['batches'][batch]
    try: table=list(csv.reader(io.StringIO(text.lstrip('\ufeff'),newline=''),strict=True))
    except csv.Error: raise Denied('Malformed CSV quoting.',400)
    fields=CASE_FIELDS if kind=='case' else RES_FIELDS
    guard(table and sorted(table[0])==sorted(fields),'Header mismatch. Use the exact D12 template.',400)
    guard(len(table)<=1001,'Maximum 1,000 rows per batch.',400)
    err=[]; ids=[]
    def parse(s):
        if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z',s):raise ValueError('Bad UTC date')
        return int(datetime.fromisoformat(s).timestamp())
    for line,row in enumerate(table[1:],2):
        try:
            guard(len(row)==len(fields),'Wrong column count')
            q=dict(zip(table[0],row))
            guard(q['simulation']=='true' and q['schema_version']=='1.0','Require simulation=true and schema 1.0')
            i=q[kind+'_id']
            guard(re.fullmatch(r'sim-[a-zA-Z0-9_-]{1,50}',i),'Invalid simulation ID')
            guard(i not in w[kind+'s'],'Duplicate ID')
            n=q['location_node_id']
            if n:
                guard(re.fullmatch(r'sim-node-\d\d',n),'Unknown node')
                n=integer(int(n[-2:]),0,24)
            else:n=None
            if kind=='case':
                parse(q['created_at'])
                guard(q['source'] in ('MANUAL_SIM','CSV_SIM') and re.fullmatch(r'fixture://[A-Za-z0-9_./-]{1,128}',q['raw_ref']),'Require fixture reference and source')
                create(w,dict(raw=q['raw_ref'],node=n,channel=q['source'],sourceTime=q['created_at']),actor,i)
            else:
                guard(len(w['resources'])<250,'Directory limit of 250 resources')
                a,b=parse(q['updated_at']),parse(q['expires_at'])
                guard(a<b,'Expiry must follow update')
                guard(q['kind'] in ('AMBULANCE','HOSPITAL') and n is not None,'Check type or node')
                guard(q['status'] in ('AVAILABLE','UNAVAILABLE','UNKNOWN'),'Invalid status')
                guard(re.fullmatch(r'\d{1,4}',q['capacity_units']),'Invalid capacity')
                # D12 contains no specialty, team or credential evidence. Never infer it.
                w['resources'][i]=dict(id=i,kind=q['kind'],node=n,name=i,mask=0,status=q['status'],
                   cap=int(q['capacity_units']),updated=a,expires=b,source='CSV '+batch,rev=1,delay=12,airClear=False,helipad=False)
            ids.append(i)
        except (Denied,ValueError,OverflowError,OSError) as exc:
            err.append({'line':line,'error':str(exc) if isinstance(exc,Denied) else 'Invalid UTC timestamp'})
    result=dict(batch=batch,sha=sha,ids=ids,errors=err,rows=len(table)-1,
                status='IMPORTED' if ids else 'NO_VALID_ROWS' if len(table)>1 else 'EMPTY_FILE')
    w['batches'][batch]=result
    event(w,None,actor,'IMPORT_COMPLETED',f"{kind} · {len(ids)} accepted · {len(err)} quarantined")
    return result

