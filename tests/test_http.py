"""Local HTTP integration, with the actual launcher and an isolated SQLite folder."""
from pathlib import Path
import json, http.client, csv, re, tempfile, unittest, uuid
import os, subprocess, sys, time, platform, statistics

ROOT=Path(__file__).resolve().parents[1]
class HTTP(unittest.TestCase):
    def setUp(self):
        self.store=tempfile.TemporaryDirectory(prefix='LifeRelay smoke ')
        self.timings=[]
        self.tokens={}
        self.space='desk'
        self.server()
    def server(self):
        self.process=subprocess.Popen([sys.executable,'-S','-B','app.py','--data',self.store.name,
              '--no-browser','--port','0'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        lines=[self.process.stdout.readline() for _ in range(4)]
        self.port=int(re.search(r'127\.0\.0\.1:(\d+)',lines[1]).group(1))
        self.assertTrue(self.call('/health')['simulation'])
        html=self.call('/',raw=True)
        self.nonce=re.search(r'name="demo-session" content="(.+?)"',html).group(1)
    def stop(self):
        self.process.terminate();self.process.wait(timeout=10);self.process.stdout.close()
    def tearDown(self):
        self.stop();self.store.cleanup()
        folder=os.environ.get('RELAY_EVIDENCE')
        if folder:
            info={'test':self._testMethodName,'python':platform.python_version(),'platform':platform.platform(),
               'requests':len(self.timings),'latency_ms':self.timings,
               'p95_ms':statistics.quantiles(self.timings,n=100,method='inclusive')[94]}
            (Path(folder)/(self._testMethodName+'.json')).write_text(json.dumps(info,indent=2),encoding='utf-8')
    def call(self,path,data=None,actor='DISPATCH',raw=False,code=200):
        h=http.client.HTTPConnection('127.0.0.1',self.port,timeout=10)
        headers={'Authorization':'Bearer '+self.tokens.get(actor,''),'Content-Type':'application/json',
            'Idempotency-Key':uuid.uuid4().hex,'X-Demo-Session':getattr(self,'nonce','')}
        if data and 'v' in data:headers['If-Match']=str(data['v'])
        t=time.perf_counter()
        h.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),headers)
        res=h.getresponse();body=res.read().decode('utf-8-sig');h.close()
        self.timings.append(round(1000*(time.perf_counter()-t),3))
        self.assertEqual(res.status,code,body[:120])
        return body if raw else json.loads(body)
    def login(self,role,case=None):
        self.tokens[role]=self.call('/session',{'role':role,'cid':case})['token']
    def state(self,case=None,actor='DISPATCH'):
        return self.call('/state?space='+self.space+('&cid='+case if case else ''),actor=actor)
    def post(self,op,cid=None,actor='DISPATCH',**extra):
        s=self.state(cid)
        data={'op':op,'epoch':s['epoch'],**extra}
        if cid:
            c=s['detail']
            data.update(cid=cid,v=c['v'],pv=c['pv'])
        return self.call('/command?space='+self.space,data,actor)
    def test_http_full_workflow(self):
        for path in ['/automatic','/app.css','/app.js','/map.js','/mark.svg','/samples/case_mixed.csv']:
            self.assertTrue(self.call(path,raw=True))
        for actor in ('DISPATCH','INTAKE','CLINICIAN','AUDITOR'):self.login(actor)
        self.assertNotIn('raw',self.state('LR-1045','AUDITOR')['detail'])
        self.assertEqual(self.call('/state',actor='nobody',code=401)['error'],'Demo session expired. Reload.')
        cid=self.post('create',actor='INTAKE',node=10,need='Cardiac',channel='Phone',raw='Transfer from Westbank Clinic',red=True)['cid']
        self.post('verify',cid,'INTAKE',node=10,need='Cardiac',checked=True,note='Source fixture')
        self.post('review',cid,'CLINICIAN',minutes=90,checked=True,note='Reviewed synthetic record')
        self.post('send',cid,idx=0,step=True)
        self.stop();self.server();self.login('DISPATCH')
        for cycle in range(2):
            if cycle:self.post('send',cid,idx=0,step=True)
            c=self.state(cid)['detail']
            for r in c['requests']:
                if r['state']=='PENDING':self.post('reply',cid,request=r['id'],response='ACCEPTED')
            self.post('approve',cid,checked=True,note='Reviewed evidence')
            self.post('start',cid)
            if not cycle:self.post('incident',cid,fault='vehicle')
        self.post('arrive',cid)
        for act,role in [('give','TRANSPORT'),('receive','HOSPITAL')]:
            self.login(role,cid);self.post(act,cid,role)
        self.post('close',cid,note='Drill complete')
        report=self.call('/export?space=desk&format=json&cid='+cid)
        self.assertEqual(report['case']['status'],'CLOSED')
        self.assertEqual(report['case']['approval']['pv'],2)
        self.assertTrue(all(e['simulation'] for e in report['events']))
        events=list(csv.DictReader(self.call('/export?space=desk&format=csv&cid='+cid,raw=True).splitlines()))
        self.assertIn('APPROVAL_INVALIDATED',[e['action'] for e in events])
        self.assertIn('CASE_CLOSED',[e['action'] for e in events])
    def test_http_portal_isolation(self):
        self.login('DISPATCH')
        desk=self.state()['epoch']
        self.space='auto'
        self.post('reset',seed=73,confirm=True);self.post('control',cmd='pause')
        prev=self.state()['step']
        self.post('control',cmd='step')
        self.assertEqual(self.state()['step'],prev+1)
        self.post('control',cmd='speed',value=8);self.post('control',cmd='play')
        time.sleep(.5)
        self.assertGreater(self.state()['step'],prev+1)
        self.space='desk'
        self.assertEqual(self.state()['epoch'],desk)
        self.assertEqual(len(self.state()['cases']),7)
    def test_http_profiles(self):
        self.login('DISPATCH')
        data=self.call('/samples/resource_mixed.csv',raw=True)
        rep=self.post('import',kind='resource',batch='sample',text=data)['report']
        rid=rep['ids'][0]
        self.assertEqual(self.state()['resources'][rid]['mask'],0)
        self.post('profile',rid=rid,rev=1,need='Trauma',checked=True)
        self.assertEqual(self.state()['resources'][rid]['mask'],5)
if __name__=='__main__':unittest.main(verbosity=2)

