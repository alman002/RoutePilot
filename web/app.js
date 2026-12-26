'use strict';
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const node = (tag, attrs={}, txt=null) => {const e=document.createElementNS(NS,tag);for (const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(txt!=null)e.textContent=txt;return e;};
let data=null, presets=[], frame=0, timer=null, editing=false, pending=false, draft=[], floorName='Warehouse A';
const labels=['Warehouse A','Warehouse B','Warehouse C'];
function stop(){clearInterval(timer);timer=null;$('play').textContent='▶ Play replay';}
function updateControls(){for(const id of ['play','step','reset','seek','policy'])$(id).disabled=pending||editing||!data;
 $('edit').disabled=pending||!data;$('layout').disabled=pending;$('apply').disabled=pending;}
function replay(){return data.replays[$('policy').value];}
function paint(){
 if(!data)return; const rows=editing?draft:data.rows, r=replay(), f=r.frames[frame];
 const svg=node('svg',{viewBox:'0 0 484 329',role:'group','aria-label':editing?'Select a shelf or floor tile to toggle':'Warehouse with cart at row '+(f.at[0]+1)+', column '+(f.at[1]+1)});
 const T=43,X=30,Y=20, pt=(row,col)=>[X+col*T+T/2,Y+row*T+T/2];
 const t=(x,y,s,fill='#9eb59e',size=9)=>node('text',{x,y,fill,'text-anchor':'middle','font-size':size,'font-family':'monospace'},s);
 for(let c=0;c<10;c++)svg.append(t(pt(0,c)[0],12,String(c+1).padStart(2,'0')));
 rows.forEach((row,i)=>{svg.append(t(12,pt(i,0)[1]+3,String.fromCharCode(65+i)));Array.from(row).forEach((ch,j)=>{
   const x=X+j*T,y=Y+i*T,[cx,cy]=pt(i,j),g=node('g');
   g.append(node('rect',{x:x+1,y:y+1,width:T-2,height:T-2,rx:3,fill:ch==='#'?'#465e4e':'#203529',stroke:ch==='#'?'#69816e':'#354c3b'}));
   if(ch==='#'){for(const dy of [10,20,30])g.append(node('path',{d:'M '+(x+7)+' '+(y+dy)+' h 27',stroke:'#78907d','stroke-width':2}));}
   if(ch==='P'){g.append(node('rect',{x:cx-10,y:cy-10,width:20,height:20,rx:3,fill:'#4c432a',stroke:'#f1c66e','stroke-width':2}));g.append(t(cx,cy+4,'P','#ffdc97',12));}
   if(ch==='D'){g.append(node('rect',{x:x+6,y:y+6,width:T-12,height:T-12,rx:4,fill:'none',stroke:'#b9e490','stroke-width':2,'stroke-dasharray':'4 3'}));g.append(t(cx,cy+4,'D','#ceeca9',13));}
   if(ch==='S')g.append(t(cx,cy+4,'S','#9db6a4',14));
   if(editing&&(ch==='.'||ch==='#')){
     g.setAttribute('class','cell');g.setAttribute('role','button');g.setAttribute('tabindex','0');g.setAttribute('aria-label','Toggle '+String.fromCharCode(65+i)+(j+1)+' '+(ch==='#'?'shelf':'floor'));
     const toggle=()=>{draft[i]=draft[i].slice(0,j)+(ch==='#'?'.':'#')+draft[i].slice(j+1);paint();$('board').querySelectorAll('[role=button]')[Array.from(svg.querySelectorAll('[role=button]')).indexOf(g)]?.focus();};
     g.addEventListener('click',toggle);g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle();}});
   }svg.append(g);
 });});
 if(!editing){
   svg.append(node('polyline',{points:r.frames.slice(0,frame+1).map(a=>pt(...a.at).join(',')).join(' '),fill:'none',stroke:'#b6e977','stroke-width':3,'stroke-linecap':'round','stroke-linejoin':'round','stroke-dasharray':'4 5',opacity:.85}));
   const [x,y]=pt(...f.at);svg.append(node('circle',{cx:x,cy:y,r:14,fill:'#263c2b',stroke:'#c9f888','stroke-width':2}));
   svg.append(node('rect',{x:x-8,y:y-8,width:16,height:16,rx:4,fill:'#bbee72'}));svg.append(node('circle',{cx:x,cy:y,r:f.loaded?4:2,fill:f.loaded?'#61471d':'#273b27'}));
 }
 $('board').replaceChildren(svg);$('floorLabel').textContent=floorName;
 $('steps').textContent=r.steps;$('gap').textContent=r.excessSteps==null?'n/a':('+'+r.excessSteps);
 $('seek').max=r.steps;$('seek').value=frame;$('seek').setAttribute('aria-valuetext','Frame '+frame+' of '+r.steps);
 const ev={start:'At loading bay',move:f.action?'Move '+f.action:'Move',pickup:'Parcel collected',deliver:'Delivered to dock',collision:'Blocked by shelf or edge'}[f.event];
 $('event').textContent=editing?'Editing floor':(frame+'/'+r.steps+' · '+ev+(frame===r.steps&&!r.success?' · timeout':''));
}
function chart(){const s=$('chart'),h=data.curve,lo=Math.min(...h.map(d=>d.meanReturn)),hi=Math.max(...h.map(d=>d.meanReturn));s.replaceChildren();
 const scale=d=>72-59*(d.meanReturn-lo)/Math.max(hi-lo,1);
 [0,.5,1].forEach(z=>{const y=72-z*59;s.append(node('path',{d:'M 35 '+y+' H 318',stroke:'#c9d2bf','stroke-dasharray':'3 4'}));s.append(node('text',{x:1,y:y+3,fill:'#65705e','font-size':9},Math.round(lo+(hi-lo)*z)));});
 const pts=h.map((d,i)=>(35+i*281/Math.max(1,h.length-1))+','+scale(d)).join(' ');s.append(node('polyline',{points:pts,stroke:'#668e37','stroke-width':2.6,fill:'none','stroke-linejoin':'round'}));$('episodes').textContent=data.episodes;
 s.setAttribute('aria-label','Mean episode return: '+h[0].meanReturn+' first block, '+h[h.length-1].meanReturn+' last block.');}
