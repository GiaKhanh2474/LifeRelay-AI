"""Product feedback acceptance tests. Uses fictional exercises only."""
import tempfile,unittest,uuid
from copy import deepcopy
from pathlib import Path
import engine as e
import network as n
import operations as ops
from twin import make,form,tick
from store import Store

D='DISPATCH/01'
I='INTAKE/01'
C='CLINICIAN/01'
def act(w,c,op,actor=D,**kw):return e.action(w,c,op,kw,actor)
def accept(w,c):
    for r in e.pending(c):e.respond(w,c,r['id'],'ACCEPTED')
    assert c['committed']
def depart(w,c):
    accept(w,c);act(w,c,'decision',yes=True);act(w,c,'start')
def road_case(w):
    c=w['cases']['LR-1045']
    act(w,c,'send',idx=0,step=True);depart(w,c)
    w['now']+=1080;ops.drive(w,c)
    return c

class JourneyTests(unittest.TestCase):
    def setUp(self):
        self.w=make('desk');self.air=self.w['cases']['LR-1048']
    def test_feedback1_traffic_restarts_at_riverbend(self):
        w=self.w;c=road_case(w);first=e.current(c)
        act(w,c,'incident',fault='traffic',autoSend=True);p=e.current(c)
        self.assertEqual(c['node'],10);self.assertEqual(c['checkpoint'],11)
        self.assertEqual(p['path'][0],11);self.assertEqual(c['closedRoads'],[[11,12]])
        self.assertFalse(any(sorted(x)==[11,12] for x in zip(p['path'],p['path'][1:])))
        self.assertEqual(c['pv'],2);self.assertIsNone(c['approval']);self.assertEqual(c['history'][0]['plan'],first)
        self.assertEqual(c['status'],'AWAITING_CONFIRMATION')
        with self.assertRaises(e.Denied):act(w,c,'start')
    def test_feedback1_breakdown_keeps_custody_until_exchange(self):
        w=self.w;c=road_case(w);old=e.current(c)['t']
        act(w,c,'incident',fault='vehicle',autoSend=True)
        self.assertEqual(w['resources'][old]['status'],'UNAVAILABLE')
        self.assertEqual(c['custody'],old);self.assertGreaterEqual(e.usage(w)[old],1)
        p=e.current(c);self.assertNotEqual(old,p['t']);self.assertEqual(p['lead'][-1],11)
        depart(w,c);self.assertEqual(c['custody'],old)
        w['now']+=p['eta']*60;ops.drive(w,c)
        self.assertIsNone(c['custody'])
        names=[x['action'] for x in w['_events'] if x['case_id']==c['id']]
        self.assertLess(names.index('RELAY_RELEASED'),names.index('RELAY_RECEIVED'))
    def test_feedback1_pre_pickup_and_crew_exchange(self):
        w=self.w;c=w['cases']['LR-1045'];act(w,c,'send',idx=0);depart(w,c)
        act(w,c,'incident',fault='relay')
        self.assertEqual(n.loc(c),10);self.assertEqual(c['node'],10)
        self.assertNotIn('custody',c)
    def test_feedback1_random_incidents_cover_multiple_outcomes(self):
        kinds=set()
        for seed in [42,43,44,45,46,47,48,49]:
            w=make('auto',seed)
            for _ in range(155):tick(w)
            for c in w['cases'].values():
                kinds.update(d['fault'] for d in c.get('disruptions',[]))
        self.assertTrue({'traffic','vehicle','road'}.issubset(kinds),kinds)
    def test_feedback3_after_hours_both_codes_required(self):
        w=self.w;c=self.air;p=e.current(c)
        self.assertEqual(p['groups'],['t','a','f','b','u','h','vol'])
        self.assertEqual(p['a'],'WST');self.assertEqual(p['b'],'JAD')
        self.assertTrue(all(s['night'] for s in p['slots'].values()))
        self.assertEqual([l['mode'] for l in p['legs']],['ROAD','ROAD','AIR','ROAD'])
        self.assertNotEqual(p['t'],p['u'])
        for r in e.pending(c):
            if r['group']!='b':e.respond(w,c,r['id'],'ACCEPTED')
        self.assertIsNone(c['committed'])
        with self.assertRaises(e.Denied):act(w,c,'decision',yes=True)
        accept(w,c)
        self.assertEqual(len({r['clearance'] for r in c['requests'] if 'clearance' in r}),2)
        next(r for r in c['requests'] if r['group']=='a')['clearance']=None
        act(w,c,'decision',yes=True)
        self.assertIsNone(c['approval']);self.assertEqual(c['incident'],'AIRPORT_CLEARANCE_REQUIRED')
    def test_feedback3_refusal_or_silence_releases_both_slots(self):
        for side,answer in [('a','REJECTED'),('b','TIMED_OUT')]:
            w=make('desk');c=w['cases']['LR-1048'];r=next(x for x in e.pending(c) if x['group']==side)
            for x in e.pending(c):
                if x!=r:e.respond(w,c,x['id'],'ACCEPTED')
            r['response']=answer
            w['now']=r['deadline'] if answer=='TIMED_OUT' else r['due'];e.monitor(w,c)
            self.assertEqual(r['state'],answer);self.assertEqual(c['pv'],2)
            self.assertFalse(c['approval'] or c['committed'] or c['holds'])
            self.assertNotEqual(e.current(c)[side],r['rid'])
            with self.assertRaises(e.Denied):e.respond(w,c,r['id'],'ACCEPTED')
    def test_feedback3_airport_duty_hours_wrap_midnight(self):
        r=dict(opens=21*60,closes=7*60)
        self.assertFalse(n.off_hours(r,self.w['now']))
        self.assertTrue(n.off_hours(r,self.w['now']+9*3600))
        r.update(opens=0,closes=0)
        self.assertFalse(n.off_hours(r,self.w['now']))
    def test_feedback3_weather_and_airspace_gate(self):
        w=self.w;c=self.air
        for r in w['resources'].values():
            if r['kind']=='AIR':r['airClear']=False
        self.assertFalse(n.solve(w,c)[0])
        for r in w['resources'].values():
            if r['kind']=='AIR':r['airClear']=True
            if r['kind']=='AIRPORT':r['weather']=False
        self.assertFalse(n.solve(w,c)[0])
    def test_feedback3_flight_requires_last_mile_team(self):
        w=self.w;c=self.air;depart(w,c);p=e.current(c)
        with self.assertRaises(e.Denied):act(w,c,'arrive',advance=True)
        w['now']+=60*p['eta'];ops.drive(w,c);act(w,c,'arrive',advance=True)
        with self.assertRaises(e.Denied):act(w,c,'give','TRANSPORT/'+p['t'])
        act(w,c,'give','TRANSPORT/'+p['u']);act(w,c,'receive','HOSPITAL/'+p['h'])
        act(w,c,'close',note='Dual handover confirmed')
        self.assertEqual(c['status'],'CLOSED')
        self.assertEqual(sum(ev['action']=='AIRPORT_TRANSFER' and ev['case_id']==c['id'] for ev in w['_events']),2)
    def test_feedback3_airborne_event_retains_flight_team(self):
        w=self.w;c=self.air;depart(w,c);p=e.current(c)
        w['now']+=30*60;ops.drive(w,c)
        act(w,c,'incident',fault='weather')
        self.assertEqual(c['status'],'ESCALATED');self.assertEqual(c['custody'],p['f'])
        with self.assertRaises(e.Denied):act(w,c,'reopen')
    def test_feedback3_landed_transfer_never_reflies(self):
        w=self.w;c=self.air;depart(w,c);p=e.current(c)
        w['now']+=89*60;ops.drive(w,c)
        act(w,c,'incident',fault='vehicle')
        self.assertEqual(c['routeMode'],'ROAD');self.assertEqual(c['checkpoint'],8)
        self.assertNotIn('f',e.current(c));self.assertEqual(e.current(c)['path'][0],8)
    def test_feedback4_binary_verification_and_decline(self):
        w=self.w;c=w['cases']['LR-1047'];raw=c['raw']
        with self.assertRaises(e.Denied):act(w,c,'decision',D,yes=True)
        act(w,c,'decision',I,yes=True)
        self.assertEqual(c['status'],'TRIAGE_REVIEW');self.assertEqual(c['raw'],raw)
        act(w,c,'decision',C,yes=True)
        self.assertEqual(c['status'],'AWAITING_CONFIRMATION');self.assertTrue(e.pending(c))
        accept(w,c);act(w,c,'decision',D,yes=False)
        self.assertEqual(c['status'],'ESCALATED');self.assertFalse(c['holds']);self.assertIsNone(c['closed'])
    def test_feedback4_incomplete_source_no_fabrication(self):
        w=self.w;c=e.create(w,{'node':None,'need':None,'raw':'Missing location'})
        with self.assertRaises(e.Denied):act(w,c,'decision',I,yes=True)
        self.assertIsNone(c['node']);self.assertEqual(c['status'],'VERIFYING')
        act(w,c,'decision',I,yes=False);self.assertEqual(c['status'],'ESCALATED')
    def test_feedback4_explicit_air_cannot_use_ground_silently(self):
        w=self.w;c=e.create(w,dict(form(15,'General'),routeMode='AIR',target='East'))
        act(w,c,'decision',I,yes=True)
        act(w,c,'review',C,checked=True,minutes=180,note='Air authorization missing',air=False)
        self.assertEqual(c['status'],'ESCALATED');self.assertFalse(c['plans'])

