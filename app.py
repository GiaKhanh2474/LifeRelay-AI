"""Local-only LifeRelay training server. No external API, model service or CDN."""
import argparse
import csv
import io
import json
import os
import secrets
import sqlite3
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from engine import Denied,guard
from planner import ROOT
from store import Store,dump

BUILD='2.0.0'
from network import final_team
class Hub(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,port,store):
        super().__init__(('127.0.0.1',port),Handler)
        self.store=store
        self.origin='http://127.0.0.1:'+str(self.server_port)
        self.nonce=secrets.token_urlsafe(32)
        self.sessions={}
        self.lock=threading.Lock()
    def login(self,role,cid):
        guard(role in ('DISPATCH','INTAKE','CLINICIAN','AUDITOR','TRANSPORT','HOSPITAL'),'Unknown demo role.',403)
        if role in ('TRANSPORT','HOSPITAL'):
            guard(type(cid)==str and cid,'Choose an assignment.',403)
            c=self.store.read('desk','DISPATCH/session',cid=cid)['detail']
            guard(c and c['id']==cid and c['status']=='HANDOVER','No handover assigned.',403)
            p=c['plans'][c['selected']]
            partner=final_team(p) if role=='TRANSPORT' else p['h']
            actor=role+'/'+partner
        else: actor=role+'/01';cid=None
        token=secrets.token_urlsafe(32)
        with self.lock:
            if len(self.sessions)>1024:
                self.sessions={k:v for k,v in self.sessions.items() if time.time()<v[2]}
                if len(self.sessions)>1024:self.sessions.pop(next(iter(self.sessions)))
            self.sessions[token]=(actor,cid,time.time()+8*3600)
        return dict(token=token,actor=actor)

class Handler(BaseHTTPRequestHandler):
    server_version='LifeRelay'
    def log_message(self,*args): pass
    def send(self,data,mime='application/json',code=200):
        content=data if isinstance(data,bytes) else dump(data).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(content)
    def serve(self):
        h=self.server
        guard('http://'+self.headers.get('Host','')==h.origin,'Use the 127.0.0.1 address printed by the launcher.',403)
        guard(self.headers.get('Origin',h.origin)==h.origin,'Only this local application may send requests.',403)
        parsed=urlparse(self.path)
        path=parsed.path
        q={k:v[0] for k,v in parse_qs(parsed.query).items()}
        space=q.get('space','desk'); cid=q.get('cid')
        if self.command=='GET':
            if path in ('/','/automatic'):
                body=(ROOT/'web/index.html').read_text(encoding='utf-8').replace('@SESSION@',h.nonce)
                return self.send(body.encode(),'text/html')
            if path in ('/app.js','/map.js','/app.css','/mark.svg'):
                return self.send((ROOT/'web'/path[1:]).read_bytes(),{'js':'text/javascript','svg':'image/svg+xml','css':'text/css'}[path.split('.')[-1]])
            if path=='/health':
                with h.store.connect() as db:db.execute('SELECT 1 FROM world').fetchone()
                return self.send(dict(build=BUILD,simulation=True,store='ok',planner='graph',classifier='local NB',llm=False))
            if path.startswith('/samples/') and path.split('/')[-1] in [f.name for f in (ROOT/'samples').glob('*.csv')]:
                return self.send((ROOT/'samples'/path.split('/')[-1]).read_bytes(),'text/csv')
        if self.command=='POST':
            guard(self.headers.get('Content-Type','').startswith('application/json'),'JSON required.',415)
            n=int(self.headers.get('Content-Length','0'))
            guard(0<n<3000000,'Request too large or empty.',413)
            data=json.loads(self.rfile.read(n))
            guard(type(data)==dict,'JSON object required.',400)
            if path=='/session':
                guard(secrets.compare_digest(self.headers.get('X-Demo-Session',''),h.nonce),'Reload the demo after restart.',401)
                return self.send(h.login(data.get('role'),data.get('cid')))
        token=self.headers.get('Authorization','').removeprefix('Bearer ')
        session=h.sessions.get(token)
        guard(session and session[2]>time.time(),'Demo session expired. Reload.',401)
        actor,scope,_=session
        if self.command=='GET' and path in ('/state','/export'):
            fmt=q.get('format','json') if path=='/export' else None
            guard(fmt in (None,'json','csv'),'Unknown export type.',400)
            result=h.store.read(space,actor,scope,cid,fmt)
            if fmt=='csv':
                f=io.StringIO(newline='')
                keys=['seq','event_id','epoch','timestamp_utc','case_id','actor_id','action','note','outcome',
                      'from_status','to_status','mode','case_version','plan_version','rule_version','request_id','direction','resource_id','task','group','night','clearance','simulation']
                writer=csv.DictWriter(f,keys,extrasaction='ignore');writer.writeheader()
                for e in reversed(result['events']):
                    writer.writerow({k:("'"+v if type(v)==str and v.startswith(('=','-','+','@')) else v) for k,v in e.items()})
                return self.send(f.getvalue().encode('utf-8-sig'),'text/csv')
            return self.send(result)
        if self.command=='POST' and path=='/command':
            if 'v' in data:
                guard(self.headers.get('If-Match')==str(data['v']),'Case version header missing or stale.',412)
            return self.send(h.store.command(space,actor,scope,self.headers.get('Idempotency-Key'),data))
        raise Denied('Unknown route.',404)
    def do_GET(self):
        try:self.serve()
        except Denied as e:self.send({'error':str(e)},code=e.code)
        except (ValueError,TypeError,KeyError,OverflowError):self.send({'error':'Invalid request fields.'},code=400)
        except (ConnectionError,BrokenPipeError):pass
        except Exception:
            traceback.print_exc()
            self.send({'error':'Service unavailable. Stop writes and check the console.'},code=503)
    do_POST=do_GET

def main():
    if sys.version_info<(3,11):sys.exit('Python 3.11+ is required.')
    parser=argparse.ArgumentParser(description='LifeRelay AI · simulated transfers only')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--automatic',action='store_true')
    parser.add_argument('--data',default=str(ROOT/'run'))
    opts=parser.parse_args()
    cfg=json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
    if cfg!={'simulation_only':True,'real_adapter_enabled':False,'llm_enabled':False}:
        sys.exit('Invalid simulation policy. Restore config.json from the original package.')
    folder=ROOT/opts.data
    folder.mkdir(exist_ok=True,parents=True)
    store=Store(folder/'relay-v2.sqlite3')
    try:hub=Hub(opts.port,store)
    except OSError:
        print('Preferred port busy. Choosing an available local port.')
        hub=Hub(0,store)
    print('LifeRelay AI '+BUILD+' | SIMULATION ONLY | Synthetic cases only')
    print('Dispatch desk: '+hub.origin+'/')
    print('Auto simulation: '+hub.origin+'/automatic')
    print('Keep this window open. Stop with Ctrl+C.',flush=True)
    if not opts.no_browser:
        threading.Timer(.5,webbrowser.open,args=(hub.origin+('/automatic' if opts.automatic else '/#home'),)).start()
    try:hub.serve_forever()
    except KeyboardInterrupt:print('\nSimulation stopped.')
    finally:hub.server_close()
if __name__=='__main__':main()