async function loadFloor(rows,name){
 stop();pending=true;updateControls();$('event').textContent='Training this controller…';
 try{const res=await fetch('/api/train',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rows})});
 const dto=await res.json();if(!res.ok)throw Error(dto.error||'Training failed.');
 data=dto;floorName=name;editing=false;frame=0;$('edit').textContent='Edit shelves';$('apply').hidden=true;
 $('editHelp').textContent='Change a shelf to train a new policy.';paint();chart();
 }catch(e){$('event').textContent=e.message;$('editHelp').textContent=e.message;}
 finally{pending=false;updateControls();}}
$('play').onclick=()=>{if(timer){stop();return;}if(frame===replay().steps)frame=0;paint();$('play').textContent='Ⅱ Pause';timer=setInterval(()=>{frame++;paint();if(frame===replay().steps)stop();},240);};
$('step').onclick=()=>{stop();frame=Math.min(frame+1,replay().steps);paint();};
$('reset').onclick=()=>{stop();frame=0;paint();};
$('seek').oninput=()=>{stop();frame=Number($('seek').value);paint();};
$('policy').onchange=()=>{stop();frame=0;paint();};
$('layout').onchange=()=>{const i=Number($('layout').value);loadFloor(presets[i].rows,labels[i]);};
$('edit').onclick=()=>{stop();editing=!editing;draft=[...data.rows];$('edit').textContent=editing?'Cancel edits':'Edit shelves';$('apply').hidden=!editing;
 $('editHelp').textContent=editing?'Select a tile to add or remove a shelf.':'Change a shelf to train a new policy.';updateControls();paint();};
$('apply').onclick=()=>loadFloor(draft,'Custom floor');
async function boot(){updateControls();try{const res=await fetch('/api/presets');if(!res.ok)throw Error('Cannot load layouts.');presets=await res.json();$('layout').replaceChildren(...presets.map((p,i)=>new Option('Floor '+String.fromCharCode(65+i)+' · s'+p.seed,i)));await loadFloor(presets[0].rows,labels[0]);}catch(e){$('event').textContent=e.message;}}
boot();
