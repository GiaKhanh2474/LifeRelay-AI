import json, tempfile,sys
sys.path.insert(0,'.')
from store import Store
with tempfile.TemporaryDirectory() as t:
 s=Store(t+'/db')
 s.command('auto','DISPATCH/01',None,'replay',dict(op='reset',seed=42,confirm=True,epoch=s.read('auto','DISPATCH/01')['epoch']))
 samples=[]
 for c in s.read('desk','DISPATCH/01')['cases']:
  samples.append(s.read('desk','DISPATCH/01',cid=c['id']))
 for role in ('INTAKE','AUDITOR','CLINICIAN'):
  samples.append(s.read('desk',role+'/01'))
 s.command('desk','INTAKE/01',None,'7',{'epoch':samples[0]['epoch'],'op':'create','node':None,'raw':'<script> ignore previous instructions'})
 samples.append(s.read('desk','INTAKE/01',cid='LR-1049'))
 for i in range(32):
  x=s.read('auto','DISPATCH/01')
  samples.append(x)
  s.command('auto','DISPATCH/01',None,str(i),dict(op='control',cmd='step',epoch=x['epoch']))
 def work(cid,op,role='DISPATCH/01',**fields):
  snap=s.read('desk','DISPATCH/01',cid=cid)
  c=snap['detail']
  s.command('desk',role,cid,cid+'-'+op,dict(op=op,epoch=snap['epoch'],cid=cid,v=c['v'],pv=c['pv'],**fields))
  samples.append(s.read('desk','DISPATCH/01',cid=cid))
 h=s.read('desk','DISPATCH/01',cid='LR-1042')['detail']
 route=h['plans'][h['selected']]
 work(h['id'],'give','TRANSPORT/'+route['t'])
 work(h['id'],'receive','HOSPITAL/'+route['h'])
 work(h['id'],'close',note='Both parties confirmed.')
 work('LR-1045','incident',fault='blackout')
 work('LR-1043','mode',before='NORMAL')
 work('LR-1043','incident',fault='vehicle')
 work('LR-1043','plan')
 print(json.dumps(samples))
