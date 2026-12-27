// Runs inside the desktop editor. All assets are local. The active page is scanned before edits.
const page=figma.currentPage;
const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
const paint=h=>[{type:'SOLID',color:rgb(h)}];
const clean=s=>s.toLowerCase().replace(/[^a-z0-9]/g,'');
const problems=[];
let created=0,checked=0;
function dim(n){return n.type==='FRAME' && ((Math.abs(n.width-390)<4 && Math.abs(n.height-844)<6)||(Math.abs(n.width-1440)<4 && Math.abs(n.height-900)<6))}
function inspect(){
 const found={},extras=[],unknown=[];
 for(const n of page.findAll(n=>n.type==='FRAME'&&n.width>=340&&n.width<=450&&n.height>=640&&!dim(n))){
  if(n.parent===page||n.parent.type==='SECTION')unknown.push(n.name+' '+n.id)
 }
 const candidates=page.findAll(dim);
 for(const node of candidates){
  let content=[];
  function walk(n){if(n!==node&&dim(n))return;if(n.type==='TEXT')content.push(clean(n.characters));else if('children'in n)n.children.forEach(walk)}
  walk(node);
  const match=s=>content.some(t=>t.includes(clean(s)));
  const def=spec.find(s=>s.name===node.name)||spec.find(s=>s.mobile===(node.width<500)&&s.markers.some(a=>a==="Household income"?content.includes(clean(a)):match(a)));
  const key=match('Screen flow and interaction states')?'00 — Workflow map':def?def.name:null;
  if(!key){if(node.width<500||match('SchemeSaathi'))unknown.push(node.name+' '+node.id);continue}
  if(!found[key])found[key]=[];
  found[key].push(node)
 }
 const nodes={};
 for(const key of Object.keys(found)){
  const list=found[key].sort((a,b)=>rank(b,key)-rank(a,key));
  nodes[key]=list[0];extras.push(...list.slice(1).map(n=>({node:n,key})));
 }
 const missing=spec.filter(s=>!nodes[s.name]);
 const blockers=missing.filter(s=>!s.mobile||!layers[s.key]).map(s=>s.name);
 if(unknown.length&&missing.length)blockers.push('Unidentified screens: '+unknown.join(', '));
 if(!nodes['01 — Home — Desktop']||!nodes['01 — Home — Mobile'])blockers.push('Open the original SchemeSaathi page first.');
 return {nodes,extras,missing,blockers}
}
function rank(n,k){return (n.name===k?10:0)+(n.parent===page?5:0)+(n.visible?1:0)}
function place(n,x,y){n.x=x;n.y=y;return n}
function makeText(dest,x,y,s,size,bold,c,align){
 const t=figma.createText();dest.appendChild(t);t.fontName={family:'Arial',style:bold?'Bold':'Regular'};t.fontSize=size;t.characters=s;t.fills=paint(c);t.name=s;
 return place(t,x-(align==='middle'?t.width/2:align==='end'?t.width:0),y-size*.91)
}
function draw(dest,a){
 let n;
 if(a[0]==='t')return makeText(dest,...a.slice(1));
 if(a[0]==='r'){
  n=figma.createRectangle();dest.appendChild(n);n.resize(a[3],a[4]);n.fills=paint(a[5]);n.cornerRadius=a[6];if(a[7])n.strokes=paint(a[7]);n.name='Surface';return place(n,a[1],a[2])
 }
 const svg='<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844"><path stroke="'+a[2]+'" fill="none" stroke-width="'+a[3]+'" stroke-linejoin="round" stroke-linecap="round" d="'+a[1]+'"/></svg>';
 const wrapper=figma.createNodeFromSvg(svg);n=wrapper.children[0];const x=n.x,y=n.y;dest.appendChild(n);place(n,x,y);n.name='Icon';wrapper.remove();return n
}
const masters={};
function mobile(s,ox,oy){
 const f=figma.createFrame();f.name=s.name;f.resize(390,844);f.fills=paint('#F7F8F5');
 for(const [part,items] of layers[s.key]){
  let target=f,shared=['AppHeader','Primary / Continue','Link / Skip for now'].includes(part);
  if(shared){
   const k='SchemeSaathi / '+part;
   let master=masters[k]||page.children.find(n=>n.type==='COMPONENT'&&n.name===k);
   if(!master){
    master=figma.createComponent();master.name=k;master.fills=[];master.resize(part==='AppHeader'?390:342,part==='AppHeader'?72:52);
    place(master,ox+Object.keys(masters).length*480,oy);
    for(const item of items){
     const child=draw(master,item);
     if(part!=='AppHeader')place(child,child.x-24,child.y-(part==='Primary / Continue'?682:744))
    }
   }
   masters[k]=master;const inst=master.createInstance();f.appendChild(inst);inst.name=part;
   place(inst,part==='AppHeader'?0:24,part==='AppHeader'?0:part==='Primary / Continue'?682:744)
  }else{
   const children=items.map(a=>draw(target,a));
   if(children.length)figma.group(children,f).name=part;
  }
 }
 created++;return f
}
async function adjust(f,s){
 const texts=f.findAll(n=>n.type==='TEXT');
 const lookup=a=>texts.find(t=>t.characters.trim()===a);
 async function change(old,value){
  let t=lookup(old);if(!t)return;
  for(const font of t.getRangeAllFontNames(0,t.characters.length))await figma.loadFontAsync(font);
  t.characters=value;t.name=value;return t
 }
 if(s.num===1&&!lookup('Sign in')) makeText(f,s.mobile?310:1025,s.mobile?755:45,'Sign in',15,1,'#126B5A','start');
 if(s.num===8&&s.mobile&&!lookup('Review my answers')){
  const t=await change('Example content · confirm requirements officially','Review my answers');
  if(t){t.fontSize=15;t.fills=paint('#126B5A')}
 }
 if(s.mobile)return;
 if(s.num===2){
  if(await change('Step 1 of 3','Step 1 of 4')){
   const inc=await change('Income range','Income');if(inc)inc.x-=180;
   const about=lookup('About you');if(about)about.x-=140;
   const bar=f.findOne(n=>Math.abs(n.width-270)<1&&Math.abs(n.height-5)<1);
   if(bar)bar.resize(202,5);makeText(f,1253,230,'Review',12,0,'#52655B','start');
  }
 }
 if(s.num===5){
  const skip=lookup('Skip for now');if(skip)skip.visible=false;
  for(const [text,x,w,prior] of [['Clear answers',145,160,115],['See possible matches',1075,220,100]]){
   const button=f.findOne(n=>Math.abs(n.width-prior)<1&&Math.abs(n.height-48)<1&&n.y>700);
   const label=lookup(text);
   if(button&&label){button.resize(w,48);button.x=x;label.x=x+(w-label.width)/2}
  }
 }
 if(s.num===7){
  await change('3','4');
  for(const group of f.findAll(n=>n.type==='GROUP'&&Math.abs(n.width-600)<2&&n.height>245&&n.height<260)){
   const top=group.absoluteTransform[1][2]-f.absoluteTransform[1][2];
   if(top<500)group.y-=10;
   for(const n of group.children){
    if(n.height===211&&n.width===600)n.resize(600,232);
    const relative=n.absoluteTransform[1][2]-group.absoluteTransform[1][2];if(relative>=210&&relative<252){n.y-=15;if(n.height===38)n.resize(n.width,30)}
   }
  }
 }
 if(s.num===10||s.num===11){
  const caption=texts.find(t=>/^(Try changing a filter|Your answers are still here)/.test(t.characters));
  if(caption)caption.x=720-caption.width/2;
 }
}
async function wire(n,to,timed){
 const label=n.name+' → '+to.name;
 try{
  if(typeof n.createInteractionAsync==='function'){
   const current=await n.getInteractionsAsync();
   const trigger=timed?{type:'AFTER_DELAY',delay:1.5}:{type:'ON_CLICK'};
   if(!current.some(i=>i.trigger.type===trigger.type))await n.createInteractionAsync({trigger,actions:[{type:'NAVIGATE_TO',destinationId:to.id,transition:null}]});
   if(!(await n.getInteractionsAsync()).some(i=>i.trigger.type===trigger.type&&i.actions.some(a=>a.destinationId===to.id)))throw Error('Check existing interaction');
  }else{
   // Public Figma Desktop plugin API, for editors using the standard desktop typings.
   const trigger=timed?{type:'AFTER_TIMEOUT',timeout:1.5}:{type:'ON_CLICK'};
   const current=n.reactions;
   if(!current.some(i=>i.trigger&&i.trigger.type===trigger.type)){
    await n.setReactionsAsync([...current,{trigger,actions:[{type:'NODE',navigation:'NAVIGATE',destinationId:to.id,transition:null,preserveScrollPosition:false}]}]);
   }
   if(!n.reactions.some(i=>i.trigger&&i.trigger.type===trigger.type&&(i.actions||[i.action]).some(a=>a&&a.destinationId===to.id)))throw Error('Check existing interaction');
  }
  checked++
 }catch(e){problems.push(label+' — '+String(e))}
}
async function apply(){
 const {nodes,extras,missing,blockers}=inspect();
 if(blockers.length)throw Error('Resolve before importing: '+blockers.join(', '));
 await Promise.all(['Bold','Regular'].map(style=>figma.loadFontAsync({family:'Arial',style})));
 const map=nodes['00 — Workflow map'];
 const own=Object.values(nodes).concat(extras.map(p=>p.node));
 for(const n of own)if(n.parent!==page)page.appendChild(n);
 const other=page.children.filter(n=>!own.includes(n)&&!n.name.startsWith('SchemeSaathi / '));
 const ox=Math.max(0,...other.map(n=>n.x+n.width+250)),oy=0;
 for(const s of missing)nodes[s.name]=mobile(s,ox,oy+6370);
 for(const [i,p] of extras.entries()){
  p.node.name='Review copy '+(i+1)+' / '+p.key;place(p.node,ox+(i%5)*1600,oy+6800+Math.floor(i/5)*1050)
 }
 if(map){
  map.name='00 — Workflow map';place(map,ox+6400,oy+1050);
  const title=map.findOne(n=>n.type==='TEXT'&&n.characters.includes('FIGMA TO REACT HANDOFF'));
  if(title)try{
   for(const font of title.getRangeAllFontNames(0,title.characters.length))await figma.loadFontAsync(font);
   title.characters=title.characters.replace('FIGMA TO REACT HANDOFF','FIGMA TO RUST HANDOFF')
  }catch(e){problems.push('Review map title')}
 }
 for(const s of spec){
  const n=nodes[s.name];n.name=s.name;
  const index=s.num-1+(s.num>=10?1:0);
  place(n,ox+(index%5)*(s.mobile?510:1600),oy+Math.floor(index/5)*1050+(s.mobile?3240:0));
  try{await adjust(n,s)}catch(e){problems.push('Inspect '+s.name+' — '+String(e))}
 }
 const dest=(m,j)=>nodes[spec[(m?13:0)+j-1].name];
 for(const s of spec){
  const f=nodes[s.name];
  for(const [target,label,x,y,w,h] of s.links){
   const name='Prototype / '+label;
   let b=f.children.find(n=>n.name===name);
   if(!b&&s.mobile&&layers[s.key])b=f.children.find(n=>n.name.endsWith(' / '+label)&&Math.abs(n.y-y)<14&&n.height>=44);
   if(!b){
    b=figma.createRectangle();f.appendChild(b);b.name=name;b.fills=[{type:'SOLID',color:rgb('#126B5A'),opacity:0.001}];
    b.resize(w,h);place(b,x,y)
   }
   await wire(b,dest(s.mobile,target),false)
  }
  if(s.num===6)await wire(f,dest(s.mobile,7),true)
 }
 if(map){
  for(const [i,j] of [6,10,11,9].entries()){
   const name='Prototype / '+names[j-1];let b=map.children.find(n=>n.name===name);
   if(!b){b=figma.createRectangle();map.appendChild(b);b.name=name;b.resize(280,90);place(b,80+300*i,660);b.fills=[{type:'SOLID',color:rgb('#126B5A'),opacity:0.001}]}
   await wire(b,dest(false,j),false)
  }
 }
 try{
  const starts=[false,true].flatMap(m=>[1,10,11].map(i=>({nodeId:dest(m,i).id,name:dest(m,i).name})));
  page.flowStartingPoints=starts.concat(page.flowStartingPoints.filter(x=>!starts.some(y=>y.nodeId===x.nodeId)));
  if(!starts.every(x=>page.flowStartingPoints.some(y=>x.nodeId===y.nodeId)))throw Error('Select Home and add flow starting points in Prototype.')
 }catch(e){problems.push('Starting points: '+String(e))}
 const current=spec.map(s=>nodes[s.name]);
 page.selection=[dest(true,1)];figma.viewport.scrollAndZoomIntoView(current);
 return created+' mobile frames added. '+checked+' destinations read back. '+extras.length+' extra copies set aside. '+problems.length+' items need attention.\n'+problems.join('\n')
}
const scan=inspect();
figma.showUI('<style>body{font:14px/1.55 Arial;color:#172b32;padding:14px;background:#f7f8f5}pre{font:inherit;white-space:pre-wrap}button{background:#126b5a;color:white;border:0;border-radius:9px;padding:14px;font-weight:bold;cursor:pointer}button:disabled{opacity:.5}</style><h2>SchemeSaathi</h2><pre id="info"></pre><button id="apply">Organize and link screens</button> <button id="cancel">Close</button><script>const a=document.getElementById("apply");a.disabled=true;onmessage=e=>{const msg=e.data.pluginMessage;document.getElementById("info").textContent=msg.text;a.disabled=!msg.ready};a.onclick=()=>{a.disabled=true;parent.postMessage({pluginMessage:"apply"},"*")};document.getElementById("cancel").onclick=()=>parent.postMessage({pluginMessage:"close"},"*")</script>',{width:460,height:490});
figma.ui.onmessage=async msg=>{
 if(msg==='close'){figma.closePlugin();return}
 if(msg!=='apply'||scan.blockers.length)return;
 try{figma.ui.postMessage({text:await apply(),ready:false})}catch(e){figma.ui.postMessage({text:String(e)+'\nIf any changes were made, close and undo before retrying.',ready:false})}
};
figma.ui.postMessage({ready:!scan.blockers.length,text:scan.blockers.length?'Paused before editing. Check the original page and these frames:\n'+scan.blockers.join('\n'):'Page: '+page.name+'\n'+(26-scan.missing.length)+' screen matches. '+scan.extras.length+' extra copies will be moved below the board.\nNew frames: '+(scan.missing.map(s=>s.name).join('\n')||'none')+'\nThis will also rename and position matched frames, correct known template issues and add prototype destinations.'});
