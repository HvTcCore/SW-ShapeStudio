'use strict';
const $=id=>document.getElementById(id), canvas=document.querySelector('canvas'), gl=canvas.getContext('webgl2',{antialias:true,preserveDrawingBuffer:true});
const num=id=>Number($(id).value), val=id=>$(id).value;
let bodies=[],model,base,current,missing,selected=-1,anchors=[],before=false,busy=false,loaded=false,filename='',changed=0;
let yaw=-.48,pitch=1.03,zoom=1,pan=[0,0],center=[0,0,0],span=1,lo,hi,vertexCount=0,tex,program;
const display=()=>before?base:current;
const fmt=n=>n.toLocaleString(lang());
const dock=$('logDock'),logRows=$('logRows'),workspace=$('workspace');
const sizes={left:244,right:222,log:200};
const grips=[...workspace.querySelectorAll('.grip')];
const logEntries=[];
let lastDiagnostics='',warnings=0,errors=0,vehicleNumber=0;
function limits(side){
 const width=workspace.clientWidth;
 if(side==='log')return [108,Math.max(108,workspace.clientHeight-412)];
 const other=side==='left'?'right':'left';
 const min=side==='left'?202:180;
 return [min,Math.max(min,width-478-sizes[other])];
}
function layout(){
 for(const grip of grips){
  const key=grip.dataset.side,[min,max]=limits(key);
  sizes[key]=Math.max(min,Math.min(max,sizes[key]));
  workspace.style.setProperty('--'+key+'Size',sizes[key]+'px');
  grip.setAttribute('aria-valuemin',min);
  grip.setAttribute('aria-valuemax',max);
  grip.setAttribute('aria-valuenow',sizes[key]);
 }
}
function rememberLayout(){
 try{localStorage.setItem('panelSizes',JSON.stringify(sizes))}catch{}
}
try{
 const saved=JSON.parse(localStorage.getItem('panelSizes'));
 for(const key of Object.keys(sizes))if(Number.isFinite(saved?.[key]))sizes[key]=saved[key];
}catch{}
new ResizeObserver(layout).observe(workspace);
for(const grip of grips){
 const key=grip.dataset.side,vertical=key==='log',sign=key==='left'?1:-1;
 const position=e=>vertical?e.clientY:e.clientX;
 let origin;
 grip.onpointerdown=e=>{
  if(e.button!==0)return;
  origin=sizes[key]-sign*position(e);
  grip.setPointerCapture(e.pointerId);
 };
 grip.onpointermove=e=>{
  if(!grip.hasPointerCapture(e.pointerId))return;
  const [min,max]=limits(key);
  sizes[key]=Math.max(min,Math.min(max,Math.round(origin+sign*position(e))));layout();
 };
 grip.onlostpointercapture=rememberLayout;
 grip.ondblclick=()=>{
  sizes[key]={left:244,right:222,log:200}[key];layout();rememberLayout();
 };
 grip.onkeydown=e=>{
  const delta=(vertical?{ArrowUp:-1,ArrowDown:1}:{ArrowLeft:-1,ArrowRight:1})[e.key];
  if(!delta)return;
  e.preventDefault();e.stopPropagation();
  sizes[key]+=sign*delta*(e.shiftKey?32:8);layout();rememberLayout();
 };
}
layout();
function toggleLog(open){
 dock.classList.toggle('expanded',open);
 $('logTab').setAttribute('aria-expanded',open);
 if(open)renderLog(true);
}
$('logTab').onclick=()=>toggleLog(!dock.classList.contains('expanded'));
function logCount(){
 $('logCount').textContent=logEntries.length;
 $('warningCount').textContent=warnings?'⚠ '+warnings:'';
 $('errorCount').textContent=errors?'× '+errors:'';
}
function record(level,message,item=null){
 if(logEntries.length===2500){
  const removed=logEntries.shift();
  if(removed.level==='warn')warnings--;
  if(removed.level==='error')errors--;
 }
 logEntries.push({level,message,item,vehicleNumber,time:new Date().toTimeString().slice(0,8)});
 if(level==='warn')warnings++;
 if(level==='error')errors++;
 logCount();
 if(dock.classList.contains('expanded'))scheduleLog();
}
let logFrame=0;
function scheduleLog(){
 if(!logFrame)logFrame=requestAnimationFrame(()=>{
  logFrame=0;
  renderLog(logRows.scrollHeight-logRows.clientHeight-logRows.scrollTop<30);
 });
}
function visibleEntries(){
 const key=val('logLevel'),query=val('logSearch').trim().toLowerCase();
 return logEntries.filter(e=>(!key||key===e.level)&&e.message.toLowerCase().includes(query));
}
function renderLog(end){
 const fragment=document.createDocumentFragment(),top=logRows.scrollTop;
 for(const entry of visibleEntries()){
  const line=document.createElement('div');line.className=entry.level;
  for(const text of [entry.time,entry.level.toUpperCase(),entry.message]){
   const item=document.createElement('span');item.textContent=text;line.append(item);
  }
  if(entry.item&&entry.vehicleNumber===vehicleNumber){
   line.classList.add('locate');line.tabIndex=0;
   line.setAttribute('role','button');line.dataset.help='locateCell';
   line.onclick=()=>{
    if(busy||!model||entry.vehicleNumber!==vehicleNumber)return;
    const match=[...model.approx,...model.unresolved].find(c=>c.uid===entry.item.uid&&c.index===entry.item.index);
    if(!match){status(t(entry.item.point!=null&&!$('fallback').checked?'Включите загрузку тел без определений блоков.':'Выберите весь крафт, чтобы найти блок.'));return}
    const cell=model.owners.indexOf(match.owner);
    if(cell<0)return;
    selected=cell;$('solo').checked=false;
    $('geometry').selectedIndex=1;setFlight(true);refresh();$('jump').click();
    line.blur();
   };
   line.onkeydown=e=>{
    if(e.key==='Enter'||e.key===' '){e.preventDefault();line.click()}
   };
  }
  fragment.append(line);
 }
 logRows.replaceChildren(fragment);
 logRows.scrollTop=end?logRows.scrollHeight:top;
}
$('logLevel').onchange=$('logSearch').oninput=()=>renderLog(false);
$('logClear').onclick=()=>{
 logEntries.length=warnings=errors=0;lastDiagnostics='';logCount();renderLog(false);
};
$('logSave').onclick=()=>{
 const lines=visibleEntries().map(e=>[e.time,e.level.toUpperCase(),e.message].join('  '));
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/plain;charset=utf-8'}));
 a.download='ShapeStudio.log';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
};
function diagnostics(data){
 const unavailable=Object.keys(data.meshes||{}).filter(name=>!data.meshes[name]);
 const key=JSON.stringify([data.ids,data.skipped,data.approx,data.unresolved,unavailable]);
 if(key===lastDiagnostics)return;
 lastDiagnostics=key;
 record('info',filename+' · '+t('Загружено тел')+' '+Object.keys(data.ids).length+'/'+(Object.keys(data.ids).length+data.skipped.length)+' · '+fmt(data.points.length-data.unresolved.length)+' '+t('ячеек'));
 for(const name of unavailable)record('warn',name+' · '+t('Модель недоступна, показана коллизия'));
 for(const reason of data.skipped)record('error',t('Пропущено тело')+' '+diagnostic(reason));
 for(const item of data.unresolved){
  record('warn',t('Тело')+' '+item.uid+' · #'+item.index+' '+item.name+' ('+item.pos.join(', ')+') · '+t('Нет определения блока')+' · '+t('Метка не участвует в расчёте F2 и очистке.'),item);
 }
 for(const item of data.approx){
  const kind=item.methods.includes('proxy')?'Приближённый срез по сетке':'Пересчёт плоскости по матрице';
  record('warn',t('Тело')+' '+item.uid+' · #'+item.index+' '+item.name+' ('+item.pos.join(', ')+') · '+t(kind)+' · r='+item.matrix.join(',')+' t='+item.t,item);
 }
 if(data.approx.length||data.unresolved.length)record('info',t('Приближённая физика')+' · '+(data.approx.length+data.unresolved.length)+' · '+t('Сверьте с F2 после спавна'));
}
window.addEventListener('error',e=>{if(e.message)record('error',e.message+' · '+e.lineno)});
window.addEventListener('unhandledrejection',e=>record('error',String(e.reason)));


