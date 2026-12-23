"""Atomic state, request ledger and append-only events. A single local training node."""
import json
import secrets
import sqlite3
import time
from contextlib import closing
from engine import (Denied,guard,digest,event,authorize,create,action,csv_batch,usage,
                    integer,current,eligible,exclusion,RULE,NAMES,zone,stamp,guard_plan,SPECIALTIES)
from twin import make,advance,tick
import network as net
import operations as ops

def dump(obj): return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)

class Store:
    def __init__(self,path,clock=time.time):
        self.path=path;self.clock=clock
        with closing(self.connect()) as db:
            db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS world(space TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,
                space TEXT NOT NULL, epoch TEXT NOT NULL, cid TEXT, data TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS bycase ON events(space,epoch,cid,seq);
            CREATE TRIGGER IF NOT EXISTS protect_update BEFORE UPDATE ON events BEGIN
                SELECT RAISE(ABORT,'Append-only events'); END;
            CREATE TRIGGER IF NOT EXISTS protect_delete BEFORE DELETE ON events BEGIN
                SELECT RAISE(ABORT,'Append-only events'); END;
            CREATE TABLE IF NOT EXISTS commands(space TEXT,epoch TEXT,actor TEXT,op TEXT,k TEXT,digest TEXT,result TEXT,
               PRIMARY KEY(space,epoch,actor,op,k));
            """)
            for space in ('desk','auto'):
                if not db.execute('SELECT 1 FROM world WHERE space=?',(space,)).fetchone():
                    with db:
                        w=self.fresh(space,42 if space=='desk' else secrets.randbelow(99999)+1)
                        self.save(db,w)
    def connect(self):
        db=sqlite3.connect(self.path,timeout=12)
        db.execute('PRAGMA synchronous=FULL')
        return db
    def fresh(self,space,seed):
        w=make(space,seed)
        w['epoch']=secrets.token_hex(8)
        w['wall']=int(self.clock());w['lastTick']=self.clock()
        return w
    def save(self,db,w,key=None,payload=None):
        epoch=w['epoch'];space=w['space']
        batch=w.pop('_events',[])
        if batch or payload: w['revision']+=1
        for e in batch:
            e.update(schema_version=1,epoch=epoch,correlation_id=epoch+'/'+(e['case_id'] or 'system'),
                     event_id=secrets.token_hex(12),idempotency_key_hash=digest(key) if key else None,
                     payload_digest=payload,recorded_utc=stamp(self.clock()),source=space)
            db.execute('INSERT INTO events(space,epoch,cid,data) VALUES(?,?,?,?)',
                       (space,epoch,e['case_id'],dump(e)))
        db.execute('INSERT OR REPLACE INTO world VALUES(?,?)',(space,dump(w)))
        w['_events']=[]
    def enter(self,db,space,advance_clock=True):
        guard(space in ('desk','auto'),'Unknown world.',404)
        db.execute('BEGIN IMMEDIATE')
        w=json.loads(db.execute('SELECT data FROM world WHERE space=?',(space,)).fetchone()[0])
        w['_events']=[]
        old=w['step']
        if advance_clock:advance(w,self.clock())
        if old!=w['step'] and not w['_events']:
            # Send movement and clock updates even on a travel-only step.
            w['revision']+=1
        if w['_events'] or old!=w['step']:
            self.save(db,w)
        return w

    def events(self,db,w,cid=None,limit=None):
        sql='SELECT seq,data FROM events WHERE space=? AND epoch=?'
        args=[w['space'],w['epoch']]
        if cid:
            sql+=' AND cid=?';args.append(cid)
        sql+=' ORDER BY seq DESC'
        if limit:sql+=' LIMIT ?';args.append(limit)
        return [dict(json.loads(data),seq=seq) for seq,data in db.execute(sql,args)]
    def signals(self,db,w):
        # The command panel retains its own window even during a large CSV import.
        return [dict(json.loads(data),seq=seq) for seq,data in db.execute(
            "SELECT seq,data FROM events WHERE space=? AND epoch=? AND instr(data, '\"direction\":')>0 ORDER BY seq DESC LIMIT 80",
            (w['space'],w['epoch']))]
    def read(self,space,actor,scope=None,cid=None,export=None):
        role=actor.split('/')[0]
        with closing(self.connect()) as db,db:
            w=self.enter(db,space)
            if role not in ('INTAKE','DISPATCH','CLINICIAN','AUDITOR') or (export and role not in ('DISPATCH','AUDITOR')):
                event(w,None,actor,'ACCESS_DENIED','READ_OR_EXPORT',outcome='REJECTED')
                self.save(db,w);db.commit()
                raise Denied('Restricted to authorized staff.',403)
            if export:
                guard(not cid or cid in w['cases'],'Unknown case.',404)
                event(w,w['cases'].get(cid),actor,'AUDIT_EXPORT',export,outcome='EXPORTED')
                self.save(db,w)
                return dict(events=self.events(db,w,cid),case=w['cases'][cid] if cid and role=='DISPATCH' else None,
                            simulation=True,epoch=w['epoch'],seed=w['seed'],rule=RULE,asof=stamp(w['now']))
            used=usage(w)
            for r in w['resources'].values():
                r['used']=used[r['id']]
            cases=sorted(w['cases'].values(),key=lambda c:(c['status']=='CLOSED',not c['red'],c['created'],c['id']))
            focus=cid if cid in w['cases'] else w['focus']
            if not focus and cases:focus=cases[0]['id']
            selected=w['cases'].get(focus)
            summaries=[]
            for c in cases:
                brief={k:c.get(k) for k in ('id','node','need','red','created','updated','status','due','v','pv','firstCommit','closed','funding','incident','started')}
                p=current(c)
                brief.update(routeMode=c['routeMode'],target=c['target'],flags=c['flags'],support=c['support'],checkpoint=net.loc(c),
                             source=c['raw'][:250] if role!='AUDITOR' else None,
                             committed=bool(c['committed']),zone=zone(c['node']),dest=p['facility'] if p else None,
                             eta=p['eta'] if p else None,cost=p['cost'] if p else None,replans=len(c['history']),
                             approved=bool(c['approval']),recovered=bool(c['history'] and c['approval']))
                if c['status']=='IN_TRANSIT' and p:
                    brief['movement']=net.position(c,w['now'])
                summaries.append(brief)
            if selected:
                if selected['status']=='IN_TRANSIT':selected['position']=net.position(selected,w['now'])
                if selected['status']=='VERIFYING' and w['mode']=='NORMAL':
                    selected['shadow']=sum(1 for r in w['resources'].values()
                        if r['status']=='AVAILABLE' and r['updated']<=w['now']<r['expires'] and used[r['id']]<r['cap'])
                if selected['status'] in ('PLANNING','AWAITING_CONFIRMATION','APPROVED'):
                    selected['issues']=[eligible(w,selected,p) for p in selected['plans']]
                if role=='AUDITOR':
                    for k in ('raw','analysis','verified','reviewed','outcome','approval'):selected.pop(k,None)
                    for previous in selected['history']:
                        previous['approval']=bool(previous.get('approval'))
            result={k:w[k] for k in ('now','seed','mode','randomEvents','speed','playing','step','cycle','space','epoch','revision','focus')}
            result.update(role=role,actor=actor,names=NAMES,resources=w['resources'],cases=summaries,detail=selected,
                          events=self.events(db,w,limit=300),traffic=self.signals(db,w),timeline=self.events(db,w,focus,80) if selected else [],
                          archived=len(w['archive']),simulation=True,rule=RULE,
                          batches=[{k:v[k] for k in ('batch','rows','status','errors')} for v in list(w['batches'].values())[-5:]])
            return result
    def command(self,space,actor,scope,key,d):
        guard(type(d)==dict and isinstance(key,str) and 1<=len(key)<=100,'Missing idempotency key.',400)
        op=d.get('op'); role=actor.split('/')[0]
        guard(isinstance(op,str) and len(op)<=24 and isinstance(d.get('cid',''),str),'Invalid operation.',400)
        fp=digest(d)
        with closing(self.connect()) as db,db:
            w=self.enter(db,space,advance_clock=not(space=='auto' and op=='control'))
            cid=d.get('cid'); c=w['cases'].get(cid)
            try:
                guard(d.get('epoch')==w['epoch'],'Simulation reset. Refresh and try again.')
                authorize(role,op)
                guard(space=='desk' or op in ('control','reset') or (not w['playing'] and op in ('addResource','editResource')),'Pause the automatic run to edit resources. Case decisions are simulated.',403)
                params=(space,w['epoch'],actor,op,key)
                prior=db.execute('SELECT digest,result FROM commands WHERE space=? AND epoch=? AND actor=? AND op=? AND k=?',params).fetchone()
                if prior:
                    guard(prior[0]==fp,'Idempotency conflict.')
                    return json.loads(prior[1])
                result={'ok':True}
                if op=='reset':
                    guard(d.get('confirm') is True,'Reset requires confirmation.')
                    old=w['epoch']
                    w=self.fresh(space,integer(d.get('seed',42),0,999999))
                    event(w,None,actor,'RESET_COMPLETED','Previous run '+old)
                elif op=='control':
                    guard(space=='auto','Automatic portal only.')
                    cmd=d.get('cmd')
                    if cmd=='play':w['playing']=True
                    elif cmd=='pause':w['playing']=False
                    elif cmd=='step':w['playing']=False;tick(w)
                    elif cmd=='speed':w['speed']=integer(d.get('value'),1,8)
                    else: raise Denied('Unknown control.',400)
                    w['lastTick']=self.clock()
                    event(w,None,actor,'TWIN_CONTROL',cmd)
                elif op=='mode':
                    guard(w['mode']==d.get('before'),'Mode has changed.')
                    if w['mode']=='NORMAL':
                        w['mode']='MANUAL_MODE'
                        event(w,None,actor,'MANUAL_ENABLED','AI suggestions suspended')
                    else:
                        used=usage(w)
                        guard(all(n<=w['resources'][i]['cap'] for i,n in used.items()),'Reconciliation failed.')
                        for case in w['cases'].values():
                            ids=[q['id'] for q in case['requests']]
                            guard(len(set(ids))==len(ids) and all(h['request'] in ids for h in case['holds'].values()),
                                  'Request ledger mismatch.')
                        w['mode']='NORMAL'
                        event(w,None,actor,'RECONCILIATION_COMPLETED','Ledger consistent · No requests replayed')
                elif op in ('addResource','editResource'):
                    result['rid']=ops.resource(w,d,actor)
                    if space=='auto':w.setdefault('custom',{})[d['rid']]=w['resources'][d['rid']].copy()
                elif op=='randomEvents':
                    guard(type(d.get('enabled')) is bool,'Choose on or off.',400)
                    w['randomEvents']=d['enabled']
                    event(w,None,actor,'INCIDENT_MODE','New journeys / '+('on' if d['enabled'] else 'off'))
                elif op=='advance':
                    seconds=integer(d.get('seconds'),1,900)
                    # Stop at the first due incident or leg boundary and process partner timers in order.
                    start=w['now'];target=start+seconds
                    arrivals=[x['scheduled']['at'] for x in w['cases'].values() if x['status']=='IN_TRANSIT' and x.get('scheduled')]
                    if arrivals:target=min(target,min(arrivals))
                    from engine import monitor,pending
                    while w['now']<target:
                        times=[target]
                        for case in w['cases'].values():
                            for r in pending(case):
                                times.extend(v for v in (r['due'],r['deadline']) if v>w['now'])
                        w['now']=min(times)
                        for case in w['cases'].values():
                            ops.drive(w,case);monitor(w,case)
                    w['origin']+=w['now']-start
                    event(w,None,actor,'CLOCK_ADVANCED',str(w['now']-start)+' seconds')
                elif op=='profile':
                    rid=d.get('rid')
                    guard(isinstance(rid,str) and rid in w['resources'],'Select a resource.',400)
                    r=w['resources'][rid]
                    guard(r['source'].startswith('CSV ') and r['mask']==0 and r['rev']==d.get('rev'),
                          'Profile already assigned or changed.')
                    guard(d.get('need') in SPECIALTIES and d.get('checked') is True,'Confirm a simulated service profile.',400)
                    r.update(mask=SPECIALTIES[d['need']],rev=r['rev']+1,verified_by=actor,profile_at=w['now'])
                    event(w,None,actor,'FIXTURE_PROFILE_ASSIGNED',rid+' · '+d['need'],resource_id=rid)
                elif op=='create':
                    c=create(w,d,actor)
                    result['cid']=c['id']
                elif op=='import':
                    result['report']=csv_batch(w,d,actor)
                else:
                    guard(c,'Unknown case.',404)
                    if role in ('TRANSPORT','HOSPITAL'):guard(scope==cid,'Outside assigned case.',403)
                    guard(type(d.get('v'))==int and type(d.get('pv'))==int and (c['v'],c['pv'])==(d['v'],d['pv']),
                          'Case or plan changed. Refresh before retrying.',412)
                    action(w,c,op,d,actor)
                    result.update(status=c['status'],version=c['v'],planVersion=c['pv'])
                self.save(db,w,key,fp)
                db.execute('INSERT INTO commands VALUES (?,?,?,?,?,?,?)',(*params,fp,dump(result)))
                return result
            except Denied as err:
                # Reload durable snapshot. A rejected operation never persists partial mutations.
                record=json.loads(db.execute('SELECT data FROM world WHERE space=?',(space,)).fetchone()[0])
                record['_events']=[]
                event(record,record['cases'].get(cid),actor,'ACCESS_DENIED' if err.code==403 else 'REJECTED',
                      (op if op in ('approve','send','close','give','receive','plan','review','verify','reply','downgrade') else 'request')
                      +' · '+str(err),outcome='REJECTED')
                self.save(db,record,key,fp);db.commit()
                raise

