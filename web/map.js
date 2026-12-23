'use strict';
// This drawing is a fictional network. Only links in the D13 grid are routable.
const nodes=[[88,76],[241,97],[402,68],[534,92],[695,63],
 [116,192],[263,164],[375,206],[558,188],[715,164],
 [69,266],[213,256],[393,283],[529,250],[683,273],
 [123,334],[240,361],[365,341],[576,339],[715,355],
 [66,422],[222,444],[421,415],[534,435],[702,420]];
const pathOf=(a,b)=>{
 if(a>b)return pathOf(b,a);
 const [x,y]=nodes[a],[u,v]=nodes[b],d=(((a*19+b*13)%5)-2)*5;
 return 'M'+x+' '+y+' Q'+((x+u)/2+d)+' '+((y+v)/2-d)+' '+u+' '+v;
};
const flightOf=(a,b)=>'M'+nodes[a]+' Q'+((nodes[a][0]+nodes[b][0])/2)+' '+Math.max(8,Math.min(nodes[a][1],nodes[b][1])-145)+' '+nodes[b];
function mapBase(){
 let seed=816;
 function r(){seed=(seed*48271)%2147483647;return seed/2147483647}
 let towns='',green='',grid='',roads='';
 for(let i=0;i<36;i++){
   const x=Math.round(r()*800),y=Math.round(r()*490),s=10+Math.round(r()*65);
   green+='<ellipse cx="'+x+'" cy="'+y+'" rx="'+s+'" ry="'+s*.59+'" transform="rotate('+Math.round(r()*160)+' '+x+' '+y+')" fill="'+(i%2?'#d5e8e1':'#deebe6')+'"/>';
 }
 for(let i=0;i<nodes.length;i++){
  const [x,y]=nodes[i];let blocks='';
  for(let a=-4;a<4;a++)for(let b=-3;b<3;b++){
    if(r()>.87)continue;
    blocks+='<rect x="'+(a*14)+'" y="'+(b*11)+'" rx="1.3" width="'+(8+Math.round(r()*4))+'" height="'+(6+Math.round(r()*3))+'" fill="'+(r()>.6?'#dbe3ee':'#e3e9f2')+'"/>';
  }
  towns+='<g transform="translate('+x+' '+y+') rotate('+Math.floor(r()*60-30)+')"><rect x="-57" y="-35" width="113" height="69" rx="16" fill="#f6f8fc"/>'+blocks+'</g>';
  for(let j of [i+1,i+5])if(j<25&&(j!==i+1||i%5!==4))roads+=pathOf(i,j)+' ';
 }
 for(let i=0;i<25;i++){
  let y=i*23-50;
  grid+='<path d="M-10 '+y+' q175 '+Math.round(r()*110-60)+' 340 28 T810 '+(y-8)+'" fill="none" stroke="white" stroke-opacity=".72" stroke-width="1.7"/>';
 }
 const river='M325 -30 C307 49 200 37 332 146 S300 285 319 318 S419 398 306 504';
 return '<rect width="800" height="490" fill="#e8eef6"/>'+green+grid+towns+
 '<path d="M-20 383 C96 341 181 434 297 368 S407 320 493 346 S674 471 840 385" stroke="#b5dfed" fill="none" stroke-width="12"/>'+
 '<path d="'+river+'" stroke="#acd9ea" stroke-width="25" fill="none"/>'+
 '<path d="M170 -10L184 140 157 255 178 413 158 503 M475 -10L461 100 488 244 462 354 495 510" stroke="#9baea6" stroke-dasharray="5 5" stroke-width="1.75" fill="none"/>'+
 '<path d="'+roads+'" stroke="#c5cfdd" stroke-width="7" fill="none"/><path d="'+roads+'" stroke="white" stroke-width="5" fill="none"/>'+
 '<path d="M-5 464 C80 386 203 422 265 323 S455 91 583 141 S700 88 812 32 M0 125 Q120 151 205 215 T415 270 T685 282 L807 313" stroke="#fff" stroke-width="5" fill="none"/>'+
 '<path d="M-5 464 C80 386 203 422 265 323 S455 91 583 141 S700 88 812 32 M0 125 Q120 151 205 215 T415 270 T685 282 L807 313" stroke="#f0cf8c" stroke-width="2.7" fill="none"/>';
}
const MAP_BASE=mapBase();
const provinceLabels=top=>[['WEST',80],['CENTRAL',320],['EAST',630]].map(([t,x])=>'<text x="'+x+'" y="'+(top+26)+'" text-anchor="middle" fill="#52668a" font-size="13" font-weight="700" letter-spacing="2.5">'+t+'</text>').join('');
function gateMap(){
 const night=[['#e8eef6','#173f86'],['#d5e8e1','#1a4691'],['#deebe6','#1b4994'],['#f6f8fc','#1d4c99'],['#dbe3ee','#2a5bab'],['#e3e9f2','#2655a4'],['#c5cfdd','#2c5dae'],['#f0cf8c','#6f97d8'],['stroke="white"','stroke="#4a7bcb"'],['stroke="#fff"','stroke="#2c5dae"'],['#b5dfed','#123672'],['#acd9ea','#123672'],['#9baea6','#4a74b8']];
 const base=night.reduce((s,[a,b])=>s.replaceAll(a,b),MAP_BASE);
 const arcs=[[7,9],[22,14]].map(([a,b])=>'<path d="'+flightOf(a,b)+'" fill="none" stroke="#fff" stroke-opacity=".85" stroke-width="2" stroke-dasharray="6 6"/>'+[a,b].map(n=>'<circle cx="'+nodes[n][0]+'" cy="'+nodes[n][1]+'" r="6" fill="#fff"/><circle cx="'+nodes[n][0]+'" cy="'+nodes[n][1]+'" r="13" fill="none" stroke="#fff" stroke-opacity=".5"/>').join('')).join('');
 return '<svg class="gateMap" aria-hidden="true" viewBox="0 0 800 490" preserveAspectRatio="xMidYMid slice">'+base+arcs+'</svg>'
}
function mapWindow(points){
 const top=Math.min(...points)-55,bottom=Math.max(...points)+50;
 return top>=100?[100,390]:bottom<=390?[0,390]:[0,490]
}
function routeMap(c,p){
 const highlighted={},marks=[],points=[],tracks=[],closed=[],colors={road:'#12795a',flight:'#2558b8',end:'#c22d20',pickup:'#12795a'};
 function mark(n,kind,caption,col){
   if(n==null)return;
   highlighted[n]=[kind,caption,col];points.push(nodes[n][1]);
 }
 function stroke(d,col,dash=''){
   tracks.push('<path d="'+d+'" stroke="#fff" stroke-width="9" fill="none"/><path d="'+d+'" stroke="'+col+'" stroke-linecap="round" stroke-width="5.5" fill="none" stroke-dasharray="'+dash+'"/>')
 }
 if(p){
   p.legs.forEach((l,i)=>{
     if(l.mode==='AIR'){
       const [a,b]=l.nodes;
       stroke(flightOf(a,b),colors.flight,'9 8');points.push((Math.min(nodes[a][1],nodes[b][1])+Math.max(8,Math.min(nodes[a][1],nodes[b][1])-145))/2);
       mark(a,'air',p.a,colors.flight);mark(b,'air',p.b,colors.flight)
     }else l.nodes.slice(1).forEach((n,j)=>points.push(nodes[n][1])&&stroke(pathOf(l.nodes[j],n),i?colors.road:'#7289a3',i?'':'4 7'))
   });
   if(p.lead.length>1)mark(p.lead[0],'truck',p.t,'#556d89');
   mark(p.dest,'hospital',S.names[p.dest],colors.end)
 }
 const start=c.checkpoint??c.node;
 mark(start,'pin',S.names[start],colors.pickup);
 for(const [a,b] of c.closedRoads||[]){
   closed.push('<path d="'+pathOf(a,b)+'" stroke="#d75d24" stroke-width="5" stroke-dasharray="6 5" fill="none"/>')
 }
 for(let i=0;i<25;i++){
   const [x,y]=nodes[i],v=highlighted[i];
   if(!v){
     marks.push('<circle class="town" cx="'+x+'" cy="'+y+'" r="3.1" fill="#7088ad" stroke="#fff" stroke-width="1.4"/><text class="town" x="'+x+'" y="'+(y+16)+'" text-anchor="middle" font-size="12.8" font-weight="500" fill="#4b5c78" stroke="#f9faf7" stroke-width="3" paint-order="stroke">'+esc(S.names[i])+'</text>');continue
   }
   const [kind,label,col]=v;
   marks.push('<g class="mark" transform="translate('+x+' '+y+')"><circle r="19" fill="'+col+'" stroke="#fff" stroke-width="3"/><g transform="translate(-10 -10)" color="white">'+icon(kind,20)+'</g><text y="'+(y>405?-25:35)+'" text-anchor="middle" font-weight="700" font-size="15" fill="'+col+'" stroke="white" stroke-width="4" paint-order="stroke">'+esc(label)+'</text></g>')
 }
 if(c.position&&p){
    let a=c.position,b=a.next,[x,y]=nodes[a.node],t=b?Math.min(1,(a.elapsed-a.s)/Math.max(1,b.s-a.s)):0;
    if(b&&a.node!==b.node){
      const [u,v]=nodes[b.node],d=(((Math.min(a.node,b.node)*19+Math.max(a.node,b.node)*13)%5)-2)*5;
      const air=a.mode==='AIR',cx=(x+u)/2+(air?0:d),cy=air?Math.max(8,Math.min(y,v)-145):(y+v)/2-d;
      x=(1-t)**2*x+2*(1-t)*t*cx+t*t*u;y=(1-t)**2*y+2*(1-t)*t*cy+t*t*v;
    }
    marks.push('<g transform="translate('+x+' '+y+')"><circle r="26" fill="#152e49" opacity=".15"/><circle r="17" stroke="white" stroke-width="3" fill="#162f48"/><g color="white" transform="translate(-10,-10)">'+icon(a.mode==='AIR'?'air':'truck',20)+'</g></g>')
 }
 const [top,height]=mapWindow(points.length?points:[245]);
 return '<div class="map"><svg class="atlas" role="img" aria-label="Fictional route across West, Central and East provinces" viewBox="0 '+top+' 800 '+height+'" preserveAspectRatio="xMidYMid meet">'+MAP_BASE+provinceLabels(top)+tracks.join('')+closed.join('')+marks.join('')+'</svg><div class="zoom">'+ib('focus','expandMap','Expand route map')+'</div></div>';
}

