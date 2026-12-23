// End-to-end protocol test with the shipped JS functions and HTTP server; browser DOM is stubbed.
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
async function run(){
 const base=process.argv[2];
 assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(base));
 const site=await(await fetch(base+'/')).text();
 const nonce=site.match(/name="demo-session" content="(.+?)"/)[1];
 const elements={};
 function bySelector(k){return elements[k]??(elements[k]={content:nonce,hidden:true,innerHTML:'',dataset:{},open:false,showModal(){this.open=true},close(){this.open=false},append(){}})}
 const box={location:{pathname:'/',hash:''},history:{replaceState(){}},document:{hidden:false,querySelector:bySelector,querySelectorAll:()=>[],addEventListener(){},createElement(){return {remove(){}}}},
 window:{addEventListener(){},scrollTo(){}},console,assert,crypto:require('node:crypto'),AbortSignal,setTimeout(){},fetch:(url,o)=>fetch(base+url,o)};
 const sources=['web/map.js','web/app.js'].map(x=>fs.readFileSync(x,'utf8')).join('\n').split('refresh(true);setInterval(')[0];
 await vm.runInNewContext(sources+`
 (async()=>{
  await refresh(true);assert(S&&S.detail.id==='LR-1048');
  assert($('#main').innerHTML.includes('After hours'));
  const run=async(op,data={},role=null)=>{const r=await command(op,data,role);assert(r.ok);assert(isOnline)};
  await act('advance:60');assert(S.detail.committed);assert(Object.keys(S.detail.holds).length===7);
  assert(S.traffic.some(x=>x.direction==='SEND')&&S.traffic.some(x=>x.direction==='RECEIVE'));
  await act('yes:'+cid);await act('start');
  assert(S.detail.status==='IN_TRANSIT');
  for(let i=0;i<10&&S.detail.position.remaining>0;i++)await act('advance:900');
  await act('arrive');await act('give');await act('receive');await run('close',{note:'Both teams confirmed'});
  assert(S.detail.status==='CLOSED');
  await run('create',{node:10,raw:'Transfer request from Westbank',channel:'Radio',need:'Cardiac',red:true},'INTAKE');
  assert(S.detail.status==='VERIFYING');await act('yes:'+cid);assert(S.detail.status==='TRIAGE_REVIEW');await act('yes:'+cid);
  await act('advance:60');assert(S.detail.committed);
  await act('yes:'+cid);await act('start');await act('advance:900');await run('incident',{fault:'vehicle',autoSend:true});
  assert(!S.detail.approval);await act('advance:60');await act('yes:'+cid);await act('start');
  for(let i=0;i<12&&S.detail.position.remaining>0;i++)await act('advance:900');
  await act('arrive');await act('give');await act('receive');await run('close',{note:'Handover recorded'});
  assert(S.detail.status==='CLOSED');assert(S.detail.pv===2);
  await run('mode',{before:'NORMAL'});assert(S.mode==='MANUAL_MODE');
  await run('mode',{before:'MANUAL_MODE'});assert(S.mode==='NORMAL');
  console.log('Client HTTP contract OK: air, dual clearance, volunteer, road, replacement, closure, manual mode.');
 })()`,box);
}
run().catch(e=>{console.error(e);process.exitCode=1});