const status=(text,error=false)=>{if(error)record('error',diagnostic(text));$('status').textContent=error?diagnostic(text):text;$('status').style.color=error?'#ff9585':''};
function initGL(){
 if(!gl)throw Error(t('Для просмотра модели нужно включить WebGL 2 в браузере'));
 program=gl.createProgram();
 function shader(type,src){
  const s=gl.createShader(type);gl.shaderSource(s,'#version 300 es\n'+src);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
  gl.attachShader(program,s);
 }
 shader(gl.VERTEX_SHADER,`layout(location=0) in vec3 pos;
 layout(location=1) in float id;
 layout(location=2) in float shade;
 uniform vec3 center,rx,ry,rz;
 uniform vec2 scale,pan;
 uniform sampler2D colors;
 uniform bool picking,hideCells;
 uniform float clipNear;
 flat out vec3 col;
 void main(){
  int i=int(id);
  vec4 c=texelFetch(colors,ivec2(i%1024,i/1024),0);
  vec3 v=pos-center;
  vec2 xy=vec2(dot(rx,v),dot(ry,v))*scale;
  float depth=-dot(rz,v);
  if(c.a==0.||(hideCells&&c.a<.75))gl_Position=vec4(3.,3.,3.,1.);
  else if(clipNear>0.){
   const float farZ=8192.;
   float z=depth+2.*clipNear*(depth-farZ)/(farZ-clipNear);
   gl_Position=vec4(xy,z,depth);
  }else gl_Position=vec4(xy+pan,depth/1024.,1.);
  i++;
  col=picking?vec3(i&255,(i>>8)&255,(i>>16)&255)/255.:c.rgb*shade;
 }`);
 shader(gl.FRAGMENT_SHADER,`precision highp float;flat in vec3 col;out vec4 outColor;
 uniform float opacity;
 void main(){outColor=vec4(col,opacity);}`);
 gl.linkProgram(program);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);gl.enable(gl.DEPTH_TEST);gl.disable(gl.DITHER);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
 for(let j=0;j<3;j++){gl.enableVertexAttribArray(j);gl.vertexAttribPointer(j,j?1:3,gl.FLOAT,false,20,[0,12,16][j]);}
 tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
 for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);
}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
// Clip each cube against the physical plane and triangulate the new cap.
function template(cut){
 const n=cut.slice(0,3),k=cut[3],cap=new Map(),vertices=[];
 function face(poly,normal){
  const shade=.78+.20*dot(normal,[-.42,.84,.34])/Math.hypot(...normal);
  for(let i=2;i<poly.length;i++)for(const p of [poly[0],poly[i-1],poly[i]])vertices.push([...p,shade]);
 }
 for(let a=0;a<3;a++)for(const side of [-1,1]){
  const normal=[0,0,0];normal[a]=side;
  const square=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>{
   const p=normal.slice();p[(a+1)%3]=u;p[(a+2)%3]=v;return p;
  });
  if(!cut.length){face(square,normal);continue;}
  const poly=[];
  for(let i=0;i<4;i++){
   const p=square[i],q=square[(i+1)%4],s=dot(n,p)-k,t=dot(n,q)-k;
   if(s<=0)poly.push(p);
   if(!s)cap.set(p.join(),p);
   if(s*t<0){
    const r=p.map((x,j)=>x+(q[j]-x)*s/(s-t));
    poly.push(r);cap.set(r.join(),r);
   }
  }
  face(poly,normal);
 }
 if(cap.size>=3){
  const ps=Array.from(cap.values()),mid=[0,1,2].map(j=>ps.reduce((s,p)=>s+p[j],0)/ps.length);
  const u=cross(n,n[0]||n[1]?[0,0,1]:[1,0,0]),v=cross(n,u);
  const angle=p=>Math.atan2(dot(v,p)-dot(v,mid),dot(u,p)-dot(u,mid));
  face(ps.sort((a,b)=>angle(a)-angle(b)),n);
 }
 return vertices;
}
let visualCount=0,visualOwners=new Set();
function blockMesh(){
 visualOwners=new Set();
 if(!blockView||!model.visuals.length)return [];
 const first=new Map(),templates=new Map(),data=[];
 model.owners.forEach((owner,i)=>{if(!first.has(owner))first.set(owner,i)});
 for(const {owner,center,axes,cut,mesh} of model.visuals){
  const cell=first.get(owner);
  if(cell===undefined)continue;
  let source,indices;
  if(mesh){
   const geometry=model.meshes?.[mesh];
   if(!geometry)continue;
   source=geometry.vertices;indices=geometry.indices;
  }else{
   const key=cut.join();
   if(!templates.has(key))templates.set(key,template(cut));
   source=templates.get(key);
  }
  const vertices=source.map(p=>center.map((x,j)=>x+p[0]*axes[j]+p[1]*axes[j+3]+p[2]*axes[j+6]));
  const point=i=>vertices[indices?indices[i]:i];
  visualOwners.add(owner);
  for(let i=0;i<(indices||vertices).length;i+=3){
   const a=point(i),b=point(i+1),c=point(i+2);
   const normal=cross(b.map((v,j)=>v-a[j]),c.map((v,j)=>v-a[j]));
   const length=Math.hypot(...normal);
   if(!length)continue;
   const shade=.55+.45*Math.abs(dot(normal,[-.42,.84,.34]))/length;
   for(const p of [a,b,c]){
    for(let j=0;j<3;j++){
     lo[j]=Math.min(lo[j],p[j]+.5);hi[j]=Math.max(hi[j],p[j]-.5);
    }
    data.push(...p,cell,shade);
   }
  }
 }
 return data;
}

