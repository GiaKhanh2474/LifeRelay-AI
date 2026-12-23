// Execute the actual view constructors with durable HTTP-state fixtures, without a browser.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const sample=JSON.parse(fs.readFileSync(0,'utf8'));
let source=fs.readFileSync('web/map.js','utf8')+'\n'+fs.readFileSync('web/app.js','utf8').split('refresh(true);setInterval(')[0];
let counts={states:0,pages:0,dialogs:0};
for(const mode of ['desk','auto']){
 const elements={};
 function bySelector(k){return elements[k]??(elements[k]={open:false,hidden:false,innerHTML:'',showModal(){this.open=true},close(){this.open=false}})}
 const box={location:{pathname:mode==='auto'?'/automatic':'/',hash:''},window:{addEventListener(){}},document:{addEventListener(){},querySelector:bySelector},sample,counts,assert,console,crypto:require('crypto')};
 vm.runInNewContext(source+`
 for(const st of sample.filter(x=>x.space===space)){
   S=st;cid=S.detail.id;const c=S.detail,p=mainPlan(c);
   counts.states++;
   for(const [name] of navs){
    tab=name;render();
    const h=$('#main').innerHTML;
    assert.equal(($('#header').innerHTML.match(/href="#/g)||[]).length,5);
    assert(!h.includes('undefined')&&!h.includes('[object Object]')&&!h.includes('NaN'),name+' '+c.id+' rendered invalid data');
    assert(!h.includes('<script>'));
    if(tab==='desk'){assert(h.includes('Command feed'));assert(h.includes(c.id))}
    counts.pages++;
   }
   const forms=['new','details','complete','settings','caseMenu','escalate','checks','inbox','import','metrics','add','closeCase','window','expandMap'];
   if(p)forms.push('choose','incident');
   for(const name of forms){
      openDialog(name);
      const html=$('#dialog').innerHTML;
      assert(!html.includes('undefined')&&!html.includes('<script>')&&!html.includes('NaN'),name+' '+c.id);
      counts.dialogs++
   }
   for(const kind of Object.keys(kinds)){
      const r=Object.values(S.resources).find(x=>x.kind===kind);assert(r);resourceForm(r);
      assert($('#dialog').innerHTML.includes(r.id));counts.dialogs++
   }
 }`,box);
}
console.log('View contract checks:',JSON.stringify(counts));
