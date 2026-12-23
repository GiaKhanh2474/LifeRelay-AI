'use strict';
const $=s=>document.querySelector(s);
const AUTO=location.pathname==='/automatic',space=AUTO?'auto':'desk';
let S=null,cid=null,tab=location.hash.slice(1)||'desk',token='',sel=0,zoom=0,layer=false,
    query='',region='',auditFilter='',resFilter='',onlyFree=false,following=AUTO,busy=false,isOnline=true,
    lastKey='',requestedRole='DISPATCH',requestNum=0;
const icons={
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 play:'M7 4l13 8-13 8z',pause:'M8 5v14m8-14v14',next:'M5 5l10 7-10 7z M19 5v14',
 lab:'M9 3h6M10 3v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M7 14h10',
 pulse:'M2 12h5l3-9 4 18 3-9h5',layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 insights:'M3 3v18h18M8 16v-4m5 4V5m5 11V9',log:'M7 4H4v17h16V4h-3M8 2h8v5H8z M8 11h8m-8 4h6',
 bolt:'M14 2L4 14h7l-1 8 10-12h-7z',check:'M4 12l5 5L20 6',plus:'M12 5v14M5 12h14',minus:'M5 12h14',
 arrow:'M4 12h16m-6-6 6 6-6 6',chev:'M9 6l6 6-6 6',down:'M6 9l6 6 6-6',close:'M5 5l14 14M19 5L5 19',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M15 15l6 6',
 manual:'M6 11V5a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-6a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v8a7 7 0 0 1-12 5l-4-6a2 2 0 0 1 3-2l2 2',
 upload:'M4 16v4h16v-4M12 16V3m-6 6 6-6 6 6',download:'M4 16v4h16v-4M12 3v12m-5-5 5 5 5-5',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l4 2',
 shield:'M12 2l8 3v7q0 6-8 10-8-4-8-10V5zM8 12l3 3 5-6',
 alert:'M3 20 12 3l10 17zM12 9v4m0 3v.2',filter:'M3 7h5m4 0h9M3 17h10m4 0h4M8 4v6h4V4zM13 14v6h4v-6z',
 truck:'M2 17V6h12v11H9m5-8h4l4 5v3h-2m-6 0h2M5 17H2 M7 20a2 2 0 1 1 0-4 2 2 0 0 1 0 4M18 20a2 2 0 1 1 0-4 2 2 0 0 1 0 4M8 8v5m-2.5-2.5h5',
 hospital:'M5 21V4h14v17M3 21h18M10 21v-5h4v5M12 7v5m-2.5-2.5h5',
 pin:'M12 22S4 14 4 9a8 8 0 1 1 16 0c0 5-8 13-8 13M15 9a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
 flag:'M5 22V4q4-3 8 0t7 0v10q-3 3-7 0t-8 0',focus:'M3 9V4h5M16 4h5v5M3 15v5h5m8 0h5v-5M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
 refresh:'M20 11a8 8 0 1 0-2 6M20 4v7h-7',spark:'M10 3q1 8 9 9-8 1-9 9-1-8-9-9 8-1 9-9M19 2v6m-3-3h6',
 air:'M2 12l8-3 1-6 2-1 1 7 8 3v2l-8-1-1 6 3 2H8l3-2-1-6-8 1z',
 dot:'M20 12a8 8 0 1 1-16 0 8 8 0 0 1 16 0',info:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 11v6m0-10v.5',
 time:'M3 12a9 9 0 1 0 2-6L3 9M3 3v6h6M12 7v5l3 2',file:'M5 2h9l5 5v15H5zM14 2v6h5M8 12h8m-8 4h6',
 radio:'M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0M7 7q-5 5 0 10M17 7q5 5 0 10M4 4q-8 8 0 16M20 4q8 8 0 16',
 more:'M5 12h.2M12 12h.2M19 12h.2',copy:'M9 9h11v12H9zM5 15H3V3h12v2'
};
function icon(id,size=17){return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="'+(icons[id]||icons.dot)+'"/></svg>'}
function esc(x){return String(x??'').replace(/[&<>"']/g,t=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[t]))}
function btn(label,a,ic='',cl='btn',extra=''){return '<button type="button" class="'+cl+'" data-a="'+a+'" '+extra+'>'+(ic?icon(ic):'')+label+'</button>'}
const ib=(ic,a,title,cl='')=>btn('',a,ic,'ib '+cl,'aria-label="'+title+'" title="'+title+'"');
const pill=(t,cls='')=>'<span class="pill '+cls+'">'+esc(t)+'</span>';
const slotOf=t=>new Date((t+28800)*1000).toISOString().slice(5,16).replace('T',' ');
const timeOf=t=>t?new Date((t+28800)*1000).toISOString().slice(11,19):'—';
const utc=t=>t?new Date(t*1000).toISOString().slice(0,19).replace('T',' ')+' UTC':'—';
function duration(x){if(x==null)return '—';x=Math.max(0,Math.floor(x));return x>=3600?Math.floor(x/3600)+'h '+Math.floor(x%3600/60)+'m':x>=60?Math.floor(x/60)+'m '+String(x%60).padStart(2,'0')+'s':x+'s'}
function title(t){return String(t).replaceAll('_',' ').toLowerCase().replace(/^./,x=>x.toUpperCase())}
const label={VERIFYING:'Verification',TRIAGE_REVIEW:'Clinical review',PLANNING:'Route planning',AWAITING_CONFIRMATION:'Confirming',APPROVED:'Approved',IN_TRANSIT:'In transit',HANDOVER:'Handover',CLOSED:'Closed',ESCALATED:'Escalated',REPLAN_REQUIRED:'Replan needed'};
const roleNames={DISPATCH:'Dispatcher',INTAKE:'Intake operator',CLINICIAN:'Clinician',AUDITOR:'Auditor'};
const nameOf=c=>c.node==null?'Location unverified':S.names[c.node]+' Clinic';
const stateName=c=>c.status==='AWAITING_CONFIRMATION'&&c.committed?'Needs approval':label[c.status];
const statusClass=c=>c.status==='ESCALATED'||c.status==='REPLAN_REQUIRED'?'red':['VERIFYING','TRIAGE_REVIEW','AWAITING_CONFIRMATION'].includes(c.status)?'orange':c.status==='PLANNING'?'blue':'green';
const mainPlan=c=>c.plans?.[c.selected];
function toast(t,error=false){const el=document.createElement('div');el.className=error?'error':'';el.textContent=t;$('#toasts').append(el);setTimeout(()=>el.remove(),4500)}
function dl(blob,file){let a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
const uid=()=>crypto.randomUUID();
async function http(path,body,tk=token,exporting=false,key=uid()){
 const headers={'Authorization':'Bearer '+tk};
 if(body){headers['Content-Type']='application/json';headers['Idempotency-Key']=key;if(body.v!==undefined)headers['If-Match']=String(body.v)}
 if(path==='/session')headers['X-Demo-Session']=$('meta[name=demo-session]').content;
 const r=await fetch(path,{headers,method:body?'POST':'GET',body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(12000)});
 if(!r.ok){const j=await r.json();throw new Error(j.error||'Request failed')}
 return exporting?r.blob():r.json()
}
const kinds={AMBULANCE:'Ambulance',HOSPITAL:'Hospital',AIRPORT:'Airport',AIR:'Flight team',VOLUNTEER:'Volunteer'};
const glyph={AMBULANCE:'truck',HOSPITAL:'hospital',AIRPORT:'air',AIR:'air',VOLUNTEER:'manual'};
const tasks={t:'Pickup ambulance',a:'Departure airport',f:'Flight team',b:'Arrival airport',u:'Last-mile ambulance',h:'Receiving hospital',vol:'Volunteer support'};
const faultLabel={traffic:'Traffic jam',vehicle:'Vehicle breakdown',road:'Road closure',relay:'Crew change',hospital:'Hospital unavailable',expiry:'Expired capacity',weather:'Flight suspended',airport:'Arrival airport closed',blackout:'Network outage'};
const navs=[['desk','Overview','grid'],['resources','Resources','layers'],['cases','Case queue','pulse'],['review','Manual review','shield'],['audit','Activity log','log']];
const needs=['General','Cardiac','Trauma','Neonatal'];
const provinces=['West','Central','East'];
const zone=n=>n==null?'Unknown':provinces[Math.floor((n%5+1)/2)];
const fresh=r=>r.updated<=S.now&&r.expires>S.now;
const free=r=>r.status==='AVAILABLE'&&fresh(r)&&r.cap>r.used&&(r.mask||['AIRPORT','VOLUNTEER'].includes(r.kind));
const num=n=>Number(n).toLocaleString('en-US');
const routeName=c=>c.routeMode==='AIR'?'Air relay':'Ground';
const manual=c=>['VERIFYING','TRIAGE_REVIEW','ESCALATED','REPLAN_REQUIRED','APPROVED','HANDOVER'].includes(c.status)||c.status==='AWAITING_CONFIRMATION'&&c.committed;
const trigger=c=>c.status==='VERIFYING'?'INTAKE':c.status==='TRIAGE_REVIEW'?'CLINICIAN':'DISPATCH';
const isDecision=c=>['VERIFYING','TRIAGE_REVIEW'].includes(c.status)||c.status==='AWAITING_CONFIRMATION'&&c.committed;
const el=(v,cl='')=>'<span class="'+cl+'">'+v+'</span>';
const msg=t=>'<div class="empty">'+esc(t)+'</div>';
const words=t=>title(t||'unknown');
function field(label,body,wide=false){return '<label class="field '+(wide?'full':'')+'"><span>'+esc(label)+'</span>'+body+'</label>'}
function select(name,items,value,attrs=''){
 return '<select aria-label="'+esc(name)+'" id="'+name+'" name="'+name+'" '+attrs+'>'+items.map(x=>{const [k,t]=Array.isArray(x)?x:[x,x];return '<option value="'+esc(k)+'" '+(String(k)===String(value)?'selected':'')+'>'+esc(t)+'</option>'}).join('')+'</select>'
}
const input=(name,val='',attrs='')=>'<input id="'+name+'" name="'+name+'" value="'+esc(val)+'" '+attrs+'>';
const check=(name,text,on)=>'<label class="check"><input type="checkbox" name="'+name+'" '+(on?'checked':'')+'>'+esc(text)+'</label>';
const optionsNode=()=>S.names.map((n,i)=>[i,n+' — '+zone(i)]);
const optionsKind=()=>Object.entries(kinds);
function table(head,rows){return '<div class="tablewrap"><table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
function pairs(rows){return '<dl>'+rows.map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+esc(v??'—')+'</dd></div>').join('')+'</dl>'}
const selectCaseBtn=(c,caption)=>S.cases.some(x=>x.id===c)?btn(esc(caption||c),'case:'+c,'','text'):esc(c)+' (archived)';
let resKind='',resRegion='',resState='',logType='',feedType='',reviewKind='',activeR='',logCase='',feedCase=false,expanded=false;
let searchOpen=false,qMobile=false,qLimit={},qOpen={wait:true,plan:true,moving:AUTO,incident:false,closed:false};
let forcing=0,pendingCommand=null,formSnap=null;
async function session(role='DISPATCH',assigned){return (await http('/session',{role,cid:assigned})).token}
async function refresh(force=false){
 if(!force&&(busy||forcing||$('#dialog').open||document.hidden))return;
 const id=++requestNum;
 if(force)forcing++;
 try{
  if(!token)token=await session(requestedRole);
  const next=await http('/state?space='+space+(cid&&!following?'&cid='+encodeURIComponent(cid):''));
  if(id!==requestNum||!force&&(busy||$('#dialog').open))return;
  const changed=!S||next.revision!==S.revision||next.now!==S.now||next.detail?.id!==cid||!isOnline;
  if(!isOnline)toast('Connection restored. Check the current plan version.');
  S=next;cid=S.detail?.id;isOnline=true;$('#warning').hidden=true;
  if(!force&&document.activeElement?.matches('input,select,textarea')){
    if(tab==='desk'&&document.activeElement.id==='search'){
      $('#caseList').innerHTML=queueContent();
      const sig=$('.signals');if(sig)sig.outerHTML=commandFeed();
    }
    return;
  }
  if(force||changed)render();
 }catch(e){
  if(id!==requestNum)return;
  isOnline=false;$('#warning').hidden=false;$('#warning').textContent='Disconnected. No changes assumed. '+e.message;
  if(/session|restart/i.test(e.message))token='';
 }finally{if(force)forcing--}
}
const standalone=['create','import','mode','control','reset','profile','addResource','editResource','advance','randomEvents'];
async function command(op,body={},role=null,snap=null){
 if(busy)return;
 if(!isOnline)throw Error('Reconnect before making changes.');
 busy=true;requestNum++;
 try{
   const c=snap||S.detail;
   let data={op,epoch:snap?.epoch||S.epoch,...(!standalone.includes(op)?{cid:c.id,v:c.v,pv:c.pv}:{}),...body};
   const tk=role?await session(role,c?.id):token;
   const sig=JSON.stringify([data,role]);
   if(pendingCommand?.sig!==sig)pendingCommand={sig,key:uid()};
   const result=await http('/command?space='+space,data,tk,false,pendingCommand.key);
   pendingCommand=null;
   if(result.cid){cid=result.cid;following=false;tab='desk';qOpen.wait=true;query='';history.replaceState(null,'',location.pathname)}
   if(op==='reset'){cid=null;following=AUTO;query='';logCase='';feedCase=false;qLimit={};resState='';auditFilter='';}
   if(op==='close')qOpen.closed=true;
   return result;
 }finally{busy=false;await refresh(true)}
}
const todo={VERIFYING:'Verify source',TRIAGE_REVIEW:'Clinical review',PLANNING:'Route planning',APPROVED:'Start transfer',IN_TRANSIT:'In transit',HANDOVER:'Confirm handover',CLOSED:'Closed',ESCALATED:'Supervisor follow-up',REPLAN_REQUIRED:'Replan route'};
const todoOf=c=>c.status==='AWAITING_CONFIRMATION'?(c.committed?'Approve route':'Waiting for partners'):todo[c.status];
const steps=['Verify','Clinical review','Plan route','Partners confirm','Approve','Transfer','Handover'];
const stepOf=c=>c.status==='AWAITING_CONFIRMATION'?(c.committed?4:3):{VERIFYING:0,TRIAGE_REVIEW:1,PLANNING:2,REPLAN_REQUIRED:2,APPROVED:5,IN_TRANSIT:5,HANDOVER:6,CLOSED:7}[c.status];
const groups=[['wait','Waiting for you'],['plan','Planning and confirming'],['moving','In transit'],['incident','Disrupted'],['closed','Closed']];
const groupOf=c=>c.status==='CLOSED'?'closed':c.status==='IN_TRANSIT'?'moving':manual(c)?'wait':'plan';
const inGroup=(c,k)=>k==='incident'?Boolean(c.incident)&&c.status!=='CLOSED':groupOf(c)===k;
const logo='<svg aria-hidden="true" class="logo" viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#fff"/><path d="M5 21h8l4-11 6 20 4-9h8" fill="none" stroke="#1f4fa3" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function searchResults(){
 const q=query.trim().toLowerCase();if(!q||!searchOpen)return '';
 const has=list=>list.join(' ').toLowerCase().includes(q);
 const part=(name,rows,draw)=>rows.length?'<h3>'+name+' <small>'+rows.length+'</small></h3>'+rows.slice(0,5).map(draw).join(''):'';
 const item=(a,ic,main,sub)=>'<button type="button" class="hit" data-a="'+a+'">'+icon(ic,19)+'<span><b>'+esc(main)+'</b><small>'+esc(sub)+'</small></span></button>';
 const html=part('Cases',S.cases.filter(c=>has([c.id,c.need,c.dest,S.names[c.node],c.zone,stateName(c)])),c=>item('case:'+c.id,c.routeMode==='AIR'?'air':'pin',c.id,(S.names[c.node]||'Location pending')+(c.dest?' → '+c.dest:'')+', '+stateName(c)))+
 part('Resources',Object.values(S.resources).filter(r=>has([r.id,r.name,S.names[r.node],kinds[r.kind]])),r=>item('find:'+r.id,glyph[r.kind],r.name,kinds[r.kind]+', '+r.id+', '+S.names[r.node]))+
 part('Events',S.events.filter(e=>has([e.case_id,e.note,words(e.action),e.actor_id,e.seq])),e=>item('event:'+e.seq,'log',words(e.action),timeOf(e.at)+(e.case_id?', '+e.case_id:'')+', '+e.note));
 return '<div class="hits">'+(html||msg('No matching cases, resources or events.'))+'</div>'
}
function header(){
 const count=S.cases.filter(manual).length;
 const mode='<label class="mode">'+icon(AUTO?'play':'radio',18)+select('portal',[['desk','Dispatch desk'],['auto','Automatic']],space).replace('aria-label="portal"','aria-label="Mode"')+'</label>';
 const controls=AUTO?select('speed',[1,2,4,8].map(x=>[x,x+'× speed']),S.speed)+ib('next','step','Pause and advance one step')+btn(S.playing?'Pause':'Resume',S.playing?'pause':'play',S.playing?'pause':'play','btn primary'):btn(S.mode==='NORMAL'?'Manual mode':'Restore agent','mode','manual')+btn('New SOS','new','plus','btn sos');
 $('#header').innerHTML='<div class="bar"><div class="wrap"><a class="brand" href="/#home" aria-label="LifeRelay AI, choose a mode">'+logo+'<span>LifeRelay AI</span></a><div class="clock">'+icon('clock',25)+'<div><b>'+timeOf(S.now)+'</b><small>'+(AUTO?'Wave '+S.cycle+', step '+S.step:'Exercise clock, UTC+8')+'</small></div></div>'+
 '<div class="find"><label>'+icon('search',19)+input('search',query,'placeholder="Search cases, resources, events" aria-label="Search cases, resources and events" autocomplete="off"')+'</label><div id="results">'+searchResults()+'</div></div>'+
 '<div class="right"><span class="safe">'+icon('shield',16)+'Simulation only</span>'+mode+ib('filter','settings','Simulation settings and reset')+'</div></div></div>'+
 '<div class="sub-bar"><div class="wrap"><nav aria-label="Workspace">'+navs.map(([id,name,ic])=>'<a class="'+(tab===id?'active':'')+'" href="#'+id+'" '+(tab===id?'aria-current="page"':'')+'>'+icon(ic,20)+'<span>'+name+'</span>'+(id==='review'&&count?'<b class="count">'+count+'</b>':'')+'</a>').join('')+'</nav><div class="controls">'+controls+'</div></div></div>';
}
function notices(){
 return (S.mode!=='NORMAL'?'<div class="notice">Manual mode. The intent model is off. Verify entries and run route planning manually.</div>':'')+
 (AUTO&&tab==='review'?'<div class="notice">Simulated operators handle decisions in Automatic. Switch to Dispatch desk to review your own cases.</div>':'');
}
function pageHead(name,sub,actions=''){return '<section class="top"><div><h1>'+name+'</h1><p>'+sub+'</p></div><div class="buttons">'+actions+'</div></section>'}
function home(){
 const count=S.cases.filter(manual).length,total=Object.keys(S.resources).length;
 const door=(cl,href,ic,name,text,cta)=>'<a class="door '+cl+'" href="'+href+'">'+icon(ic,44).replace('stroke-width="1.85"','stroke-width="1.3"')+'<b>'+name+'</b><span>'+text+'</span><i>'+cta+icon('arrow',17)+'</i></a>';
 return '<section class="gate">'+gateMap()+'<div class="gateTop"><div class="brand">'+logo+'<span>LifeRelay AI</span></div><span class="safe">'+icon('shield',17)+'Simulation only</span></div>'+
 '<div class="gateMain"><h1>Inter-province SOS transfer desk</h1><p>Choose how to run this exercise. The two modes keep separate data.</p><div class="doors">'+
 door('white','/#desk','radio','Dispatch desk','You review, approve and start every transfer.','Open desk')+
 door('jade','/automatic#desk','play','Automatic','Simulated operators handle decisions while you watch.','Start run')+
 door('sand',location.pathname+'#review','shield','Manual review',count?count+(count===1?' case is':' cases are')+' waiting for a decision.':'No cases are waiting for a decision.','Review')+
 door('sky',location.pathname+'#resources','layers','Resources',total+' ambulances, hospitals, airports, crews and volunteers.','Open directory')+'</div></div></section>'
}
function caseRow(c){
 return '<button type="button" class="case '+(c.id===cid?'selected':'')+'" data-a="case:'+c.id+'" '+(c.id===cid?'aria-current="true"':'')+'><span class="row"><b>'+esc(c.id)+'</b><span class="inline">'+(c.incident?pill('Disrupted','orange'):'')+(c.red?pill('Priority','priority'):'')+'</span></span><span>'+esc(c.node==null?'Location pending':S.names[c.node])+(c.dest?' → '+esc(c.dest.replace(' Medical','')):'')+'</span><small>'+esc(todoOf(c))+', '+esc((c.need||'service pending').toLowerCase())+(c.routeMode==='AIR'?', air relay':'')+'</small></button>'
}
function queueContent(){
 return groups.map(([k,name])=>{
  const rows=S.cases.filter(c=>inGroup(c,k)),open=qOpen[k],limit=qLimit[k]||30;
  return '<section class="group"><button type="button" class="groupHead" data-a="group:'+k+'" aria-expanded="'+Boolean(open)+'"><span>'+name+'</span><b>'+rows.length+'</b>'+icon('down',17)+'</button>'+(open?'<div>'+(rows.slice(0,limit).map(caseRow).join('')||'<p>No cases here.</p>')+(rows.length>limit?btn('Show more','more:'+k,'','more'):'')+'</div>':'')+'</section>'
 }).join('')
}
function queuePanel(){
 const wait=S.cases.filter(c=>inGroup(c,'wait')).length;
 return '<aside class="cases '+(qMobile?'open':'')+'" aria-label="Case queue"><div class="queueHead"><h2>Case queue</h2><span>'+S.cases.filter(c=>c.status!=='CLOSED').length+' open</span></div><button type="button" class="queueToggle" data-a="queueToggle" aria-expanded="'+qMobile+'"><span>'+wait+(wait===1?' case':' cases')+' waiting for you</span>'+icon('down',19)+'</button><div id="caseList">'+queueContent()+'</div></aside>'
}
function commandFeed(){
 const rows=S.traffic.filter(e=>(!feedCase||e.case_id===cid)&&(!feedType||feedType===e.direction));
 const verb=e=>e.direction==='SEND'?'requested':e.direction==='TIMEOUT'?'timed out':e.action.endsWith('ACCEPTED')?'accepted':'declined';
 const look={requested:['arrow','sent'],accepted:['check','good'],declined:['close','bad'],'timed out':['clock','bad']};
 return '<aside class="panel signals"><div class="panelHead"><h2>Command feed</h2>'+btn('View activity log','logAll','','text')+'</div><div class="feedTools">'+select('feedType',[['','Send & receive'],['SEND','Send'],['RECEIVE','Receive'],['TIMEOUT','Timeout']],feedType)+btn(feedCase?esc(cid):'All cases','feedCase','filter','btn mini '+(feedCase?'soft':''))+'</div><div class="lines" id="feed">'+
 (rows.map(e=>{const v=verb(e),[ic,cl]=look[v];return '<button type="button" class="line signal" data-a="event:'+e.seq+'"><time>'+timeOf(e.at)+'</time><span><b>'+esc(e.resource_id)+' '+v+'</b><small>'+esc(e.task)+', '+esc(e.case_id)+'</small></span><i class="'+cl+'">'+icon(ic,18)+'</i></button>'}).join('')||msg('No messages in this view.'))+'</div></aside>'
}
function actionBar(c,p){
 if(AUTO)return (following?'':btn('Follow active case','follow','focus'))+btn('Case details','details','file');
 const yes=btn('Confirm','yes:'+c.id,'check','btn primary');
 const no=btn('Decline','no:'+c.id,'close','btn');
 let action='';
 if(isDecision(c)){
    if(c.status==='VERIFYING'&&(c.node==null||!c.need))action=btn('Complete source','complete','file','btn primary')+no;
    else action=no+yes;
 }else if(c.status==='PLANNING')action=p?btn('Request confirmations','send','radio','btn primary'):btn('Find routes','plan','refresh','btn primary');
 else if(c.status==='REPLAN_REQUIRED')action=btn('Replan route','plan','refresh','btn primary');
 else if(c.status==='APPROVED')action=btn('Start transfer','start','play','btn primary');
 else if(c.status==='IN_TRANSIT')action=btn('Record arrival','arrive','pin','btn primary',c.position?.remaining>0?'disabled title="Advance the exercise clock to the last checkpoint"':'');
 else if(c.status==='HANDOVER')action=btn(!c.giving?'Confirm delivery':!c.receiving?'Confirm receipt':'Close case',!c.giving?'give':!c.receiving?'receive':'closeCase','check','btn primary');
 else if(c.status==='ESCALATED')action=c.flightHold?pill('Flight supervisor needed','red'):btn('Reopen verification','reopen','refresh','btn primary');
 else if(c.status==='AWAITING_CONFIRMATION')action=btn('Partner replies','inbox','radio','btn primary');
 return action;
}
function reviewText(c){
 if(c.status==='VERIFYING')return 'Verify the source location and required service as Intake.';
 if(c.status==='TRIAGE_REVIEW')return 'Clinical review in the exercise. Confirm the '+(c.routeMode==='AIR'?'180 min window and flight authorization.':'100 min window for ground transport.');
 if(c.status==='AWAITING_CONFIRMATION'&&c.committed)return 'Dispatcher approval for route v'+c.pv+'. All assigned partners confirmed.';
 if(c.status==='ESCALATED')return c.escalation?.reason||'Supervisor follow-up required.';
 if(c.status==='REPLAN_REQUIRED')return 'The previous route is no longer valid. Check constraints and replan.';
 if(c.status==='IN_TRANSIT')return c.position?.remaining?'Last checkpoint: '+S.names[c.position?.node]+'. '+duration(c.position?.remaining)+' remaining.':'Destination reached. Record arrival to begin handover.';
 if(c.status==='HANDOVER')return !c.giving?'Delivery by the assigned transport team is pending.':!c.receiving?'Receiving hospital must confirm handover.':'Both parties confirmed. Record the outcome.';
 if(c.status==='APPROVED')return 'Approval recorded. Start before reservations expire.';
 if(c.status==='PLANNING')return c.plans?.length?'Compare alternatives or send the selected route.':'Run the planner to find available partners.';
 return c.status==='CLOSED'?'Two-sided handover complete.':'Waiting for partner replies. Silence never counts as consent.'
}
function stepper(c){
 const at=stepOf(c);if(at===undefined)return '';
 return '<ol class="steps">'+steps.map((s,i)=>'<li class="'+(i<at?'done':i===at?'now':'')+'" '+(i===at?'aria-current="step"':'')+'><i>'+(i<at?icon('check',14).replace('1.85','2.8'):i+1)+'</i>'+s+'</li>').join('')+'</ol>'
}
function planCard(c,p,requests){
 return '<section class="panel manifest"><div class="panelHead"><h2>Transfer plan v'+c.pv+'</h2>'+btn('Compare routes','checks','','text')+'</div><div class="lines">'+p.groups.map(g=>{
  const r=requests.find(x=>x.group===g&&x.rid===p[g]),res=S.resources[p[g]],slot=p.slots[g];
  return '<div class="line">'+icon(glyph[res.kind],25)+'<span><b>'+esc(tasks[g])+'</b><small>'+esc(p[g])+(res.name!==p[g]?', '+esc(res.name):', '+esc(S.names[res.node]))+(slot?'. '+(slot.night?'After hours':'Open hours')+(r?.slot?', '+slotOf(r.slot):''):'')+'</small></span>'+pill(r?words(r.state):'Proposed',!r?'':r.state==='ACCEPTED'?'green':r.state==='PENDING'?'orange':'red')+'</div>'
 }).join('')+'</div><div class="foot">'+btn('Request details','inbox','radio','text')+'</div></section>'
}
function center(c){
 const p=mainPlan(c);
 const facts=p?'<div class="facts">'+[['ETA',p.eta+' min'],['P90',p.p90+' min'],['Distance',p.km+' km'],['Est. cost','¥'+num(p.cost)]].map(([k,v])=>'<span>'+k+'<b>'+v+'</b></span>').join('')+'</div>':'';
 const heading=c.status==='AWAITING_CONFIRMATION'&&c.committed?'Approve route v'+c.pv+'?':todoOf(c);
 return '<section class="panel route" aria-label="Selected case"><div class="routeHead"><h1>'+esc(c.id)+'</h1>'+pill(stateName(c),statusClass(c))+(c.red?pill('Priority','priority'):'')+'<span class="sub">'+esc(c.need||'Service pending')+', '+routeName(c).toLowerCase()+', '+zone(c.node)+(p?' → '+zone(p.dest):'')+' Province</span><div class="buttons">'+(AUTO?'':btn('Details','details','file'))+ib('more','caseMenu','Additional case actions')+'</div></div>'+
 stepper(c)+routeMap(c,p)+'<div class="legend">'+el('<i></i>Ground')+el('<i class="flight"></i>Air')+el('<i class="blocked"></i>Blocked')+el('Training map, not to scale')+'</div>'+
 (c.incident?'<div class="incident">'+icon('alert')+esc(c.incident)+'</div>':'')+facts+(!p?'<div class="inset">'+source(c)+'</div>':'')+
 (!AUTO&&['IN_TRANSIT','AWAITING_CONFIRMATION'].includes(c.status)?'<div class="advance">'+el('Advance exercise clock')+btn('+1 min','advance:60','','btn mini')+btn('+5 min','advance:300','','btn mini')+btn('+15 min','advance:900','','btn mini')+'</div>':'')+
 '<div class="caseAction"><div><b>'+esc(heading)+'</b><span>'+esc(reviewText(c))+'</span></div><div class="buttons">'+(!AUTO&&p&&['IN_TRANSIT','APPROVED','AWAITING_CONFIRMATION','PLANNING'].includes(c.status)?btn('Incident','incident','alert','btn warn'):'')+actionBar(c,p)+'</div></div></section>'
}
function desk(){
 const c=S.detail,p=c&&mainPlan(c);
 return '<div class="workspace">'+(c?center(c):'<section class="panel route">'+msg('No active cases.')+'</section>')+queuePanel()+'</div><div class="pair">'+(p?planCard(c,p,c.requests.filter(r=>r.pv===c.pv&&r.state!=='CANCELLED')):'')+commandFeed()+'</div>'
}

function resourcesRows(){
 const rs=Object.values(S.resources).filter(r=>(!resKind||r.kind===resKind)&&(!resRegion||zone(r.node)===resRegion)&&(!resState||(resState==='ready'?free(r):resState==='used'?r.used>0:!fresh(r)))&&[r.id,r.name,S.names[r.node]].join(' ').toLowerCase().includes(resFilter.toLowerCase()));
 return rs.length?table(['Resource','Type and service','Location','Capacity','Status','Valid until','Action'],rs.map(r=>[
 '<div class="resource">'+icon(glyph[r.kind],25)+'<div><strong>'+esc(r.name)+'</strong>'+(r.name!==r.id?'<small>'+esc(r.id)+'</small>':'')+'</div></div>',
 esc(kinds[r.kind])+(r.kind==='AIRPORT'?'<small>'+(r.opens===r.closes?'24 h':hhmm(r.opens)+'–'+hhmm(r.closes))+' / night '+words(r.night)+'</small>':r.kind==='VOLUNTEER'?'<small>Logistics only</small>':'<small>'+esc(profile(r.mask))+'</small>'),
 esc(S.names[r.node])+'<small>'+zone(r.node)+' Province</small>',r.used+' of '+r.cap+' used<div class="meter"><i style="width:'+Math.min(100,Math.round(100*r.used/Math.max(1,r.cap)))+'%"></i></div>',
 pill(!fresh(r)?'Expired':r.status!=='AVAILABLE'?words(r.status):r.used>=r.cap?'Full':!free(r)?'Needs profile':r.kind==='AIR'&&!r.airClear?'No clearance':['AIR','AIRPORT'].includes(r.kind)&&!r.weather?'Weather hold':'Available',readyClass(r)),
 timeOf(r.expires)+'<small>'+duration(r.expires-S.now)+' left</small>',
 btn('Edit','edit:'+r.id,'','btn mini',r.used||AUTO&&S.playing?'disabled title="Pause the run or release an active assignment first"':'')])).replace('<table>','<table class="resources">'):msg('No matching resources.')
}
function readyClass(r){return free(r)&&!(r.kind==='AIR'&&!r.airClear)&&!(['AIR','AIRPORT'].includes(r.kind)&&!r.weather)?'green':'orange'}
function profile(mask){return mask?[['General',1],['Cardiac',2],['Trauma',4],['Neonatal',8]].filter(([n,x])=>mask&x).map(x=>x[0]).join(', '):'Not verified'}
function hhmm(x){return String(Math.floor(x/60)).padStart(2,'0')+':'+String(x%60).padStart(2,'0')}
function resourcesPage(){
 const rs=Object.values(S.resources);
 return pageHead('Resources',rs.length+' resources, '+rs.filter(fresh).length+' with current data',(!AUTO?btn('Import CSV','import','upload'):'')+btn(AUTO&&S.playing?'Pause to add':'Add resource','add','plus','btn primary'))+
 '<div class="typebar">'+optionsKind().map(([k,v])=>{const own=rs.filter(r=>r.kind===k);return '<button type="button" class="type '+k.toLowerCase()+(resKind===k?' chosen':'')+'" data-a="type:'+k+'" aria-pressed="'+(resKind===k)+'"><span class="row">'+icon(glyph[k],34).replace('1.85','1.3')+'<strong>'+own.length+'</strong></span><b>'+v+'</b><small>'+own.filter(free).length+' with free capacity</small></button>'}).join('')+'</div>'+
 '<section class="panel"><div class="toolbar"><label class="search">'+icon('search',18)+input('resFilter',resFilter,'placeholder="Search by name or ID" aria-label="Search resources"')+'</label>'+select('kindFilter',[['','All types'],...optionsKind()],resKind)+select('regionFilter',[['','All provinces'],...provinces],resRegion)+select('stateFilter',[['','All states'],['ready','Free capacity'],['used','In use'],['stale','Expired']],resState)+'</div><div id="resRows">'+resourcesRows()+'</div></section>'
}
const statusOrder=['VERIFYING','TRIAGE_REVIEW','PLANNING','AWAITING_CONFIRMATION','APPROVED','IN_TRANSIT','HANDOVER','REPLAN_REQUIRED','ESCALATED','CLOSED'];
const caseCols={
 id:['ID',c=>c.id,c=>selectCaseBtn(c.id)],
 priority:['Priority',c=>c.red?0:1,c=>c.red?pill('Priority','priority'):'Standard'],
 status:['Status',c=>statusOrder.indexOf(c.status)+(c.committed?.5:0),c=>pill(stateName(c),statusClass(c))],
 next:['Next action',c=>c.status==='CLOSED'?null:todoOf(c),c=>c.status==='CLOSED'?'—':esc(todoOf(c))],
 service:['Service',c=>c.need,c=>esc(c.need||'Pending')],
 origin:['Origin',c=>S.names[c.node],c=>c.node==null?'Location pending':esc(S.names[c.node])+'<small>'+zone(c.node)+' Province</small>'],
 dest:['Destination',c=>c.dest,c=>esc(c.dest||(c.target==='ANY'?'Other province':c.target+' Province'))],
 transport:['Transport',c=>routeName(c),c=>routeName(c)],
 eta:['ETA',c=>c.eta,c=>c.eta==null?'—':c.eta+' min'],
 cost:['Est. cost',c=>c.cost,c=>c.cost==null?'—':'¥'+num(c.cost)],
 incident:['Disruption',c=>c.incident,c=>c.incident?esc(c.incident):'None'],
 created:['Created',c=>c.created,c=>timeOf(c.created)],
 updated:['Updated',c=>c.updated,c=>timeOf(c.updated)]
};
const defaultCols=['id','priority','status','next','service','origin','dest','transport','eta','updated'];
const savedView=(()=>{try{return JSON.parse(localStorage.getItem('liferelay-case-view'))||{}}catch{return {}}})();
let caseShown=Array.isArray(savedView.cols)?Object.keys(caseCols).filter(k=>k==='id'||savedView.cols.includes(k)):defaultCols.slice(),
    caseSort=Object.hasOwn(caseCols,savedView.sort)?savedView.sort:'priority',caseDesc=savedView.desc===true,colsOpen=false,caseFilter='',casePriority='',caseStatus='open';
function saveView(){try{localStorage.setItem('liferelay-case-view',JSON.stringify({cols:caseShown,sort:caseSort,desc:caseDesc}))}catch{return}}
function sortedCases(){
 const q=caseFilter.trim().toLowerCase(),value=caseCols[caseSort][1];
 return S.cases.filter(c=>(caseStatus===''||(caseStatus==='open'?c.status!=='CLOSED':c.status===caseStatus))&&(!casePriority||(casePriority==='red')===Boolean(c.red))&&
  [c.id,c.need,c.dest,S.names[c.node],c.zone,stateName(c),todoOf(c),routeName(c),c.incident].join(' ').toLowerCase().includes(q)).sort((a,b)=>{
  const x=value(a),y=value(b),tie=a.id.localeCompare(b.id,'en',{numeric:true});
  if(x==null||y==null)return x==null&&y==null?tie:x==null?1:-1;
  const d=typeof x==='number'?x-y:String(x).localeCompare(String(y),'en',{numeric:true});
  return d?(caseDesc?-d:d):tie
 })
}
function caseRows(){
 const rows=sortedCases(),limit=qLimit.table||50;
 const head=caseShown.map(k=>{const on=caseSort===k;return '<th scope="col" aria-sort="'+(on?caseDesc?'descending':'ascending':'none')+'"><button type="button" class="sort'+(on?' on':'')+(on&&!caseDesc?' up':'')+'" data-a="sort:'+k+'">'+caseCols[k][0]+icon('down',14)+'</button></th>'}).join('');
 return '<div class="tablewrap"><table class="caseTable"><thead><tr>'+head+'</tr></thead><tbody>'+rows.slice(0,limit).map(c=>'<tr>'+caseShown.map(k=>'<td>'+caseCols[k][2](c)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'+(rows.length?'':msg('No matching cases.'))+(rows.length>limit?'<div class="foot">'+btn('Show more','more:table')+'</div>':'')
}
function casesPage(){
 const open=S.cases.filter(c=>c.status!=='CLOSED');
 return pageHead('Case queue',open.length+' open, '+open.filter(c=>c.red).length+' priority, '+(S.cases.length-open.length)+' closed')+
 '<section class="panel"><div class="toolbar"><label class="search">'+icon('search',18)+input('caseFilter',caseFilter,'placeholder="Search this queue" aria-label="Search this queue"')+'</label>'+
 select('casePriority',[['','All priorities'],['red','Priority'],['standard','Standard']],casePriority)+
 select('caseStatus',[['open','Open cases'],['','All statuses'],...statusOrder.map(k=>[k,label[k]])],caseStatus)+
 '<div class="columns">'+btn('Columns','columns','layers','btn','aria-expanded="'+colsOpen+'"')+(colsOpen?'<div class="columnMenu" role="group" aria-label="Visible columns">'+Object.entries(caseCols).map(([k,[name]])=>'<label class="check"><input type="checkbox" id="col-'+k+'" data-col="'+k+'" '+(caseShown.includes(k)?'checked':'')+(k==='id'?' disabled':'')+'>'+name+'</label>').join('')+btn('Restore default','colsReset','','text')+'</div>':'')+'</div></div><div id="caseRows">'+caseRows()+'</div></section>'
}
const reviewGroups=[['ESCALATED','Supervisor follow-up','Supervisor','flag'],['REPLAN_REQUIRED','Replan','Dispatcher','refresh'],['TRIAGE_REVIEW','Clinical review','Clinician','pulse'],['AWAITING_CONFIRMATION','Route approval','Dispatcher','check'],['VERIFYING','Source verification','Intake operator','file'],['APPROVED','Ready to start','Dispatcher','play'],['HANDOVER','Handover','Both partners','hospital']];
function ticket(c){
 const complete=c.status!=='VERIFYING'||(c.need&&c.node!=null);
 const context=c.status==='VERIFYING'?(c.source||'No source text'):c.status==='TRIAGE_REVIEW'?reviewText(c):c.status==='AWAITING_CONFIRMATION'?'All partners confirmed for route v'+c.pv+'.':c.status==='ESCALATED'?'Supervisor follow-up required.':reviewLine[c.status];
 const facts=[['Service',c.need||'Unknown'],['Transport',routeName(c)],...(c.eta!=null?[['ETA',c.eta+' min'],['Cost','¥'+num(c.cost)]]:[])];
 return '<article class="ticket"><div class="what"><div class="inline">'+selectCaseBtn(c.id)+(c.red?pill('Priority','priority'):'')+'</div><h3>'+esc(c.node==null?'Unknown origin':S.names[c.node])+' → '+esc(c.dest||(c.target==='ANY'?'Other province':c.target+' Province'))+'</h3><p>'+esc(context)+'</p>'+(c.flags?.length?'<small>'+esc(c.flags.join(', '))+'</small>':'')+(c.incident?'<small class="bad">'+esc(c.incident)+'</small>':'')+'</div><div class="ticketFacts">'+facts.map(([k,v])=>'<span>'+k+'<b>'+esc(v)+'</b></span>').join('')+'</div><div class="buttons">'+
 (!AUTO&&isDecision(c)?btn('Decline','no:'+c.id,'close')+(complete?btn('Confirm','yes:'+c.id,'check','btn primary'):btn('Complete source','source:'+c.id,'file','btn primary')):btn(AUTO?'View case':'Open case','case:'+c.id,'arrow'))+'</div></article>'
}
const reviewLine={REPLAN_REQUIRED:'The previous route is no longer valid.',APPROVED:'Approval recorded. Start before reservations expire.',HANDOVER:'Delivery and receipt need confirmation.'};
function manualRows(){
 const items=S.cases.filter(c=>manual(c)&&(!reviewKind||reviewKind===c.status));
 return reviewGroups.map(([k,name,who,ic])=>{
  const rows=items.filter(c=>c.status===k).sort((a,b)=>Number(b.red)-Number(a.red));
  return rows.length?'<section class="panel decisions"><div class="decisionHead">'+icon(ic,26)+'<h2>'+name+'</h2><span>'+who+'</span><b>'+rows.length+'</b></div>'+rows.map(ticket).join('')+'</section>':''
 }).join('')||'<section class="panel">'+msg('No cases waiting in this view.')+'</section>'
}
function reviewPage(){
 const count=S.cases.filter(manual).length;
 return pageHead('Manual review',count?count+(count===1?' case is':' cases are')+' waiting for a decision':'Nothing is waiting for a decision',select('reviewKind',[['','All actions'],...reviewGroups.map(([k,name])=>[k,name])],reviewKind))+'<div class="stackWide">'+manualRows()+'</div>'
}
function auditRows(){
 let events=S.events.filter(e=>(!logCase||e.case_id===logCase)&&(!logType||e.direction===logType||e.action.includes(logType)||e.outcome===logType)&&[e.case_id,e.note,e.action,e.actor_id,e.request_id,e.clearance,e.seq].join(' ').toLowerCase().includes(auditFilter.toLowerCase()));
 return events.length?table(['Time / #','Case','Event','Actor','Details','Result'],events.map(e=>[timeOf(e.at)+'<small>#'+e.seq+'</small>',e.case_id?selectCaseBtn(e.case_id):'System',btn(esc(words(e.action)),'event:'+e.seq,'','text'),esc(e.actor_id),esc(e.note)+'<small>'+esc(e.request_id||'')+'</small>',pill(e.action==='HANDSHAKE_REJECTED'?'Declined':e.action==='HANDSHAKE_TIMED_OUT'?'Timeout':words(e.outcome),e.outcome==='REJECTED'||['HANDSHAKE_REJECTED','HANDSHAKE_TIMED_OUT'].includes(e.action)?'red':'green')])):msg('No matching events in the latest 300 records.')
}
function audit(){
 return pageHead('Activity log','Latest 300 events. Export for the full record.',btn('Metrics','metrics','insights')+btn('Full CSV','csv','download')+btn('Full JSON','json','download','btn primary'))+'<section class="panel"><div class="toolbar"><label class="search">'+icon('search',18)+input('auditFilter',auditFilter,'placeholder="Search latest 300 events" aria-label="Search events"')+'</label>'+select('logType',[['','All events'],['SEND','Sent'],['RECEIVE','Received'],['TIMEOUT','Timeout'],['INCIDENT','Incidents'],['APPROVAL','Approvals'],['RESOURCE','Resources'],['REJECTED','Rejected']],logType)+select('logCase',[['','All cases'],...S.cases.map(c=>c.id)],logCase)+'</div><div id="auditRows">'+auditRows()+'</div></section>'
}
function render(){
 if(tab!=='home'&&!navs.some(x=>x[0]===tab))tab='desk';
 $('#main').className='main-'+tab+(tab==='home'?' home':'');
 let scroll=['caseList','feed'].map(k=>[k,document.querySelector('#'+k)?.scrollTop||0]);
 const focused=document.activeElement?.matches('button:focus-visible')?document.activeElement.dataset.a:null;
 if(tab==='home')$('#header').innerHTML='';else header();
 $('#main').innerHTML=(tab==='home'?'':notices())+({home,desk,resources:resourcesPage,cases:casesPage,review:reviewPage,audit}[tab])();
 for(const [k,t] of scroll){const item=$('#'+k);if(item)item.scrollTop=t}
 if(focused)Array.from(document.querySelectorAll('button[data-a]')).find(x=>x.dataset.a===focused)?.focus({preventScroll:true});
}
function source(c){
 return '<h3>Source record</h3><p class="raw">'+esc(c.raw||'No source note')+'</p>'+pairs([['Reported location',S.names[c.sourceNode]||'Missing'],['Requested service',c.sourceNeed||'Missing'],['Channel / confidence',c.channel+' / '+c.confidence],['Warnings',c.flags.join(', ')||'None'],['Intent suggestion',c.analysis?c.analysis.intent+' / '+(c.analysis.score??'unscored'):'Manual review'],['Evidence tokens',c.analysis?.evidence?.join(', ')||'None'],['Funding',c.funding?'Review flagged, priority unchanged':'No flag']])
}
function modal(heading,body,submit='',name='',wide=false){
 formSnap={...S.detail,epoch:S.epoch};const node=$('#dialog');node.className=wide?'wide':'';
 node.innerHTML='<form id="work" data-op="'+name+'"><div class="modalhead"><h2>'+esc(heading)+'</h2><button type="button" class="ib" data-a="dismiss" aria-label="Close">'+icon('close')+'</button></div><div class="modalbody">'+body+'</div><div id="formError" role="alert" hidden></div>'+(submit?'<div class="modalfoot"><button type="button" class="btn" data-a="dismiss">Cancel</button><button class="btn primary" type="submit">'+esc(submit)+'</button></div>':'')+'</form>';
 if(!node.open)node.showModal()
}
function resourceForm(r){
 activeR=r?.id||'';const kind=r?.kind||resKind||'AMBULANCE';
 const reply=[['ACCEPTED','Accept'],['REJECTED','Decline'],['TIMED_OUT','No response']];
 const form='<div class="formgrid">'+
 field('Type',select('kind',optionsKind(),kind,r?'disabled':''))+
 field('Unique resource ID',input('rid',r?.id||'','required minlength="2" maxlength="55" pattern="[A-Za-z0-9][A-Za-z0-9_\\-]{1,54}" placeholder="e.g. RES-07" '+(r?'readonly':'')))+
 field('Display name',input('name',r?.name||'','required maxlength="64" placeholder="Training resource"'))+
 field('Location / province',select('node',optionsNode(),r?.node??0))+
 field('Capacity (slots)',input('cap',r?.cap??1,'required type="number" min="0" max="999"'))+
 field('Availability',select('status',[['AVAILABLE','Available'],['UNAVAILABLE','Unavailable'],['UNKNOWN','Unknown']],r?.status))+
 field('Valid for (min)',input('ttl',r?Math.min(10080,Math.max(1,Math.ceil((r.expires-S.now)/60))):1440,'type="number" min="1" max="10080" required'))+
 field('Response delay (s)',input('delay',r?.delay??8,'type="number" min="1" max="120" required'))+
 field('Simulated reply',select('reply',reply,r?.reply),'full')+
 '<div class="full" id="special"><h3>Service capability</h3><div class="buttons">'+check('general','General',true).replace('<input','<input disabled')+[2,4,8].map((x,i)=>check('cap'+x,needs[i+1],(r?.mask||0)&x)).join('')+'</div></div>'+
 '<div class="full formgrid" id="airport">'+field('Opens (UTC+8)',input('opens',hhmm(r?.opens??420),'type="time" required'))+field('Closes (UTC+8)',input('closes',hhmm(r?.closes??1260),'type="time" required'))+field('After-hours duty officer',select('night',reply,r?.night),true)+'<small class="full">Equal times mean 24-hour service. Overnight shifts are supported.</small></div>'+
 '<div class="full" id="flight">'+check('airClear','Simulated airspace clearance',r?.airClear??true)+'<small>Station at the departure airport node to serve its flights.</small></div>'+
 '<div class="full" id="weather">'+check('weather','Weather suitable for flight',r?.weather??true)+'</div><div class="full" id="volInfo">Volunteers support logistics in their province. They cannot replace clinical crews.</div></div>';
 modal(r?'Edit '+r.id:'Add resource',form,r?'Save changes':'Add resource',r?'editResource':'addResource');showKind(kind)
}
function showKind(kind){
 for(const [id,kinds] of [['special',['AMBULANCE','HOSPITAL','AIR']],['airport',['AIRPORT']],['flight',['AIR']],['weather',['AIRPORT','AIR']],['volInfo',['VOLUNTEER']]]){
  const e=$('#'+id);if(e)e.hidden=!kinds.includes(kind);
 }
}
function openDialog(a,arg){
 const c=S.detail,p=mainPlan(c);
 if(a==='add'||a==='edit')return resourceForm(a==='edit'?S.resources[arg]:null);
 if(a==='expandMap')return modal('Route map / '+c.id,routeMap(c,p).replace(/<div class="zoom">.*?<\/div>/,''),'','',true);
 if(a==='new')return modal('New SOS','<div class="formgrid">'+field('Original report','<textarea name="raw" required rows="3" maxlength="1000" placeholder="Use a fictional transfer request"></textarea>',true)+field('Pickup location',select('node',[['','Unknown'],...optionsNode()],10))+field('Service',select('need',[['','Unknown'],...needs],'General'))+field('Destination province',select('target',[['ANY','Any other province'],...provinces],'ANY'))+field('Transport',select('routeMode',[['ROAD','Ground'],['AIR','Inter-province air relay']],'ROAD'))+field('Channel',select('channel',['Phone','Radio','Portal']))+field('Source confidence',select('confidence',['High','Low','Unknown']))+check('red','Priority alert')+check('funding','Funding review')+check('support','Request volunteer support')+check('conflict','Conflicting report')+'</div>','Create case','create');
 if(a==='complete')return modal('Complete source / '+c.id,source(c)+'<div class="formgrid">'+field('Verified location',select('node',[['','Choose location'],...optionsNode()],c.node??'','required'))+field('Verified service',select('need',[['','Choose service'],...needs],c.need??'','required'))+'</div>','Confirm','complete');
 if(a==='settings')return modal('Simulation settings','<div class="stack">'+pairs([['Portal',AUTO?'Automatic':'Dispatch desk'],['Exercise date',new Date((S.now+28800)*1000).toISOString().slice(0,10)],['Current seed',S.seed],['Build','2.0.0'],['Policy',S.rule]])+
 (AUTO?'<p>Seeded incidents follow the exercise clock. Pause to edit resources or step through decisions.</p>':btn(S.randomEvents?'Random incidents on — turn off':'Enable random incidents','random','bolt')+'<small>Applies to new transfers. Already scheduled events stay active.</small>'+btn('Import case or resource CSV','import','upload')+btn('View metrics','metrics','insights'))+
 '<hr>'+field('Seed for a new run',input('seed',S.seed,'type="number" min="0" max="999999" required'))+check('confirm','Reset this portal and remove its current cases and edits. Export first.').replace('<input','<input required')+'</div>','Reset portal','reset');
 if(a==='caseMenu')return modal('Case actions / '+c.id,'<div class="stack">'+btn('Details and history','details','file')+btn('Route checks','checks','layers')+btn('Request ledger','inbox','radio')+btn('Export case JSON','caseJson','download')+btn('View activity','logCase','log')+
 (!AUTO&&c.status==='VERIFYING'?btn('Correct source fields','complete','pin'):'')+
 (!AUTO&&c.status==='TRIAGE_REVIEW'?btn('Adjust simulated time window','window','clock'):'')+
 (!AUTO&&c.status==='PLANNING'&&p?btn('Choose route and reply mode','choose','layers')+btn('Refresh routes','plan','refresh'):'')+
 (!AUTO&&!['CLOSED','HANDOVER','ESCALATED'].includes(c.status)?btn('Escalate to supervisor','escalate','flag'):'')+'</div>');
 if(a==='incident'){
  const flying=c.position?.mode==='AIR'&&c.position?.next?.mode==='AIR';
  const options=Object.entries(faultLabel).filter(([k])=>!flying?(!['weather','airport'].includes(k)||(p.a&&!(c.position?.leg>=3))):['weather','airport','blackout'].includes(k));
  return modal('Report incident / '+c.id,field('Disruption',select('fault',options))+'<p>Invalidate the current approval and release superseded reservations. Replan from the last confirmed pickup or transfer point. A flight already airborne requires supervisor review.</p>','Report incident','incident')
 }
 if(a==='window')return modal('Clinical review / '+c.id,field('Simulated window (minutes)',input('minutes',c.routeMode==='AIR'?180:100,'type="number" min="1" max="360" required'))+'<p>'+esc(routeName(c))+' / '+esc(c.need)+'</p>','Confirm','window');
 if(a==='escalate')return modal('Escalate / '+c.id,field('Reason',select('reason',['Missing information','Safety review','Partner unavailable','Operational exception'])),'Escalate','escalate');
 if(a==='closeCase')return modal('Close / '+c.id,field('Handover outcome',input('note','Both simulated partners confirmed handover.','maxlength="140" required')),'Close case','closeCase');
 if(a==='import')return modal('Import CSV','<div class="stack">'+field('Batch type',select('batchKind',[['case','Cases'],['resource','Resources']]))+field('Batch ID',input('batch','batch-'+Date.now(),'pattern="[A-Za-z0-9_\\-]{1,64}" required'))+field('UTF-8 CSV, up to 1 MiB',input('file','','type="file" accept=".csv" required'))+'<a href="/samples/case_template.csv" download>Case template</a><a href="/samples/resource_template.csv" download>Resource template</a><small>Use fictional D12 entries only. Assign imported resources a service profile using Edit.</small></div>','Validate and import','import');
 if(a==='choose')return modal('Choose a route',field('Available plans',select('idx',c.plans.map((q,i)=>[i,planTitle(q)+' / '+q.eta+' min']),0))+check('step','Simulate each partner reply manually')+(p.groups.length===2?check('hedge','Allow one backup transport request after 8 seconds'):'')+'<p>Review the route again if any partner changes.</p>','Request confirmations','choose');
 if(a==='inbox')return modal('Requests / '+c.id,c.requests.slice().reverse().map(r=>'<article class="record"><div class="row"><strong>'+esc(r.rid)+' / '+esc(r.task)+'</strong>'+pill(words(r.state),r.state==='ACCEPTED'?'green':r.state==='PENDING'?'orange':'red')+'</div><small>'+esc(r.id)+' / sent '+timeOf(r.at)+' / due '+timeOf(r.deadline)+(r.slot?' / slot '+slotOf(r.slot):'')+'</small>'+(r.clearance?'<div>'+esc(r.clearance)+'</div>':'')+(!AUTO&&r.state==='PENDING'&&c.manualPartner?'<div class="buttons">'+btn('Accept','accept:'+r.id,'check')+btn('Decline','reject:'+r.id,'close')+'</div>':'')+'</article>').join('')||msg('No partner requests yet.'));
 if(a==='details')return modal('Case details / '+c.id,source(c)+pairs([['Current checkpoint',S.names[c.position?.node??c.checkpoint??c.node]],['Deadline',utc(c.due)],['Current route',p?planTitle(p):'Pending'],['Custody during relay',c.custody||'—'],['Reviewed by',c.reviewed?.actor],['Authorization',c.approval?.actor],['Approval version',c.approval?.pv],['Delivery',c.giving?.actor],['Receipt',c.receiving?.actor],['Outcome',c.outcome]])+'<h3>Plan history</h3>'+historyHtml(c)+'<h3>Recent activity</h3>'+eventRows(S.timeline.slice(0,20))+btn('Export case JSON','caseJson','download'),'','',true);
 if(a==='checks')return modal('Route checks / '+c.id,'<p>'+num(c.check.feasible||0)+' feasible candidates. Each route must satisfy service, free slots, province and time limits.</p>'+c.plans.map((q,i)=>'<div class="record"><b>'+(i===c.selected?'Selected':'Alternative '+(i+1))+' / '+esc(planTitle(q))+'</b><p>'+q.eta+' min ETA, '+q.p90+' min P90, '+q.km+' km, ¥'+num(q.cost)+', score '+q.score+'</p><small>'+esc(q.legs.map(l=>l.nodes.map(n=>S.names[n]).join(' → ')).join(' / '))+'</small>'+(S.detail.issues?.[i]?pill(words(S.detail.issues[i]),'red'):'')+(!AUTO&&c.status==='PLANNING'?btn('Request route '+(i+1),'send:'+i,'radio','btn mini'):'')+'</div>').join('')+'<h3>Earlier plans</h3>'+historyHtml(c)+'<h3>Exclusions</h3>'+pairs(Object.entries(c.check.rejected||{}).map(([k,v])=>[k,words(v)]))+pairs(Object.entries(c.check.pairReasons||{})),'','',true);
 if(a==='event'){
  const e=[...S.events,...S.traffic].find(x=>x.seq===Number(arg));
  if(!e)return toast('Event no longer in view. Export the full log.');
  return modal('Event #'+e.seq,pairs([['Time',utc(e.at)],['Actor',e.actor_id],['Action',words(e.action)],['Note',e.note],['Outcome',e.outcome],['State',e.to_status],['Version',e.plan_version],['Request',e.request_id],['Clearance',e.clearance],['Event ID',e.event_id]])+(e.case_id&&S.cases.some(x=>x.id===e.case_id)?selectCaseBtn(e.case_id,'Open '+e.case_id):''))
 }
 if(a==='metrics')return modal('Exercise metrics',metrics());
 throw Error('Unknown control.')
}
function planTitle(p){return p.groups.filter(g=>g!=='vol').map(g=>p[g]).join(' → ')+(p.vol?' + '+p.vol:'')}
function historyHtml(c){return c.history.slice().reverse().map(x=>'<div class="record"><b>v'+x.pv+' / '+esc(planTitle(x.plan))+'</b><div>'+esc(x.cause)+'</div><small>'+x.plan.eta+' min / ¥'+num(x.plan.cost)+' / '+(x.approval?'approval withdrawn':'unapproved')+'</small></div>').join('')||'<p>No superseded plans.</p>'}
function eventRows(rows){return rows.map(e=>'<div class="record"><b>'+timeOf(e.at)+' / '+esc(words(e.action))+'</b><div>'+esc(e.note)+'</div></div>').join('')}
function metrics(){
 const rows=S.cases,done=rows.filter(c=>c.closed),times=rows.filter(x=>x.firstCommit).map(c=>c.firstCommit-c.created).sort((a,b)=>a-b);
 function pct(q){if(!times.length)return '—';const k=(times.length-1)*q,i=Math.floor(k);return Math.round(times[i]+(times[Math.ceil(k)]-times[i])*(k-i))+' s'}
 return pairs([['Cases in view',rows.length],['Archived (outside metrics)',S.archived],['First commitments',times.length],['Median / P95 to first commitment',pct(.5)+' / '+pct(.95)],['Closed within window',done.filter(c=>c.closed<=c.due).length+' / '+done.length],['Replacements approved',rows.filter(c=>c.recovered).length],['Latest route cost, closed cases','¥'+num(done.reduce((a,x)=>a+x.cost,0))],...provinces.map(z=>[z+' Province / confirmed',rows.filter(c=>c.zone===z&&c.firstCommit).length+' / '+rows.filter(c=>c.zone===z).length])])+'<p>Training data only. Time is simulated. No patient outcomes are measured.</p>'
}
function errorMessage(e){
 const formError=$('#formError');
 if($('#dialog').open&&formError){formError.textContent=e.message;formError.hidden=false}
 else toast(e.message||String(e),true);
}
function closeSearch(clear){
 searchOpen=false;if(clear){query='';$('#search').value=''}
 $('#results').innerHTML='';
}
function changeTab(next){
 tab=next;history.replaceState(null,'',location.pathname+'#'+tab);render();window.scrollTo(0,0)
}
async function focusCase(id){
 cid=id;following=false;await refresh(true);
 if(S.detail?.id!==id)throw Error('Case outside the current wave. Export the activity log.');
}
async function act(key){
 if(busy||!S)return;
 const [a,k]=key.split(':');
 const close=()=>{if($('#dialog').open)$('#dialog').close()};
 if(a==='dismiss'){close();return}
 if(a==='case'||a==='source'){close();await focusCase(k);if(a==='source')return openDialog('complete');qOpen[groupOf(S.detail)]=true;qMobile=false;changeTab('desk');return}
 if(a==='group'){qOpen[k]=!qOpen[k];render();return}
 if(a==='more'){qLimit[k]=(qLimit[k]||30)+30;render();return}
 if(a==='sort'){caseDesc=caseSort===k&&!caseDesc;caseSort=k;saveView();render();return}
 if(a==='columns'){colsOpen=!colsOpen;render();return}
 if(a==='colsReset'){caseShown=defaultCols.slice();if(!caseShown.includes(caseSort)){caseSort='priority';caseDesc=false}saveView();render();return}
 if(a==='queueToggle'){qMobile=!qMobile;render();return}
 if(a==='find'){resKind='';resRegion='';resState='';resFilter=k;changeTab('resources');return}
 if(a==='type'){resKind=resKind===k?'':k;render();return}
 if(a==='feedCase'){feedCase=!feedCase;render();return}
 if(a==='follow'){following=true;await refresh(true);return}
 if(a==='logCase'||a==='logAll'){logCase=a==='logAll'?'':cid;logType='';auditFilter='';close();changeTab('audit');return}
 if(a==='caseJson'||a==='json'||a==='csv'){
   const fmt=a==='csv'?'csv':'json',one=a==='caseJson';
   const blob=await http('/export?space='+space+'&format='+fmt+(one?'&cid='+encodeURIComponent(cid):''),null,token,true);
   dl(blob,'LifeRelay-'+space+'-'+(one?cid:S.epoch)+'.'+fmt);return
 }
 if(a==='add'&&AUTO&&S.playing)await command('control',{cmd:'pause'});
 if(a==='yes'||a==='no'){
   const c=S.cases.find(x=>x.id===k);if(!c)throw Error('Refresh the case.');
   const r=await command('decision',{yes:a==='yes'},trigger(c),c);
   if(r)toast(k+' / '+(a==='yes'?words(r.status):'Declined and escalated'));
   return
 }
 if(['play','pause','step'].includes(a))return command('control',{cmd:a});
 if(a==='random'){close();await command('randomEvents',{enabled:!S.randomEvents});toast(S.randomEvents?'Random incidents enabled for new journeys.':'New journeys will use manual incidents.');return}
 if(a==='mode')return command('mode',{before:S.mode});
 if(a==='advance')return command('advance',{seconds:Number(k)});
 if(a==='accept'||a==='reject'){close();return command('reply',{request:k,response:a==='accept'?'ACCEPTED':'REJECTED'})}
 if(a==='send'){close();return command('send',{idx:Number(k||0)})}
 if(['give','receive','reopen','start','arrive','plan'].includes(a)){
   close();return command(a,a==='arrive'?{advance:true}:{},a==='give'?'TRANSPORT':a==='receive'?'HOSPITAL':null)
 }
 return openDialog(a,k)
}
async function submit(form){
 const op=form.dataset.op,data=new FormData(form),v=x=>data.get(x),n=x=>Number(v(x)),on=x=>data.has(x);
 if(!op||busy)return;
 const snap=formSnap;
 let request=op,body={},role=null;
 if(op==='create'){
    body={node:v('node')===''?null:n('node'),need:v('need')||null,raw:v('raw'),channel:v('channel'),confidence:v('confidence'),target:v('target'),routeMode:v('routeMode'),red:on('red'),funding:on('funding'),support:on('support'),conflict:on('conflict')};role='INTAKE'
 }else if(op==='complete'){request='decision';body={yes:true,node:n('node'),need:v('need')};role='INTAKE'}
 else if(op==='window'){request='decision';body={yes:true,minutes:n('minutes')};role='CLINICIAN'}
 else if(op==='choose'){request='send';body={idx:n('idx'),step:on('step'),hedge:on('hedge')}}
 else if(op==='closeCase'){request='close';body={note:v('note')}}
 else if(op==='incident')body={fault:v('fault'),autoSend:true};
 else if(op==='escalate')body={reason:v('reason')};
 else if(op==='reset')body={confirm:on('confirm'),seed:n('seed')};
 else if(op==='import'){
    let f=v('file');if(!f||f.size>1048576)throw Error('Select a UTF-8 CSV up to 1 MiB.');
    body={kind:v('batchKind'),batch:v('batch'),text:new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())};
    role=body.kind==='case'?'INTAKE':'DISPATCH'
 }else if(op==='addResource'||op==='editResource'){
    const minutes=x=>{const [h,m]=v(x).split(':');return Number(h)*60+Number(m)};
    const old=S.resources[activeR];
    body={rid:v('rid').trim(),name:v('name').trim(),kind:old?.kind||v('kind'),node:n('node'),mask:1+[2,4,8].reduce((s,x)=>s+(on('cap'+x)?x:0),0),cap:n('cap'),ttl:n('ttl'),delay:n('delay'),status:v('status'),reply:v('reply'),night:v('night'),opens:minutes('opens'),closes:minutes('closes'),weather:on('weather'),airClear:on('airClear'),rev:old?.rev}
 }else throw Error('Unknown form.');
 const result=await command(request,body,role,snap);
 if(!result)return;
 $('#dialog').close();
 if(result.rid){resKind='';resRegion='';resState='';resFilter=result.rid;render();toast(result.rid+' saved. Clear the search to show all resources.')}
 else if(result.report){
    const r=result.report;modal('Import results',pairs([['Batch',r.batch],['Status',r.status],['Accepted',r.ids.length],['Quarantined',r.errors.length]])+r.errors.map(e=>'<p>Line '+e.line+' / '+esc(e.error)+'</p>').join(''))
 }else toast(result.cid?'Created '+result.cid:result.status?words(result.status):'Exercise updated.')
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a]');
 if(searchOpen&&(b||!e.target.closest('.find')))closeSearch(Boolean(b?.closest('.hits')));
 if(colsOpen&&!e.target.closest('.columns')){colsOpen=false;document.querySelector('.columnMenu')?.remove();document.querySelector('[data-a=columns]')?.setAttribute('aria-expanded','false')}
 if(!b)return;
 e.preventDefault();if(!b.disabled)act(b.dataset.a).catch(errorMessage)
});
document.addEventListener('focusin',e=>{if(e.target.id==='search'&&query&&!searchOpen){searchOpen=true;$('#results').innerHTML=searchResults()}});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&searchOpen)closeSearch(false)});
document.addEventListener('submit',e=>{e.preventDefault();submit(e.target).catch(errorMessage)});
document.addEventListener('input',e=>{
 const {id,value}=e.target;
 if(id==='resFilter'){resFilter=value;$('#resRows').innerHTML=resourcesRows()}
 if(id==='search'){query=value;searchOpen=true;$('#results').innerHTML=searchResults()}
 if(id==='caseFilter'){caseFilter=value;$('#caseRows').innerHTML=caseRows()}
 if(id==='auditFilter'){auditFilter=value;$('#auditRows').innerHTML=auditRows()}
});
document.addEventListener('change',e=>{
 const {id,value}=e.target,col=e.target.dataset?.col;
 if(col){
  caseShown=Object.keys(caseCols).filter(k=>k===col?e.target.checked:caseShown.includes(k));
  if(!caseShown.includes(caseSort)){caseSort='priority';caseDesc=false}
  saveView();$('#caseRows').innerHTML=caseRows();return
 }
 switch(id){
 case 'portal':location.href=(value==='auto'?'/automatic':'/')+'#'+tab;return;
 case 'kind':showKind(value);return;
 case 'casePriority':casePriority=value;break;
 case 'caseStatus':caseStatus=value;break;
 case 'reviewKind':reviewKind=value;break;
 case 'kindFilter':resKind=value;break;
 case 'regionFilter':resRegion=value;break;
 case 'stateFilter':resState=value;break;
 case 'feedType':feedType=value;break;
 case 'logType':logType=value;break;
 case 'logCase':logCase=value;break;
 case 'speed':command('control',{cmd:'speed',value:Number(value)}).catch(errorMessage);return;
 default:return
 }
 render()
});
window.addEventListener('hashchange',()=>{tab=location.hash.slice(1)||'desk';if(S){render();window.scrollTo(0,0)}});
refresh(true);setInterval(()=>refresh(),AUTO?400:1200);