let voxels,uploaded,markers;
function mesh(){
 if(!gl)return;
 const cache=new Map(),pts=model.points;
 lo=[Infinity,Infinity,Infinity];hi=lo.map(x=>-x);
 let size=0;
 const unknown=new Set(model.unresolved.map(item=>item.point));
 const faces=pts.map((p,i)=>{
  const c=p.slice(3),key=c.join();
  if(!cache.has(key))cache.set(key,template(c));
  for(let j=0;j<3;j++){lo[j]=Math.min(lo[j],p[j]);hi[j]=Math.max(hi[j],p[j])}
  if(unknown.has(i))return [];
  const f=cache.get(key);size+=f.length;return f;
 });
 const visual=blockMesh();
 visualCount=visual.length/5;
 const data=new Float32Array(size*5+visual.length);let t=0;
 data.set(visual,size*5);
 faces.forEach((f,i)=>{
  const p=pts[i];
  for(const a of f){for(let j=0;j<3;j++)data[t++]=p[j]+a[j]*.5;data[t++]=i;data[t++]=a[3]}
 });
 const cube=template([]);
 markers=new Float32Array(5*cube.length*unknown.size);
 let offset=0;
 for(const i of unknown){
  for(const a of cube){
   for(let j=0;j<3;j++)markers[offset++]=pts[i][j]+a[j]*.5;
   markers[offset++]=i;markers[offset++]=a[3];
  }
 }
 voxels=data;uploaded=null;vertexCount=0;
 center=lo.map((x,i)=>(x+hi[i])/2);
 span=Math.hypot(...hi.map((x,i)=>x-lo[i]+1));
 dimensions();
}
function dimensions(){
 $('info').textContent=hi.map((x,i)=>x-lo[i]+1).join(' × ')+'   ·   '+fmt(model.points.length-model.unresolved.length)+' '+t('яч.');
}
let access='locked',scope=null,turn=null,highlight=null;
const pivots=new Set(),excluded=new Set();
function resetScope(){
 scope=null;turn=null;
}
function resetFilter(){
 typeSort=null;
 resetScope();highlight=null;pivots.clear();excluded.clear();
}
function updateFilter(){
 resetScope();
 return view('view');
}
function actionButton(label,fn){
 const b=document.createElement('button');
 b.textContent=t(label);b.disabled=busy;b.onclick=fn;
 return b;
}
async function setAccess(value){
 if(busy)return;
 controls(true);
 try{
  await post('pivot-access',value);
  access=value;pivots.clear();
  await updateFilter();
 }catch(e){status(e.message,true)}finally{controls()}
}
$('safety').onclick=()=>{
 if(access==='locked')$('warning').showModal();
 else setAccess('locked');
};
for(const id of ['vehicle','session']){
 $('allow'+id).onclick=()=>{$('warning').close();setAccess(id)};
}
function category(name){
 if(model.unresolved.some(c=>c.name===name))return 'unknown';
 if(Object.hasOwn(model.pivotTypes,name))return 'pivot';
 if(Object.values(model.pivotTypes).includes(name))return 'child';
 return model.supported.includes(name)?'normal':'unknown';
}
function toggleType(name,on){
 if(category(name)==='pivot'){
  if(on)pivots.add(name);else pivots.delete(name);
 }else{
  if(on)excluded.delete(name);else excluded.add(name);
  if(on&&name.startsWith('trans_'))$('pipes').checked=true;
  if(on&&name==='sign')$('signs').checked=true;
  if(on&&name==='01_block_weight')$('weightBlocks').checked=true;
 }
}
function included(name){
 if(category(name)==='pivot')return pivots.has(name);
 if(excluded.has(name))return false;
 if(name.startsWith('trans_'))return $('pipes').checked;
 if(name==='sign')return $('signs').checked;
 if(name==='01_block_weight')return $('weightBlocks').checked;
 return true;
}
let typeSort=null;
const sortButtons=document.querySelectorAll('.typeHead button');
for(const button of sortButtons){
 const key=button.dataset.sort;
 button.dataset.help=key==='checked'?'typeSelection':'typeSort';
 button.onclick=()=>{
  if(typeSort?.key!==key)typeSort={key,direction:1};
  else if(typeSort.direction===1)typeSort.direction=-1;
  else typeSort=null;
  drawTypes();
 };
}
function compareTypes(a,b){
 const byName=a.name.localeCompare(b.name);
 if(typeSort){
  const {key,direction}=typeSort;
  const diff=key==='name'?byName:a[key]-b[key];
  if(diff)return direction*diff;
 }
 return a.access-b.access||byName;
}
function drawTypes(){
 const rows=new Map(),list=$('typeList');
 list.replaceChildren();
 model.names.forEach((name,i)=>{
  if(!rows.has(name))rows.set(name,[0,0,0]);
  const counts=rows.get(name);
  counts[0]++;if(model.transforms[i][1])counts[1]++;
  if(model.links[i]!=null)counts[2]++;
 });
 for(const button of sortButtons){
  button.dataset.order=button.dataset.sort===typeSort?.key?(typeSort.direction===1?'asc':'desc'):'none';
 }
 const query=val('typeSearch').trim().toLowerCase(),items=[];
 for(const [name,[count,mirrored,paired]] of rows){
  if(!name.toLowerCase().includes(query))continue;
  const kind=category(name);
  let reason='';
  if(kind==='child')reason='Вместе с основанием';
  if(kind==='unknown')reason='Не поддерживается';
  if(kind==='pivot'){
   if(!paired)reason='Нет пары в выборе';
   else if(!model.allowed)reason='Защита включена';
   else if(!$('unmirror').checked)reason='Включите снятие отражений';
  }
  const access=!reason?0:kind==='pivot'?1:kind==='child'?2:3;
  items.push({name,count,mirrored,paired,kind,reason,access,checked:!reason&&included(name)});
 }
 for(const {name,count,mirrored,paired,kind,reason,checked} of items.sort(compareTypes)){
  const row=document.createElement('label'),check=document.createElement('input');
  if(kind==='unknown'){
   row.dataset.help=model.unresolved.some(c=>c.name===name)?'missingType':'unsupportedType';
   row.tabIndex=0;
  }
  check.type='checkbox';
  check.disabled=!!reason;
  check.checked=checked;
  check.onchange=()=>{
   toggleType(name,check.checked);
   if(typeSort?.key==='checked')drawTypes();
  };
  row.append(check);
  for(const text of [name,count,mirrored,t(reason)||(kind==='pivot'?t('Пар')+' '+paired:'')]){
   const cell=document.createElement('span');cell.textContent=text;row.append(cell);
  }
  list.append(row);
 }
 list.parentElement.scrollTop=0;
}
$('filterTypes').onclick=()=>{
 $('typeSearch').value='';drawTypes();$('typeDialog').showModal();
};
$('typeSearch').oninput=drawTypes;
$('typeDialog').onclose=updateFilter;
$('clearScope').onclick=()=>{highlight=null;updateFilter()};
function filterControls(lock){
 $('filterTypes').disabled=$('safety').disabled=lock||!model?.states;
 $('safety').textContent=t(access==='locked'?'Защита включена':access==='session'?'Без защиты до закрытия':'Без защиты для XML');
 $('safety').classList.toggle('unsafe',access!=='locked');
 $('clearScope').hidden=scope===null&&highlight===null;
 $('clearScope').disabled=lock;
 $('scopeName').textContent=scope===null?highlight||'':typeof scope==='string'?scope:'#'+scope+' '+(model?.names[scope]||'');
}
function typeActions(box,owner){
 const name=model.names[owner],kind=category(name),mate=model.links[owner];
 const parent=kind==='child'&&mate!=null?model.names[mate]:name;
 const panel=document.createElement('div');panel.className='typeActions';box.append(panel);
 panel.append(actionButton(highlight===name?'Снять подсветку':'Подсветить тип',()=>{
  highlight=highlight===name?null:name;filterControls(false);detail();paint();
 }));
 if(kind==='unknown'){
  const note=document.createElement('span');
  note.textContent=t('Не поддерживается');note.dataset.help='unsupportedType';
  note.tabIndex=0;panel.append(note);return;
 }
 const pivot=kind!=='normal';
 if(pivot){
  if(mate==null){panel.append(t('Нет пары в выборе'));return}
  panel.append(t('Связан с')+' #'+mate);
  if(!model.allowed){panel.append(t('Защита включена'));return}
  if(!$('unmirror').checked){panel.append(t('Включите снятие отражений'));return}
 }
 function preview(target,angle=null){
  toggleType(parent,true);scope=target;turn=angle;view('view');
 }
 panel.append(actionButton(included(parent)?'Исключить тип':'Включить тип',()=>{
  toggleType(parent,!included(parent));updateFilter();
 }));
 panel.append(actionButton(pivot?'Только эта пара':'Только этот блок',()=>preview(owner)),
              actionButton('Только этот тип',()=>preview(parent)));
 if(pivot){
  const step=delta=>preview(owner,((scope===owner?turn:0)??0)+delta);
  panel.append(actionButton('-90°',()=>step(-1)),actionButton('+90°',()=>step(1)));
 }
}