class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.t=1_800_000_000;self.db=Path(self.tmp.name)/'relay.db'
        self.s=Store(self.db,clock=lambda:self.t)
    def tearDown(self):self.tmp.cleanup()
    def state(self,space='desk'):return self.s.read(space,D)
    def runop(self,op,space='desk',actor=D,**body):
        return self.s.command(space,actor,None,str(uuid.uuid4()),dict(op=op,epoch=self.state(space)['epoch'],**body))
    def data(self,kind='AMBULANCE',rid='UNIT-05',node=0):
        return dict(rid=rid,kind=kind,name='Mock '+rid,node=node,mask=15,cap=1,ttl=1440,airClear=True,weather=True,delay=5)
    def test_feedback2_five_types_durable_edit_and_duplicate(self):
        for kind in n.KINDS:
            self.runop('addResource',**self.data(kind,'LAB-'+kind))
        self.s=Store(self.db,clock=lambda:self.t)
        for kind in n.KINDS:
            rec=self.state()['resources']['LAB-'+kind];self.assertEqual(rec['kind'],kind)
            self.assertNotIn('LAB-'+kind,self.state('auto')['resources'])
        with self.assertRaises(e.Denied):self.runop('addResource',**self.data('AIR','lab-air'))
        self.runop('editResource',rev=1,**dict(self.data('AIR','LAB-AIR'),cap=2))
        self.assertEqual(self.state()['resources']['LAB-AIR']['cap'],2)
        with self.assertRaises(e.Denied):self.runop('editResource',rev=1,**self.data('AIR','LAB-AIR'))
    def test_feedback2_automatic_requires_pause(self):
        with self.assertRaises(e.Denied):self.runop('addResource','auto',**self.data())
        self.runop('control','auto',cmd='pause')
        self.runop('addResource','auto',**self.data())
        for _ in range(64):self.runop('control','auto',cmd='step')
        self.assertIn('UNIT-05',self.state('auto')['resources'])
    def test_feedback2_new_vehicle_used_in_route(self):
        self.runop('addResource',**self.data(node=10))
        c=self.s.read('desk',D,cid='LR-1045')['detail']
        self.runop('plan',cid=c['id'],v=c['v'],pv=c['pv'])
        self.assertEqual(self.s.read('desk',D,cid=c['id'])['detail']['plans'][0]['t'],'UNIT-05')
    def test_feedback2_locked_capacity_and_bad_fields(self):
        with self.assertRaises(e.Denied):self.runop('editResource',rev=1,**self.data(rid='MED-21'))
        with self.assertRaises(e.Denied):self.runop('addResource',**self.data(node=33))
        with self.assertRaises(e.Denied):self.runop('addResource',actor=I,**self.data())
    def test_feedback5_correlated_send_receive_and_timeout(self):
        self.t+=14;s=self.state();c=s['detail']
        self.assertEqual(c['id'],'LR-1048')
        for req in c['requests']:
            match=[z for z in s['traffic'] if z['request_id']==req['id']]
            self.assertEqual({z['direction'] for z in match},{'SEND','RECEIVE'})
        self.assertTrue(any(x['night'] and x['clearance'] for x in s['traffic'] if x['direction']=='RECEIVE'))
    def test_feedback6_epoch_rejects_old_decision(self):
        s=self.state();self.runop('reset',seed=37,confirm=True)
        with self.assertRaises(e.Denied):
            self.s.command('desk',I,None,'stale',dict(op='decision',epoch=s['epoch'],cid='LR-1047',v=1,pv=0,yes=True))

