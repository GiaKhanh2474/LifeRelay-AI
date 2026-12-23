#!/usr/bin/env python3
"""Deterministic fictional digital twin, no network access or third-party packages."""
import argparse,csv,datetime,hashlib,json,random,sys
from pathlib import Path
BASE=datetime.datetime(2027,1,1,tzinfo=datetime.timezone.utc)
def stamp(minutes):return (BASE+datetime.timedelta(minutes=minutes)).strftime('%Y-%m-%dT%H:%M:%SZ')
def write(path,header,rows):
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(rows)
def generate(out,seed,n):
 if not 1<=n<=10000:raise ValueError('cases must be 1..10000')
 rng=random.Random(seed); out=Path(out);out.mkdir(parents=True,exist_ok=True)
 nodes=[['sim-node-%02d'%i,i%5,i//5,'SIMULATED'] for i in range(25)]
 edges=[]
 for i in range(25):
  for j in (i+1,i+5):
   if j<25 and ((j==i+1 and i//5==j//5) or j==i+5):
    edges.append(['sim-edge-%03d'%len(edges),nodes[i][0],nodes[j][0],round(rng.uniform(1,6),2),rng.choice([20,30,40]),'OPEN','SIMULATED'])
 resources=[]
 for i in range(20):
  resources.append(['1.0','sim-resource-%03d'%i,'AMBULANCE' if i<12 else 'HOSPITAL','AVAILABLE' if i!=19 else 'UNAVAILABLE',nodes[rng.randrange(25)][0],1 if i<12 else rng.randint(1,5),stamp(0),stamp(360), 'true'])
 cases=[]
 for i in range(n):
  cases.append(['1.0','sim-case-%05d'%i,'CSV_SIM','fixture://sim-case-%05d'%i,stamp(i%240),nodes[rng.randrange(25)][0],'true'])
 events=[['sim-event-001','sim-case-00000','RESOURCE_UNAVAILABLE',stamp(30),'sim-resource-000','SIMULATED'],['sim-event-002','sim-case-00000','ROAD_CLOSED',stamp(45),'sim-edge-000','SIMULATED']]
 write(out/'nodes.csv',['node_id','grid_x','grid_y','simulation'],nodes)
 write(out/'edges.csv',['edge_id','from_node','to_node','distance_km','speed_kmh','status','simulation'],edges)
 write(out/'resources.csv',['schema_version','resource_id','kind','status','location_node_id','capacity_units','updated_at','expires_at','simulation'],resources)
 write(out/'cases.csv',['schema_version','case_id','source','raw_ref','created_at','location_node_id','simulation'],cases)
 write(out/'disruptions.csv',['event_id','case_id','type','occurred_at','target_id','simulation'],events)
 files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('*.csv'))}
 manifest={'schema_version':'1.0','generator_version':'1.0','seed':seed,'case_count':n,'base_time_utc':stamp(0),'label':'SIMULATED','python_runtime':'.'.join(map(str,sys.version_info[:3])),'assumptions':{'grid':'fictional abstract 5x5, not real coordinates','road':'bidirectional edges; constant speeds; no live data','resource_ttl_min':360,'capacity_unit':'slot','no_feasible_scenario':'resource 019 unavailable; test cases can set all resources unavailable','simulation_deadline':'not embedded in case data; benchmark/test harness must configure explicit fixture values'},'sha256':files}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
 return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=42);p.add_argument('--cases',type=int,choices=[12,100,1000],default=12);p.add_argument('--output',required=True);a=p.parse_args(); print(json.dumps(generate(a.output,a.seed,a.cases),indent=2))