let blockView=false;
const blockColors={
 locked:['Под защитой',[187,140,109]],
 change:['Можно очистить',[69,212,155]],partial:['Лишние отражения',[61,205,232]],
 applied:['Очищено',[99,150,255]],mirror:['Нужно отражение',[205,159,237]],
 reduced:['3 → 1 отражение',[98,183,255]],mirrored:['С отражением',[239,110,99]],
 custom:['Своя матрица',[244,181,70]],unsupported:['Пропущено',[213,124,236]],
 same:['Нет изменений',[104,125,149]],other:['Вне выбора',[53,65,81]]
};
function blockLegend(){
 const box=$('legend');
 box.replaceChildren();
 if(!blockView||!model?.states)return;
 const counts={};
 for(const state of model.states)counts[state]=(counts[state]||0)+1;
 for(const [key,[name,color]] of Object.entries(blockColors)){
  if(!counts[key])continue;
  const row=document.createElement('div'),dot=document.createElement('i'),value=document.createElement('span');
  dot.style.background='rgb('+color.join(',')+')';
  value.textContent=fmt(counts[key]);row.append(dot,t(name),value);box.append(row);
 }
}
function selectTool(blocks){
 if(busy||blocks===blockView)return;
 blockView=blocks;
 document.body.classList.toggle('blockView',blocks);
 $('physics').classList.toggle('on',!blocks);
 $('blocks').classList.toggle('on',blocks);
 $('blockPanel').hidden=!blocks;
 $('physicsPanel').hidden=blocks;
 $('solo').checked=false;
 controls();
 if(loaded)view('view');
}
$('physics').onclick=()=>selectTool(false);
$('blocks').onclick=()=>selectTool(true);
$('blockPanel').onchange=updateFilter;
function useHulls(){
 return !blockView&&!$('geometry').selectedIndex&&!$('slice').selectedIndex&&$('paint').selectedIndex<4;
}
function uploadGeometry(g){
 const target=useHulls()?g:voxels;
 if(uploaded===target)return;
 let data=voxels;
 if(target===g){
  const vertices=[];
  g.hulls.forEach((h,j)=>{
   if(!h)return;
   const [points,faces]=h;
   for(const [normal,indices] of faces){
    const shade=.78+.20*dot(normal,[-.42,.84,.34]);
    for(let k=2;k<indices.length;k++){
     for(const i of [indices[0],indices[k-1],indices[k]])vertices.push(...points[i],g.low[j],shade);
    }
   }
  });
  data=new Float32Array(vertices);
 }
 if(markers.length){
  const joined=new Float32Array(data.length+markers.length);
  joined.set(data);joined.set(markers,data.length);data=joined;
 }
 uploaded=target;vertexCount=data.length/5;
 gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
}
let flight=null,eye=[0,0,0],clipping=0;
const held=new Set();
function basis(){
 const rx=[Math.cos(yaw),0,Math.sin(yaw)];
 const ry=[-Math.sin(yaw)*Math.sin(pitch),Math.cos(pitch),Math.cos(yaw)*Math.sin(pitch)];
 return [rx,ry,cross(ry,rx)];
}
const focal=1/Math.tan(Math.PI/6);
function flyTo(target,distance){
 const back=basis()[2];
 eye=target.slice(0,3).map((v,i)=>v+distance*back[i]);
 $('near').value=0;
 $('near').oninput();
}
function setFlight(on){
 if(on===!!flight||on&&!model)return;
 held.clear();start=null;
 if(on){
  flight={yaw,pitch,pan,zoom,view:$('camera').selectedIndex,slice:$('slice').selectedIndex,layer:val('layer')};
  const [rx,ry,back]=basis(),w=canvas.clientWidth,h=canvas.clientHeight;
  const scale=Math.min(w,h)*1.77*zoom/span;
  eye=center.map((v,i)=>v+(h*focal*back[i]-pan[0]*w*rx[i]-pan[1]*h*ry[i])/scale);
  $('slice').selectedIndex=0;
  $('camera').selectedIndex=0;
  $('near').value=0;clipping=0;$('depth').textContent='0';
 }else{
  ({yaw,pitch,pan,zoom}=flight);
  $('camera').selectedIndex=flight.view;
  $('slice').selectedIndex=flight.slice;
  $('layer').value=flight.layer;
  flight=null;
 }
 $('fly').classList.toggle('on',on);
 $('fly').setAttribute('aria-pressed',String(on));
 document.body.classList.toggle('flying',on);
 $('layer').disabled=!$('slice').selectedIndex;
 refresh();
}
$('fly').onclick=()=>setFlight(!flight);
$('inside').onclick=()=>flyTo(center,0);
$('jump').onclick=()=>{
 if(selected<0)return;
 const shape=blockView&&val('blockLayers')!=='cells'&&model.visuals.find(s=>s.owner===model.owners[selected]);
 if(!shape)return flyTo(model.points[selected],2.2);
 const aspect=Math.max(1,canvas.height/canvas.width);
 flyTo(shape.center,Math.max(2.2,2.4*aspect*Math.hypot(...shape.axes)));
};
$('near').oninput=()=>{
 clipping=Math.round(Math.max(10,span)*Math.pow(num('near')/100,2)*10)/10;
 $('depth').textContent=fmt(clipping);draw();
};
function moveCamera(right,up,forward){
 const [rx,ry,back]=basis();
 eye=eye.map((v,i)=>v+right*rx[i]+up*ry[i]-forward*back[i]);
 draw();
}
let lastFrame=0,frame=0;
function flyFrame(now){
 frame=0;
 if(!flight||!held.size)return;
 const dt=Math.max(0,Math.min(.06,(now-lastFrame)/1000));
 lastFrame=now;
 const axis=(a,b)=>Number(held.has(a))-Number(held.has(b));
 const x=axis('KeyD','KeyA'),y=axis('KeyE','KeyQ'),z=axis('KeyW','KeyS');
 const length=Math.hypot(x,y,z);
 if(!length)return;
 const step=dt*(held.has('ShiftLeft')||held.has('ShiftRight')?24:6)/length;
 eye[1]+=step*y;
 moveCamera(step*x,0,step*z);
 frame=requestAnimationFrame(flyFrame);
}
window.addEventListener('keydown',e=>{
 if(!(e.target instanceof Element)||document.querySelector('dialog[open]')||e.target.closest('#logDock,.grip'))return;
 if(e.ctrlKey||e.altKey||e.metaKey||!model)return;
 if(e.code==='Escape'){setFlight(false);return}
 if(e.target.matches('input:not([type=range]):not([type=checkbox]),textarea,select,[contenteditable]'))return;
 if(e.code==='KeyF'&&selected>=0){setFlight(true);$('jump').click();return}
 if(!flight)return;
 if(!['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight'].includes(e.code))return;
 held.add(e.code);
 if(!frame){lastFrame=performance.now();frame=requestAnimationFrame(flyFrame)}
});
window.addEventListener('keyup',e=>held.delete(e.code));
window.addEventListener('blur',()=>{held.clear();start=null});
document.addEventListener('visibilitychange',()=>held.clear());
// Map a clicked collision face back to the nearest member cell.
function surfaceCell(id,e,b){
 if(!useHulls()||id<0||id>=model.points.length)return id;
 const g=display(),j=g.labels[id],h=g.hulls[j];
 if(!h)return id;
 const [points,faces]=h;
 const [rx,ry,back]=basis();
 const scale=flight?b.height*focal:Math.min(b.width,b.height)*1.77*zoom/span;
 const x=(2*(e.clientX-b.left)-b.width*(flight?1:1+pan[0]))/scale;
 const y=(b.height*(flight?1:1-pan[1])-2*(e.clientY-b.top))/scale;
 const offset=rx.map((v,i)=>x*v+y*ry[i]);
 const origin=flight?eye:center.map((a,i)=>a+offset[i]);
 const dir=flight?back.map((v,i)=>v-offset[i]):back;
 let t=Infinity;
 for(const [normal,indices] of faces){
  const d=dot(normal,dir);
  if(d>1e-7)t=Math.min(t,(dot(normal,points[indices[0]])-dot(normal,origin))/d);
 }
 const hit=origin.map((a,i)=>a+dir[i]*(t-.001));
 let best=Infinity,cell=id;
 g.labels.forEach((v,i)=>{
  if(v!=j)return;
  const p=model.points[i],dist=(hit[0]-p[0])**2+(hit[1]-p[1])**2+(hit[2]-p[2])**2;
  if(dist<best){best=dist;cell=i}
 });
 return cell;
}
function drawAxes(rx,ry,back,scale){
 const owner=model.owners[selected];
 if(!blockView||model.links?.[owner]==null)return;
 const v=model.points[selected].slice(0,3).map((a,i)=>a-(flight?eye:center)[i]);
 const d=flight?-dot(back,v):1;
 if(flight&&d<=Math.max(.035,clipping))return;
 const x=(1+(flight?0:pan[0])+dot(rx,v)*scale/canvas.width/d)*50;
 const y=(1-(flight?0:pan[1])-dot(ry,v)*scale/canvas.height/d)*50;
 const [r,t]=model.planned[owner]||model.transforms[owner];
 const m=(r??model.defaultMatrix).split(',').map(Number);
 const axes=$('pivotAxes');
 axes.style.left=x+'%';axes.style.top=y+'%';
 axes.innerHTML=['#ff8181','#6ffbc0','#79bcff'].map((color,j)=>{
  const dir=m.slice(3*j,3*j+3),size=t&(1<<j)?-36:36;
  const u=dot(rx,dir)*size,w=-dot(ry,dir)*size;
  if(u*u+w*w<36)return '';
  return '<line x2="'+u+'" y2="'+w+'" stroke="'+color+'" stroke-width="2"/>'+
   '<text x="'+u*1.25+'" y="'+(w*1.25+4)+'" fill="'+color+'">'+'XYZ'[j]+'</text>';
 }).join('');
 axes.style.display='block';
}

function draw(pick=false){
 if(!pick)$('pivotAxes').style.display='none';
 if(!gl||!program)return;
 const w=canvas.width,h=canvas.height;
 gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 if(!vertexCount||!model)return;
 const u=name=>gl.getUniformLocation(program,name);
 const [rx,ry,back]=basis();
 gl.uniform3fv(u('center'),flight?eye:center);gl.uniform3fv(u('rx'),rx);gl.uniform3fv(u('ry'),ry);gl.uniform3fv(u('rz'),back);
 gl.uniform1f(u('clipNear'),flight?Math.max(.035,clipping):0);
 const scale=flight?h*focal:Math.min(w,h)*1.77*zoom/span;
 if(!pick)drawAxes(rx,ry,back,scale);
 gl.uniform2f(u('scale'),scale/w,scale/h);
 gl.uniform2f(u('pan'),pan[0],pan[1]);gl.uniform1i(u('picking'),pick?1:0);
 if(useHulls()){gl.frontFace(gl.CW);gl.enable(gl.CULL_FACE)}
 else gl.disable(gl.CULL_FACE);
 const count=markers.length/5,visual=useHulls()?0:visualCount;
 const solid=vertexCount-count-visual;
 const layer=blockView&&!$('slice').selectedIndex?val('blockLayers'):'cells';
 gl.uniform1f(u('opacity'),1);
 gl.uniform1i(u('hideCells'),layer==='shape'?1:0);
 gl.drawArrays(gl.TRIANGLES,0,solid);
 gl.uniform1i(u('hideCells'),0);
 if(visual&&layer!=='cells'){
  if(!pick&&layer==='both'){
   // Blend only the nearest surface to avoid dark seams through overlapping blocks.
   gl.colorMask(false,false,false,false);
   gl.drawArrays(gl.TRIANGLES,solid,visual);
   gl.colorMask(true,true,true,true);
   gl.depthFunc(gl.EQUAL);
   gl.enable(gl.BLEND);
   gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
   gl.uniform1f(u('opacity'),.42);
  }
  gl.drawArrays(gl.TRIANGLES,solid,visual);
  gl.depthFunc(gl.LESS);
  gl.disable(gl.BLEND);
 }
 if(count){
  gl.disable(gl.CULL_FACE);
  if(!pick){
   gl.enable(gl.BLEND);
   gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
   gl.uniform1f(u('opacity'),.62);
  }
  gl.drawArrays(gl.TRIANGLES,vertexCount-count,count);
  gl.disable(gl.BLEND);
 }
}
function pick(e){
 if(!model||!gl)return;
 const b=canvas.getBoundingClientRect(),data=new Uint8Array(4);
 draw(true);gl.readPixels(Math.floor((e.clientX-b.left)*canvas.width/b.width),canvas.height-1-Math.floor((e.clientY-b.top)*canvas.height/b.height),1,1,gl.RGBA,gl.UNSIGNED_BYTE,data);
 const i=data[0]+256*data[1]+65536*data[2]-1;
 selected=i<model.points.length?surfaceCell(i,e,b):-1;
 if(selected<0)$('solo').checked=false;
 refresh();
}
let start;
canvas.onpointerdown=e=>{document.activeElement.blur();canvas.setPointerCapture(e.pointerId);start=[e.clientX,e.clientY,yaw,pitch,...pan,e.button]};
canvas.oncontextmenu=e=>e.preventDefault();
canvas.onpointermove=e=>{
 if(!start)return;
 const x=e.clientX-start[0],y=e.clientY-start[1];
 if(flight){
  if(start[6]){moveCamera(-x*.015,y*.015,0);start[0]=e.clientX;start[1]=e.clientY;return}
  yaw=start[2]-x*.006;
  pitch=Math.max(-Math.PI/2,Math.min(Math.PI/2,start[3]-y*.006));
 }else if(start[6])pan=[start[4]+x*2/canvas.clientWidth,start[5]-y*2/canvas.clientHeight];
 else{yaw=start[2]+x*.009;pitch=start[3]+y*.009;$('camera').selectedIndex=0}
 draw();
};
canvas.onpointerup=e=>{if(start&&!start[6]&&Math.hypot(e.clientX-start[0],e.clientY-start[1])<4)pick(e);start=null};
canvas.onpointercancel=()=>start=null;
canvas.onwheel=e=>{
 e.preventDefault();
 if(flight){
  const pixels=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?canvas.clientHeight:1);
  moveCamera(0,0,-Math.max(-5,Math.min(5,pixels*.01))*(e.shiftKey?4:1));return;
 }
 const z=Math.max(.35,Math.min(25,zoom*Math.exp(-e.deltaY*.001)));
 pan=[2*e.offsetX/canvas.clientWidth-1,1-2*e.offsetY/canvas.clientHeight].map((x,i)=>x+(pan[i]-x)*z/zoom);
 zoom=z;draw();
};
$('fit').onclick=()=>{setFlight(false);zoom=1;pan=[0,0];draw()};
$('camera').onchange=()=>{
 const view=$('camera').selectedIndex;
 setFlight(false);
 $('camera').selectedIndex=view;
 [yaw,pitch]=[[-2.25,.57],[0,Math.PI/2],[Math.PI,-Math.PI/2],[Math.PI/2,0],[0,0]][$('camera').selectedIndex];
 $('fit').click();
};
new ResizeObserver(()=>{canvas.width=Math.round(canvas.clientWidth*devicePixelRatio);canvas.height=Math.round(canvas.clientHeight*devicePixelRatio);draw()}).observe(canvas);

function stats(g){
 g.sizes=new Uint32Array(g.pairs.length);
 g.low=new Uint32Array(g.pairs.length).fill(4294967295);
 g.labels.forEach((v,i)=>{if(!v)return;g.sizes[v]++;g.low[v]=Math.min(i,g.low[v])});
 g.empty=g.hulls.slice(1).filter(h=>!h).length;
 g.count=g.pairs.length-1;g.alone=0;g.bad=0;g.exact=0;
 for(let j=1;j<=g.count;j++){
  if(g.sizes[j]==1)g.alone++;
  if(!g.pairs[j])g.bad++;else g.exact+=g.sizes[j];
 }
 g.cells=g.labels.length-model.unresolved.length;
 g.ratio=g.cells?100*g.exact/g.cells:0;
 return g;
}
// Adjacent groups need distinct colors, including across vertical seams.
function contacts(points){
 const key=(x,y,z)=>x*1048576+y*1024+z;
 const index=new Map(points.map(([x,y,z],i)=>[key(x,y,z),i]));
 const edges=[];
 points.forEach(([x,y,z],i)=>{
  const k=key(x,y,z);
  for(const step of [1,1024,1048576]){
   const j=index.get(k+step);
   if(j!==undefined)edges.push(i,j);
  }
 });
 return edges;
}
let edges=[];
function colors(g,paired){
 const ids=g.pairs.map((pair,j)=>paired&&pair?Math.min(j,pair):j);
 const near=ids.map(()=>new Set());
 for(let k=0;k<edges.length;k+=2){
  const a=ids[g.labels[edges[k]]],b=ids[g.labels[edges[k+1]]];
  if(a!==b){near[a].add(b);near[b].add(a)}
 }
 const palette=[];
 const bySize=ids.filter((j,i)=>j===i&&i).sort((a,b)=>g.sizes[b]-g.sizes[a]||g.low[a]-g.low[b]);
 for(const j of bySize){
  let best=-1;
  for(let offset=0;offset<20;offset++){
   const h=(g.low[j]+offset)*2.399963;
   const rgb=[0,2.095,4.19].map(x=>Math.round(138+112*Math.cos(x+h)));
   let dist=Infinity;
   for(const b of near[j]){
    const c=palette[b];
    if(c)dist=Math.min(dist,(rgb[0]-c[0])**2+(rgb[1]-c[1])**2+(rgb[2]-c[2])**2);
   }
   if(dist>best){best=dist;palette[j]=rgb}
   if(best>=22000)break;
  }
 }
 return ids.map(j=>palette[j]);
}
function paint(){
 if(!gl||!model)return;
 const g=display(),n=g.labels.length,rows=Math.ceil(n/1024);
 const data=new Uint8Array(4096*rows),mode=$('paint').selectedIndex,axis=$('slice').selectedIndex-1;
 const key=$('paired').checked?'pairedColors':'colors';
 uploadGeometry(g);
 $('blockLayers').disabled=axis>=0;
 $('geometry').disabled=axis>=0||mode>=4;
 $('geometry').options[0].textContent=$('geometry').disabled?t('Ячейки (авто)'):t('Оболочки');
 const palette=g[key]??=colors(g,$('paired').checked);
 const id=g.labels[selected],aids=new Set(anchors),hullMode=useHulls(),marked=new Set(anchors.map(k=>g.labels[k]));
 for(let i=0;i<n;i++){
  const p=model.points[i],j=g.labels[i];
  if(axis>=0&&p[axis]!=num('layer')||$('solo').checked&&selected>=0&&(blockView?model.owners[i]!==model.owners[selected]:id?id!==j:i!==selected))continue;
  if(!j){
   data.set(i===selected?[255,96,80,255]:[255,26,38,255],i*4);
   continue;
  }
  const old=base.labels[i],next=current.labels[i];
  const diff=base.low[old]!=current.low[next]||base.sizes[old]!=current.sizes[next]||current.dirty.has(next);
  let rgb=palette[j];
  if(mode)rgb=[false,!g.pairs[j]&&val('axis')!='none',g.sizes[j]==1,diff,missing.has(i),!g.hulls[j]][mode]?[255,101,76]:[79,107,132];
  if(j==id)rgb=[255,228,134];
  if(aids.has(i)||hullMode&&marked.has(j))rgb=[32,255,193];
  if(blockView&&model.states)rgb=blockColors[model.states[model.owners[i]]][1];
  if(blockView&&model.links?.[model.owners[selected]]===model.owners[i])rgb=[255,206,75];
  if(blockView&&highlight)rgb=model.names[model.owners[i]]===highlight?[255,206,75]:[52,65,84];
  if((i==selected||blockView&&model.owners[i]===model.owners[selected])&&!hullMode)rgb=[255,255,255];
  data.set(rgb,i*4);data[i*4+3]=visualOwners.has(model.owners[i])?128:255;
 }
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1024,rows,0,gl.RGBA,gl.UNSIGNED_BYTE,data);draw();
}
function metrics(){
 $('metrics').innerHTML=[['Фигуры','count'],['Без пары','bad'],['Одиночные','alone'],['Симметрия','ratio']].map(([label,key])=>{
  const off=val('axis')=='none'&&['bad','ratio'].includes(key);
  const a=model&&!off?display()[key]:null,delta=a===null||before?0:a-base[key];
  const change=key=='ratio'?delta.toFixed(2):delta;
  return '<div data-help="'+key+'">'+t(label)+'<strong>'+(a===null?'-':key=='ratio'?a.toFixed(2)+'%':fmt(a))+
   (Number(change)?'<em style="color:'+((key=='ratio'?delta:-delta)>0?'#64e5bf':'#ff967e')+'">'+(delta>0?'+':'')+change+'</em>':'')+'</strong></div>';
 }).join('');
}
function matrixInfo(box,owner){
 const current=model.transforms[owner],initial=model.initial[owner],planned=model.planned[owner];
 const axes=bits=>[...'XYZ'].filter((_,i)=>bits&(1<<i)).join('');
 const panel=document.createElement('div');
 panel.className='transform';
 function row(label,value,tip){
  const line=document.createElement('div'),right=document.createElement('span');
  line.className='kv';line.dataset.help=tip;line.textContent=t(label);
  right.textContent=value;line.append(right);panel.append(line);
 }
 function grid(label,[r,bits]){
  row(label,'t='+bits+(bits?' · '+axes(bits):''),'transform');
  const matrix=document.createElement('div');
  matrix.className='matrix';matrix.dataset.help='matrix';
  for(const n of (r??model.defaultMatrix).split(',')){
   const value=document.createElement('span');
   value.textContent=n.trim();matrix.append(value);
  }
  panel.append(matrix);
  if(r===null){
   const note=document.createElement('div');
   note.className='implicit';note.textContent=t('r по умолчанию');panel.append(note);
  }
 }
 const counts=[initial,current,planned].filter(Boolean).map(v=>axes(v[1]).length);
 row('Отражения',counts.join(' → '),'reflections');
 if(initial)grid('Исходная r',initial);
 grid('Текущая r',current);
 if(planned)grid('После очистки',planned);
 box.append(panel);
}
function detail(){
 const box=$('detail');
 box.textContent=t('Щёлкните по фигуре для диагностики');
 $('jump').disabled=selected<0||!model;
 $('add').disabled=true;
 $('activate').hidden=true;
 if(selected<0||!model)return;
 const g=display(),j=g.labels[selected],p=model.points[selected],owner=model.owners[selected];
 const cell=p.slice(0,3).join(', ');
 const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
 g.labels.forEach((v,i)=>{
  if(v!==j)return;
  for(let k=0;k<3;k++){
   min[k]=Math.min(min[k],model.points[i][k]);max[k]=Math.max(max[k],model.points[i][k]);
  }
 });
 const bounds=min.map((x,k)=>['XYZ'[k],x===max[k]?x:x+' … '+max[k]]);
 const body=model.body[selected];
 box.textContent=model.names[owner];
 if(!j){
  const warning=document.createElement('div'),location=document.createElement('div');
  warning.style.color='#ff8279';
  warning.textContent=t('Нет определения блока')+'. '+t('Метка не участвует в расчёте F2 и очистке.');
  location.textContent=t('Тело')+' '+model.ids[body]+' · vp ('+cell+')';
  box.append(warning,location);matrixInfo(box,owner);
  $('activate').hidden=body===num('body');$('activate').disabled=busy;
  return;
 }
 if(model.approx.some(c=>c.owner===owner)){
  const warning=document.createElement('div');
  warning.style.color='#ffbc64';warning.textContent=t('Приближённая физика');box.append(warning);
 }
 if(blockView&&model.states){
  const [name,rgb]=blockColors[model.states[owner]];
  const line=document.createElement('div');
  line.style.color='rgb('+rgb.join(',')+')';line.textContent=t(name);box.append(line);
 }
 matrixInfo(box,owner);
 if(blockView&&model.states)typeActions(box,owner);
 $('activate').hidden=body===num('body');
 $('activate').disabled=busy;
 for(const [key,value] of [['Тело',model.ids[body]],['X, Y, Z',cell],['Фигура','#'+j],['Ячеек',g.sizes[j]],['Вершин',g.hulls[j]?.[0].length??0],...bounds,['Пара',g.pairs[j]==j?t('Сама'):g.pairs[j]?'#'+g.pairs[j]:'-'],['Тип',p.length>3?t('Срез'):t('Куб')]]){
  const el=document.createElement('div');el.className='kv';el.textContent=t(key);el.dataset.help=key.length===1?'bounds':key;
  const span=document.createElement('span');span.textContent=value;el.append(span);box.append(el);
 }
 $('add').disabled=busy||!model.move.includes(owner)||anchors.some(i=>model.owners[i]==owner)||val('mode')=='global';
}
function refresh(){
 metrics();detail();paint();blockLegend();
 if(!model)return;
 const count=display().count,empty=display().empty;
 $('note').textContent=empty?[t('Оболочек'),count-empty,t('из'),count+'.',t('В режиме «Ячейки» видны также группы без объёма.')].join(' '):t('Физика выбранного тела. В режиме «Ячейки» видна исходная сетка.');
 if($('whole').checked){
  $('note').textContent=t('Поиск и сброс действуют на весь крафт. Точки роста действуют только на активное тело.')+(empty?' '+t('Без оболочки')+' '+empty+'.':'');
 }
 if(blockView)$('note').textContent=t('Цвета показывают состояние блоков. Числа вверху относятся к физическим фигурам.');
 if(model.unresolved.length)$('note').textContent+=' '+t('Без определений')+' · '+model.unresolved.length+'. '+t('Приближённая физика')+'. '+t('См. журнал');
 if(model.approx.length)$('note').textContent+=' '+t('Приближённая физика')+' · '+model.approx.length+'. '+t('См. журнал');
 if(model.skipped.length)$('note').textContent+=' '+t('Пропущены тела')+' '+model.skipped.map(diagnostic).join(', ');
 $('bodyCount').textContent=Object.keys(model.ids).length+' / '+$('body').options.length;
 const g=display(),bins=[1,4,16,64,256,Infinity],counts=bins.map(()=>0);
 for(const size of g.sizes)if(size)counts[bins.findIndex(b=>size<=b)]++;
 $('hist').innerHTML=counts.map((n,i)=>'<div>'+['1','2–4','5–16','17–64','65–256','257+'][i]+'<i style="width:'+100*n/Math.max(1,...counts)+'%"></i>'+n+'</div>').join('')+
 '<p>'+t('Макс.')+' '+fmt(g.sizes.reduce((a,b)=>Math.max(a,b),0))+' '+t('яч.')+'<br>'+t('Среднее')+' '+(g.cells/Math.max(1,g.count)).toFixed(1)+' '+t('яч.')+'<br>'+t('Без отражения')+' '+(val('axis')=='none'?'-':fmt(missing.size))+' '+t('яч.')+'</p>';
}
function showAnchors(){
 $('cnt').textContent=anchors.length;
 $('anchors').textContent=anchors.length?'':t('Выберите ячейку на модели');
 anchors.forEach((i,j)=>{
  const el=document.createElement('button');el.textContent=model.points[i].slice(0,3).join(', ')+'   ×';
  el.disabled=busy;el.onclick=()=>{anchors.splice(j,1);showAnchors();refresh()};$('anchors').append(el);
 });
}
$('add').onclick=()=>{anchors.push(selected);showAnchors();refresh()};
$('paired').onchange=$('solo').onchange=paint;
$('blockLayers').onchange=$('geometry').onchange=$('paint').onchange=paint;
$('slice').onchange=()=>{
 const j=$('slice').selectedIndex-1;
 $('layer').disabled=j<0;
 if(model&&j>=0){$('layer').min=lo[j];$('layer').max=hi[j];$('layer').value=selected>=0?model.points[selected][j]:Math.round(center[j])}
 $('layer').oninput();
};
$('layer').oninput=()=>{$('pos').textContent=$('layer').disabled?'-':val('layer');paint()};
function compare(old){
 before=old;
 [...$('compare').children].forEach((el,i)=>el.classList.toggle('on',i==Number(!old)));
 refresh();
}
[...$('compare').children].forEach((el,i)=>el.onclick=()=>compare(i==0));
function controls(lock=false,running=false){
 busy=lock;
 filterControls(lock);
 $('language').disabled=lock;
 document.querySelectorAll('#left select,#left input,#open,#folder').forEach(el=>el.disabled=lock);
 $('center').disabled=lock||$('auto').checked||val('axis')=='none';
 $('body').disabled=lock||!loaded;
 $('fly').disabled=!model;
 $('whole').disabled=lock||!loaded||$('body').options.length<=1;
 $('save').disabled=$('reset').disabled=lock||!model;
 $('run').disabled=running?false:lock||!model;
 const all=$('whole').checked&&$('body').options.length>1;
 $('budget').textContent=all?t('Попыток/тело'):t('Попытки');
 $('reset').textContent=all?t('Сброс всех'):t('Сброс');
 $('run').textContent=running?t('■ Остановить'):all?t('▶ Запустить все'):t('▶ Запустить');
 $('run').classList.toggle('stop',running);
 $('physics').disabled=$('blocks').disabled=lock;
 $('paired').disabled=blockView;
 $('soloLabel').textContent=t(blockView?'Изолировать блок':'Изолировать фигуру');
 $('pipes').disabled=$('signs').disabled=lock||!$('unmirror').checked;
 $('run').dataset.help=blockView?'applyBlocks':'run';
 $('reset').dataset.help=blockView?'undoBlocks':'reset';
 if(blockView){
  $('reset').textContent=t('Отменить очистку');
  $('reset').disabled=lock||!model?.applied;
  $('run').textContent=t('Применить')+' ('+fmt(model?.pending||0)+')';
  $('run').disabled=lock||!model?.pending;
 }
 blockLegend();
 $('single').disabled=$('unpaired').disabled=lock||val('mode')=='global';
 $('layer').disabled=!model||!$('slice').selectedIndex;$('slice').disabled=!model;
 detail();showAnchors();
}
const profileFields=['trials','weight','unpaired','single'];
$('preset').onchange=()=>{
 const a=[[1000,300,.8,.4],[3500,600,1.5,.3],[3000,0,0,0],[150,100,.5,.25],[1800,150,.6,.35]][$('preset').selectedIndex];
 if(a)a.forEach((v,i)=>$(profileFields[i]).value=v);
};
profileFields.forEach(id=>$(id).oninput=()=>{$('preset').selectedIndex=5});
$('mode').onchange=()=>controls();
async function post(r,body=''){
 const res=await fetch(r,{method:'POST',body});
 if(!res.ok)throw Error((await res.json()).error||t('Ошибка запроса'));
 return res;
}
let releaseTimer;
function showRelease(){
 const link=$('releaseLink');
 if(link.dataset.tag)link.textContent='↑ '+t('Обновление')+' '+link.dataset.tag;
}
async function ping(){
 const data=await (await post('ping')).json();
 if(!busy&&!savingLanguage&&data.language!==lang())setLanguage(data.language);
 clearTimeout(releaseTimer);
 if(data.checking)releaseTimer=setTimeout(()=>ping().catch(()=>{}),1500);
 if(data.buildTag){
  $('buildTag').textContent=data.buildTag;
 }
 if(data.update){
  const link=$('releaseLink');
  link.href=data.update.url;link.dataset.tag=data.update.tag;
  showRelease();link.hidden=false;
 }
 $('path').textContent=data.ok?data.path:t('Укажите папку игры');
 $('path').style.color=data.ok?'':'#ffa585';
}
$('folder').onclick=async()=>{
 controls(true);
 try{await post('folder');await ping();if(loaded)await view('view',true)}
 catch(e){status(e.message,true)}finally{controls()}
};
async function openFile(file){
 if(!file||busy)return;
 controls(true);status(t('Чтение XML...'));record('info',t('Чтение XML...')+' '+file.name);
 try{
  bodies=await (await post('open',file)).json();
  resetFilter();lastDiagnostics='';vehicleNumber++;
  if(access==='session')await post('pivot-access',access);
  else access='locked';
  filename=file.name;$('filename').textContent=filename;
  $('body').replaceChildren(...bodies.map((b,i)=>new Option(bodyLabel(b),i)));
  $('body').selectedIndex=bodies.reduce((a,b,i)=>b.size>bodies[a].size?i:a,0);
  $('whole').checked=bodies.length>1;
  loaded=true;changed=0;
  await view('view',true);
 }catch(e){status(e.message,true)}finally{controls()}
}
$('open').onclick=()=>$('file').click();
$('file').onchange=()=>{openFile($('file').files[0]);$('file').value=''};
document.ondragover=e=>{e.preventDefault();document.body.classList.add('drag')};
document.ondragleave=()=>document.body.classList.remove('drag');
document.ondrop=e=>{e.preventDefault();document.body.classList.remove('drag');openFile(e.dataTransfer.files[0])};
async function view(action,fresh=false){
 if(fresh||action==='restore'){resetScope();highlight=null}
 const run=action=='run';
 if(!loaded)return;
 if(!gl){status(t('Для просмотра модели включите WebGL 2'),true);return;}
 if(fresh){
  setFlight(false);
  model=null;selected=-1;anchors=[];vertexCount=0;draw();
  $('solo').checked=false;$('slice').selectedIndex=0;$('pos').textContent='-';$('paint').selectedIndex=0;
  $('hist').textContent='';$('info').textContent='';$('bodyCount').textContent='';$('empty').hidden=true;metrics();
 }
 controls(true,run);
 try{
  const opts={action,fallback:$('fallback').checked,whole:$('whole').checked,body:num('body'),axis:val('axis'),center:num('center'),autoCenter:$('auto').checked,mode:val('mode'),weight:num('weight'),
   trials:num('trials'),unpaired:num('unpaired'),single_cost:num('single'),seed:num('seed'),anchor:anchors.map(i=>model.points[i].slice(0,3))};
  if(blockView){
   opts.blocks=Object.fromEntries(['cubes','signs','weightBlocks','pipes','unmirror'].map(id=>[id,$(id).checked]));
   Object.assign(opts.blocks,{exclude:[...excluded],pivots:[...pivots],only:scope,turn});
   Object.assign(opts,{trials:1,seed:0,single_cost:0,unpaired:0,weight:0});
  }
  if(run)record('info',t('Оптимизация')+' · '+opts.mode+' · '+opts.trials+' · seed '+opts.seed+' · '+opts.axis);
  if(!Number.isInteger(opts.trials)||opts.trials<1||!Number.isInteger(opts.seed))throw Error(t('Попытки и Seed должны быть целыми числами'));
  if(run&&opts.mode=='global'&&anchors.length)throw Error(t('Для точек роста выберите режим доработки'));
  status(t('Построение физической сетки...'));$('progress').max=opts.trials;$('progress').value=0;
  const reader=(await post('view',JSON.stringify(opts))).body.pipeThrough(new TextDecoderStream()).getReader();
  let buf='',completed=false,jobs=0,total=0;
  for(;;){
   const {done,value}=await reader.read();if(done)break;
   buf+=value;const lines=buf.split('\n');buf=lines.pop();
   for(const line of lines){
    const d=JSON.parse(line);
    if(d.error)throw Error(d.error);
    if(d.model){
     diagnostics(d.model);
     jobs=d.jobs;total=d.total;
     $('progress').max=total||1;
     if(model && model.points.length!==d.model.points.length){fresh=true;selected=-1;anchors=[]}
     const previous=model;
     if(action==='clean')turn=null;
     $('center').value=d.center;model=d.model;if(fresh)edges=contacts(model.points);base=stats(d.base);missing=new Set(d.unmatched);
     if(!fresh&&(action=='clean'||action=='restore')){
      // Rotation can reorder the voxels of a component.
      const remap=i=>i<0?-1:model.points.findIndex((p,k)=>model.owners[k]===previous.owners[i]&&
       p[0]===previous.points[i][0]&&p[1]===previous.points[i][1]&&p[2]===previous.points[i][2]);
      selected=remap(selected);
      anchors=anchors.map(remap).filter(i=>i>=0);
      edges=contacts(model.points);mesh();
     }
     if(!fresh&&!!previous?.states!==!!model.states)mesh();
     if(fresh){mesh();$('camera').selectedIndex=0;$('camera').onchange()}
    }
    if(d.changed!==undefined)changed=d.changed;
    if(d.current){
     current=stats(d.current);current.dirty=new Set();
     current.labels.forEach((v,i)=>{if(base.labels[current.low[v]]!=base.labels[i])current.dirty.add(v)});
     if(d.model)compare(false);else refresh();
    }
    if(d.stage){
     $('progress').value=d.step;
     const target=opts.whole?t('Тело')+' '+d.uid+' ('+d.position+'/'+jobs+') · ':'';
     status(target+(d.stage=='global'?t('Поиск'):t('Доработка'))+' · '+fmt(d.step)+' / '+fmt(total));
    }
    if(d.done){
     completed=true;
     const result=d.stopped?t('Остановлено'):action=='reset'?t('Сброшено'):!run?t('Модель загружена'):
      !jobs?t('Нет тел для оптимизации'):opts.whole?t('Обработано тел')+' '+jobs:t('Готово');
     status(summary(result));
     if(action!=='view'){
      const label={clean:'Применить',restore:'Отменить очистку',reset:'Сброс',run:'Оптимизация'}[action];
      record(d.stopped?'warn':'info',t(label)+' · '+summary(result));
     }
    }
   }
  }
  if(!completed)throw Error(t('Расчёт прерван'));
 }catch(e){status((!$('whole').checked?t('Тело')+' '+bodies[num('body')].id+' · ':'')+e.message,true)}finally{controls()}
}
$('fallback').onchange=$('whole').onchange=()=>view('view',true);
$('body').onchange=()=>{
 anchors=[];
 return view('view',!$('whole').checked||!model||model.skipped.length>0);
};
$('activate').onclick=()=>{
 if(!model||selected<0||busy)return;
 $('body').value=model.body[selected];
 $('body').onchange();
};
$('auto').onchange=$('axis').onchange=$('center').onchange=()=>{controls();view('view',!model)};
function summary(result){
 if(blockView)return t('К изменению')+' '+fmt(model.pending)+' · '+t('Очищено')+' '+fmt(model.applied);
 return result+' · '+t('Переставлено записей')+' '+fmt(changed)+(model.cleaned?' · '+t('Очищено')+' '+fmt(model.cleaned):'');
}
$('reset').onclick=()=>{
 if(blockView)return view('restore');
 anchors=[];view('reset');
};
$('run').onclick=async()=>{
 if(!busy)return view(blockView?'clean':'run');
 $('run').disabled=true;status(t('Остановка...'));await post('stop');
};
$('save').onclick=async()=>{
 const name=filename.replace(/\.xml$/i,'')+' - Studio.xml';
 try{
  const blob=await (await post('export')).blob();
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),10000);status(t('Скачивание началось'));record('info',t('Скачивание началось')+' '+a.download);
 }catch(e){status(e.message,true)}
};
let savingLanguage=false;
const bodyLabel=b=>t('Тело')+' '+b.id+' · '+fmt(b.size);
function setLanguage(code){
 document.documentElement.lang=code;
 $('language').value=code;
 translateLabels();showRelease();
 bodies.forEach((b,i)=>$('body').options[i].textContent=bodyLabel(b));
 controls();
 if(model){
  dimensions();refresh();
  status(summary(t('Модель загружена')));
 }else metrics();
}
$('language').value=lang();
$('language').onchange=async()=>{
 savingLanguage=true;
 const code=val('language');
 setLanguage(code);
 try{await post('language',code);await ping()}
 catch(e){status(e.message,true)}
 finally{savingLanguage=false}
};
metrics();controls();ping().catch(e=>status(e.message,true));
$('exit').onclick=async()=>{
 if(!confirm(t('Остановить сервер Shape Studio для всех вкладок? Несохранённые изменения будут потеряны.')))return;
 try{
  await post('exit');
  clearInterval(heartbeat);
  const notice=document.createElement('dialog');
  notice.textContent=t('Сервер остановлен. Вкладку можно закрыть.');
  notice.oncancel=e=>e.preventDefault();
  document.body.append(notice);
  notice.showModal();
 }catch(e){status(t('Сервер недоступен. Проверьте окно Shape Studio.'),true)}
};
const heartbeat=setInterval(()=>ping().catch(()=>status(t('Сервер недоступен. Перезапустите Shape Studio.'),true)),15000);
try{initGL()}catch(e){status(e.message,true)}
