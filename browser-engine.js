import * as humanLink from "./human-link.js"; // COORD(jaden): see AGENTS.md, "Being built right now"

const $=id=>document.getElementById(id);
const defaults={R:{minParts:3,maxParts:12,minContactMM:3,glueCost:.025},T:{inherit:.65,detail:.35,mutation:.25,materialSelection:{sizeWeight:.35,shapeWeight:.35,morphologyWeight:.30,rarityWeight:.70,repeatPenalty:.70,explore:.12,inheritCandy:.35,attempts:8}},E:{fidelity:.30,recognizability:.10,completeness:.25,aesthetics:.35,diversity:.65,maxSemanticShare:.25,maxConceptShare:.50,maxPopulationShare:.35,minShapeDistance:.10,minEmbeddingDistance:.025,minQuality:.35,minPopulationDiversity:.30,minSurvivorDiversity:.40,minAcrossNovelty:.20,weights:{semantic:.22,visual:.25,structural:.18,material:.10,construction:.10,conceptual:.15}},MR:{enabled:true,maxPartsLimit:18},MT:{adaptRate:.08,explorationFloor:.35},ME:{diversityPenalty:1,regressionTolerance:.03,fixedAudit:{fidelity:.30,recognizability:.10,completeness:.25,aesthetics:.35}}};
const clone=x=>JSON.parse(JSON.stringify(x)), cap=(x,l=0,h=1)=>Math.max(l,Math.min(h,x)), esc=x=>String(x).replace(/[&<>"']/g,s=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[s]));
const grammars={
 "sailboat":[[-1,0,0,0,"long"],[0,2,1,0,"tall"],[1,0,1,0,"flat"],[0,2,1,-.7,"small"]],
 "airplane":[[-1,0,0,0,"long"],[0,1,1,0,"longY"],[0,1,-1,0,"longY"],[0,2,1,-.8,"tall"],[0,0,-1,0,"small"]],
 "robot":[[-1,0,0,0,"tall"],[0,2,1,0,"small"],[0,0,1,.3,"tall"],[0,0,-1,.3,"tall"],[0,2,-1,-.6,"tall"],[0,2,-1,.6,"tall"]],
 "race car":[[-1,0,0,0,"long"],[0,1,1,-.65,"wheel"],[0,1,-1,-.65,"wheel"],[0,1,1,.65,"wheel"],[0,1,-1,.65,"wheel"],[0,2,1,.2,"small"]],
 "locomotive":[[-1,0,0,0,"long"],[0,2,1,-.45,"long"],[0,2,1,.65,"tall"],[1,2,1,-.65,"tall"],[0,1,1,-.65,"wheel"],[0,1,-1,-.65,"wheel"],[0,1,1,.65,"wheel"],[0,1,-1,.65,"wheel"]],
 "tower":[[-1,0,0,0,"flat"],[0,2,1,0,"tall"],[1,2,1,0,"tall"],[2,2,1,0,"small"],[3,2,1,0,"small"]],
 "butterfly":[[-1,0,0,0,"long"],[0,1,1,-.45,"flat"],[0,1,-1,-.45,"flat"],[0,1,1,.55,"flat"],[0,1,-1,.55,"flat"],[0,0,1,0,"small"]],
 "bridge":[[-1,0,0,0,"long"],[0,2,-1,-.75,"tall"],[0,2,-1,.75,"tall"],[0,2,1,-.8,"small"],[0,2,1,.8,"small"]],
 "satellite":[[-1,0,0,0,"small"],[0,0,1,0,"long"],[0,0,-1,0,"long"],[0,2,1,0,"wheel"],[0,1,1,0,"small"]],
 "house":[[-1,0,0,0,"flat"],[0,2,1,0,"tall"],[1,2,1,0,"flat"],[2,2,1,.7,"small"],[1,1,-1,0,"small"]],
 "dog":[[-1,0,0,0,"long"],[0,0,1,0,"small"],[1,2,1,0,"small"],[0,2,-1,-.7,"tall"],[0,2,-1,.7,"tall"],[0,0,-1,0,"small"]],
 "truck":[[-1,0,0,0,"long"],[0,2,1,.7,"small"],[0,2,1,-.55,"flat"],[0,1,1,-.65,"wheel"],[0,1,-1,-.65,"wheel"],[0,1,1,.65,"wheel"],[0,1,-1,.65,"wheel"]],
 "flower":[[-1,0,0,0,"tall"],[0,2,1,0,"wheel"],[1,0,1,0,"small"],[1,0,-1,0,"small"],[1,2,1,0,"small"],[1,2,-1,0,"small"]],
 "chair":[[-1,0,0,0,"flat"],[0,2,-1,-.6,"tall"],[0,2,-1,.6,"tall"],[0,2,1,-.8,"tall"],[0,1,1,0,"small"],[0,1,-1,0,"small"]],
 "abstract sculpture":[[-1,0,0,0,"flat"],[0,2,1,0,"tall"],[1,0,1,.4,"long"],[1,0,-1,-.4,"long"],[2,2,1,0,"small"]]
};
if(new URLSearchParams(location.search).has("blueprints"))Object.assign(grammars,(await import("./blueprints.js")).blueprints); // COORD(jaden): opt-in richer templates (?blueprints), see AGENTS.md
const templates=new Map(); // COORD(jaden): static part-plan templates (assets/templates, template-engine.js); a family with one is built from it, no model call. ?notemplates turns this off.
if(!new URLSearchParams(location.search).has("notemplates"))try{await new Promise((ok,no)=>{const s=document.createElement("script");s.src="template-engine.js";s.onload=ok;s.onerror=()=>no(Error("template-engine.js"));document.head.append(s)});for(const t of (await (await fetch("assets/templates/index.json")).json()).templates){const plan=await (await fetch("assets/templates/"+t.file)).json();if(!plan.weak)templates.set(plan.name,plan)}}catch(e){console.warn("templates off:",e.message);templates.clear()}
const categories=[...new Set([...Object.keys(grammars),...templates.keys()])]; // COORD(jaden): template-only families join the picker
const vocabulary=[...categories,"boat","car","train","bird","fish","cat","horse","helicopter","rocket","ship","tree","person","animal","building","pile of candy","unrecognizable object"];
let inventory=[], selected=new Set(), results=[], audit=[], active=false, stop=false, page=60, rand=Math.random, clip=null, vlm=null, backend="";
const pick=a=>a[Math.floor(rand()*a.length)];
function rng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
function setStatus(s){$("status").textContent=s}
const ASSET_VERSION="2026-12-03-morphology-v2", thumbnails=new Map();
function filtered(){let q=$("search").value.toLowerCase(),kind=$("morphFilter")?.value||"all";return inventory.filter(x=>(x.name+" "+x.type+" "+x.morphology.kind+" "+x.dimensions_mm.join("x")).toLowerCase().includes(q)&&(kind==="all"||x.morphology.kind===kind))}
function candyThumbnail(item){if(!thumbnails.has(item.id)){const p={item,p:[0,0,0],d:[...item.dimensions_mm]};thumbnails.set(item.id,render([p],.68,.42,140).toDataURL("image/png"))}return thumbnails.get(item.id)}
function showMorphologies(){const group=new Map();for(const item of inventory){const key=item.morphology.kind;if(!group.has(key))group.set(key,[]);group.get(key).push(item)}
 const all=[...group.entries()].sort(([a],[b])=>a.localeCompare(b));$("morphFilter").innerHTML='<option value="all">All '+all.length+' forms</option>'+all.map(([k,v])=>'<option value="'+esc(k)+'">'+esc(k)+' ('+v.length+')</option>').join("");
 $("assetVersion").textContent=ASSET_VERSION+" · "+inventory.length+" candies · "+all.length+" morphology classes";
 $("morphGallery").innerHTML=all.map(([k,v])=>{const x=v[Math.floor(v.length/2)];return '<button type="button" class="morphTile" data-kind="'+esc(k)+'"><img src="'+candyThumbnail(x)+'" alt="'+esc(k)+' rendered geometry"><b>'+esc(k)+'</b><small>'+v.length+' entries · '+esc(x.brand)+'</small></button>'}).join("");
 $("morphGallery").onclick=e=>{const k=e.target.closest("[data-kind]")?.dataset.kind;if(k){$("morphFilter").value=k;$("search").value="";showInventory();$("inventory").scrollIntoView({behavior:"smooth",block:"nearest"})}};
 $("morphFilter").onchange=showInventory
}
function showInventory(){ $("selected").textContent=selected.size+" / "+inventory.length; $("inventory").innerHTML=filtered().map(x=>'<label class="item"><img loading="lazy" src="'+candyThumbnail(x)+'" alt="Rendered candy geometry"><input type="checkbox" data-id="'+x.id+'" '+(selected.has(x.id)?"checked":"")+'><span>'+esc(x.name)+'</span><small>'+esc(x.morphology?.kind||x.type)+' · '+esc(x.dimensions_mm.join('×'))+' mm · $'+x.unit_cost_usd.toFixed(2)+'</small></label>').join("")}
$("inventory").onchange=e=>{if(e.target.dataset.id){e.target.checked?selected.add(e.target.dataset.id):selected.delete(e.target.dataset.id);$("selected").textContent=selected.size+" / "+inventory.length}};
$("search").oninput=showInventory;$("all").onclick=()=>{selected=new Set(inventory.map(x=>x.id));showInventory()};$("none").onclick=()=>{selected.clear();showInventory()};$("filtered").onclick=()=>{filtered().forEach(x=>selected.add(x.id));showInventory()};
const qualityKeys=["fidelity","recognizability","completeness","aesthetics"];
function refreshQualityControls(){try{const o=mergeRuleDefaults(defaults,JSON.parse($("rules").value));for(const k of qualityKeys)$("weight-"+k).value=o.E[k];const total=qualityKeys.reduce((sum,k)=>sum+(Number(o.E[k])||0),0);$("qualitySummary").textContent=total>0?qualityKeys.map(k=>k+" "+(100*o.E[k]/total).toFixed(0)+"%").join(" · "):"At least one positive weight required."}catch{}}
function setQualityWeights(values){try{const o=mergeRuleDefaults(defaults,JSON.parse($("rules").value));Object.assign(o.E,values);$("rules").value=JSON.stringify(o,null,2);refreshQualityControls()}catch(e){setStatus("Fix rules JSON before changing weights: "+e.message)}}
$("rules").value=JSON.stringify(defaults,null,2);$("resetRules").onclick=()=>{$("rules").value=JSON.stringify(defaults,null,2);refreshQualityControls()};
$("rules").addEventListener("input",refreshQualityControls);
for(const k of qualityKeys)$("weight-"+k).addEventListener("change",()=>{const v=$("weight-"+k).valueAsNumber;if(Number.isFinite(v)&&v>=0&&v<=1)setQualityWeights({[k]:v});else refreshQualityControls()});
$("qualityLow").onclick=()=>setQualityWeights({fidelity:.30,recognizability:.10,completeness:.25,aesthetics:.35});
$("qualityOff").onclick=()=>setQualityWeights({recognizability:0});
$("qualityOpen").onclick=()=>setQualityWeights({fidelity:0,recognizability:0,completeness:.20,aesthetics:.80});
refreshQualityControls();
// Migrate older and partial rule documents without changing explicitly provided values.
function mergeRuleDefaults(base,provided,path="rules"){
 if(!provided||typeof provided!=="object"||Array.isArray(provided))throw Error("Expected object at "+path);
 const out=clone(base);
 for(const [key,value] of Object.entries(provided)){
  if(["__proto__","prototype","constructor"].includes(key))throw Error("Invalid rule key at "+path+"."+key);
  const known=Object.prototype.hasOwnProperty.call(base,key),def=known?base[key]:undefined;
  out[key]=def&&typeof def==="object"&&!Array.isArray(def)?mergeRuleDefaults(def,value,path+"."+key):value;
 }
 return out
}
function rules(){let o=mergeRuleDefaults(defaults,JSON.parse($("rules").value));for(let k of Object.keys(defaults))if(!o[k])throw Error("Missing rule "+k);for(const k of ["minParts","maxParts","minContactMM","glueCost"])if(!Number.isFinite(o.R[k])||o.R[k]<0)throw Error("Invalid R."+k);if(o.R.minParts<1||o.R.maxParts<o.R.minParts||o.R.maxParts>40||!Number.isInteger(o.R.minParts)||!Number.isInteger(o.R.maxParts))throw Error("Invalid part limits");for(const k of ["inherit","detail","mutation"])if(!Number.isFinite(o.T[k])||o.T[k]<0||o.T[k]>1)throw Error("Invalid T."+k);for(const k of ["fidelity","recognizability","completeness","aesthetics","diversity"])if(!Number.isFinite(o.E[k])||o.E[k]<0||o.E[k]>1)throw Error("Invalid E."+k);if(!["fidelity","recognizability","completeness","aesthetics"].some(k=>o.E[k]>0))throw Error("Positive individual E weight required");if(!Number.isFinite(o.MT.adaptRate)||o.MT.adaptRate<0||o.MT.adaptRate>1||!Number.isFinite(o.MR.maxPartsLimit))throw Error("Invalid meta rule");for(const k of ["fidelity","recognizability","completeness","aesthetics"])if(!Number.isFinite(o.ME.fixedAudit[k])||o.ME.fixedAudit[k]<0)throw Error("Invalid audit weights");if(!Object.values(o.ME.fixedAudit).some(x=>x>0))throw Error("Positive audit weight required");
 for(const k of ["maxSemanticShare","maxConceptShare","maxPopulationShare","minShapeDistance","minEmbeddingDistance","minQuality","minPopulationDiversity","minSurvivorDiversity","minAcrossNovelty"])if(!Number.isFinite(o.E[k])||o.E[k]<0||o.E[k]>1)throw Error("Invalid E."+k);
 if(!o.E.maxSemanticShare||!o.E.maxConceptShare||!o.E.maxPopulationShare)throw Error("Share limits must be positive");
 for(const k of ["semantic","visual","structural","material","construction","conceptual"])if(!Number.isFinite(o.E.weights?.[k])||o.E.weights[k]<0)throw Error("Invalid E.weights."+k);
 if(!Object.values(o.E.weights).some(x=>x>0))throw Error("Positive diversity weight required");
 for(const [k,v] of [["MT.explorationFloor",o.MT.explorationFloor],["ME.regressionTolerance",o.ME.regressionTolerance],["ME.diversityPenalty",o.ME.diversityPenalty]])if(!Number.isFinite(v)||v<0||v>1)throw Error("Invalid "+k);const ms=o.T.materialSelection;if(!ms)throw Error("Missing T.materialSelection");for(const k of ["sizeWeight","shapeWeight","morphologyWeight","rarityWeight","repeatPenalty","explore","inheritCandy"])if(!Number.isFinite(ms[k])||ms[k]<0||ms[k]>1)throw Error("Invalid T.materialSelection."+k);if(ms.sizeWeight+ms.shapeWeight+ms.morphologyWeight<=0||!Number.isInteger(ms.attempts)||ms.attempts<1||ms.attempts>30)throw Error("Invalid material selection");$("rules").value=JSON.stringify(o,null,2);return o}
function oriented(item,role){const d=[...item.dimensions_mm].sort((a,b)=>b-a);switch(role){case"tall":return[d[1],d[2],d[0]];case"longY":return[d[1],d[0],d[2]];case"wheel":return[d[0],d[2],d[1]];default:return d}}

const targets={wheel:[35,[1,.95,.38],[.9,.55,.4],["disc","cup","tube","rounded-block"]],small:[24,[1,.8,.65],[.55,.55,.55],["oval","sphere","cone","rounded-block","square","disc","brick","gem"]],flat:[85,[1,.65,.12],[.15,.9,.8],["slab","ribbon","carton","pillow","flat-roll","ribbed-bar"]],tall:[75,[1,.3,.28],[.45,.55,.8],["tube","twist-roll","rounded-bar","ribbed-bar","brick","carton","ribbon"]],longY:[85,[1,.35,.16],[.3,.75,.75],["ribbon","slab","ribbed-bar","carton","long-pouch"]],long:[85,[1,.38,.24],[.4,.65,.75],["rounded-bar","twin-bar","tube","twist-roll","carton","long-pouch","ribbon"]]};
function morphology(item){return item.morphology||{kind:item.type,mesh:item.shape==="cylinder"?"cylinder":"box",roundness:.3,flatness:.6,rigidity:.7}}
function materialKey(item){return morphology(item).kind+":"+[...item.dimensions_mm].sort((a,b)=>b-a).map(v=>Math.round(Math.log2(Math.max(1,v))*3)).join(",")}
function materialContext(pool){let counts={};for(const i of pool){const k=materialKey(i);counts[k]=(counts[k]||0)+1}return {counts,usage:{},morphUsage:{},ids:{}}}
function materialScore(item,role,parts,ctx,ms,anchor){
 const [target,ratio,morph,kinds]=targets[role]||targets.long,d=[...item.dimensions_mm].sort((a,b)=>b-a),m=morphology(item),k=materialKey(item);
 const relative=anchor?Math.max(...anchor.d)*(role==="small"?.32:role==="wheel"?.45:role==="flat"?.9:.85):target;
 const desired=Math.max(9,Math.sqrt(target*Math.max(9,relative)));
 const size=Math.exp(-Math.abs(Math.log(d[0]/desired))*1.7),shape=Math.exp(-3*d.reduce((s,x,i)=>s+Math.abs(x/d[0]-ratio[i]),0));
 const v=[m.roundness,m.flatness,m.rigidity];const mf=.65*Math.exp(-1.7*v.reduce((s,x,i)=>s+Math.abs(x-morph[i]),0))+.35*(kinds.includes(m.kind)?1:.12);
 const fit=(ms.sizeWeight*size+ms.shapeWeight*shape+ms.morphologyWeight*mf)/(ms.sizeWeight+ms.shapeWeight+ms.morphologyWeight);
 const rarity=Math.pow(ctx.counts[k]||1,-ms.rarityWeight)*Math.pow(1+(ctx.usage[k]||0),-ms.rarityWeight*.45)*Math.pow(1+(ctx.morphUsage[m.kind]||0),-ms.rarityWeight*.35);
 const repeats=parts.filter(p=>p.item.id===item.id).length,same=parts.filter(p=>morphology(p.item).kind===m.kind).length;
 return ((1-ms.explore)*Math.max(.015,fit)**2+ms.explore*.18)*rarity*Math.pow(1-ms.repeatPenalty*.85,repeats)*Math.pow(1-ms.repeatPenalty*.35,Math.max(0,same-1))
}
function choose(pool,role,parts,ctx,ms,anchor){let w=pool.map(i=>materialScore(i,role,parts,ctx,ms,anchor)),x=rand()*w.reduce((a,b)=>a+b,0);for(let i=0;i<pool.length;i++){x-=w[i];if(x<=0)return pool[i]}return pool.at(-1)}
function recordMaterials(parts,ctx){for(const p of parts){const k=materialKey(p.item),m=morphology(p.item).kind;ctx.usage[k]=(ctx.usage[k]||0)+1;ctx.morphUsage[m]=(ctx.morphUsage[m]||0)+1;ctx.ids[p.item.id]=(ctx.ids[p.item.id]||0)+1}}
function collision(a,b){return a.p.every((x,i)=>Math.abs(x-b.p[i])<(a.d[i]+b.d[i])/2-1e-6)}
function cost(parts,R){return parts.reduce((s,p)=>s+p.item.unit_cost_usd,0)+Math.max(0,parts.length-1)*R.glueCost}
function generate(family,pool,R,T,budget,parent,ctx=materialContext(pool)){
 if(templates.has(family)){const seed=Math.floor(rand()*1e9),r=templateEngine.assemble(templates.get(family),seed,budget,parent?.genome?templateEngine.mutate(parent.genome,rand):null);if(!r.parts.length)return null;return {family,parts:r.parts,failed:r.dropped,cost:r.cost,minutes:2+1.25*(r.parts.length-1)+.35*r.parts.filter(p=>p.axis===2&&p.sign<0).length,template:true,err:r.err,scale:r.scale,genome:r.genome}} // COORD(jaden): build from the static template (no model call); with a template parent, mutate its genome (T3: scale, part sizes, candy swaps)
 const parts=[], map=new Map(), template=grammars[family].map(x=>[...x]);let failed=0;
 if(rand()<T.detail)template.push([0,2,1,rand()*1.6-.8,"small"]);
 if(rand()<T.detail)template.push([0,0,-1,0,"small"]);
 if(parent&&rand()<T.mutation)template.push([0,pick([0,1,2]),pick([-1,1]),rand()*1.8-.9,"small"]);
 for(let i=0;i<Math.min(template.length,R.maxParts);i++){
  let [orig,axis,sign,offset,role]=template[i];if(i>0&&!map.has(orig)){failed++;continue}if(i>0)orig=map.get(orig);
  const ms=T.materialSelection||defaults.T.materialSelection,prior=parent?.parts[i]?.item,remaining=budget-cost(parts,R)-(parts.length?R.glueCost:0),affordable=pool.filter(x=>x.unit_cost_usd<=remaining+1e-8),tried=new Set();let accepted=false;
 for(let attempt=0;attempt<ms.attempts;attempt++){let choices=affordable.filter(x=>!tried.has(x.id));if(!choices.length)break;let item=attempt===0&&prior&&rand()<ms.inheritCandy*(1-T.mutation)&&choices.some(x=>x.id===prior.id)?choices.find(x=>x.id===prior.id):choose(choices,role,parts,ctx,ms,i>0?parts[orig]:null);tried.add(item.id);let d=oriented(item,role),p=[0,0,0],contact=null;
  if(i>0){let a=parts[orig];p=[...a.p];p[axis]+=sign*(a.d[axis]+d[axis])/2;let transverse=axis===0?1:0;p[transverse]+=offset*(a.d[transverse]+d[transverse])/2*.75;
   contact=[0,1,2].filter(k=>k!==axis).map(k=>Math.min(a.p[k]+a.d[k]/2,p[k]+d[k]/2)-Math.max(a.p[k]-a.d[k]/2,p[k]-d[k]/2));
   if(contact.some(x=>x<R.minContactMM))continue
  }
  let part={item,d,p,parent:i===0?-1:orig,axis,sign,contact};
  if(parts.some(a=>collision(a,part))||cost([...parts,part],R)>budget+1e-8)continue;
  map.set(i,parts.length);parts.push(part);accepted=true;break;
 }if(!accepted)failed++;
 }
 if(parts.length<R.minParts)return null;
 return {family,parts,failed,cost:cost(parts,R),minutes:2+1.25*(parts.length-1)+.35*parts.filter(p=>p.axis===2&&p.sign<0).length}
}

function partMesh(part){
 const m=morphology(part.item).mesh,d=part.d,result=[],emit=(pts,light)=>result.push({vertices:pts.map(v=>v.map((x,k)=>x+part.p[k])),light});
 const order=[0,1,2].sort((a,b)=>d[b]-d[a]);
 function lathe(axis,rings,offset=[0,0,0],steps=12,rounded=false){let o=[0,1,2].filter(k=>k!==axis),vs=rings.map(([z,r])=>Array.from({length:steps},(_,i)=>{let t=i*2*Math.PI/steps,v=[...offset],c=Math.cos(t),s=Math.sin(t);v[axis]+=z;v[o[0]]+=(rounded?Math.sign(c)*Math.sqrt(Math.abs(c)):c)*r*d[o[0]]/2;v[o[1]]+=(rounded?Math.sign(s)*Math.sqrt(Math.abs(s)):s)*r*d[o[1]]/2;return v}));for(let j=0;j<vs.length-1;j++)for(let i=0;i<steps;i++){let n=(i+1)%steps;emit([vs[j][i],vs[j][n],vs[j+1][n],vs[j+1][i]],.76+.25*Math.cos(i*2*Math.PI/steps-.8))}emit(vs[0],.68);emit(vs.at(-1),1.08)}
 if(m==="box"){const v=Array.from({length:8},(_,i)=>d.map((x,k)=>((i>>k&1)?1:-1)*x/2));[[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6],[0,1,3,2],[4,6,7,5]].forEach((a,i)=>emit(a.map(k=>v[k]),[.76,.93,.66,.88,.58,1.12][i]));return result}
 const a=(m==="cylinder"&&morphology(part.item).kind!=="disc")||m==="cone"?order[0]:order[2],h=d[a]/2;
 if(m==="cylinder")lathe(a,[[-h,1],[h,1]]);
 else if(m==="frustum")lathe(a,[[-h,.72],[h,1]]);
 else if(m==="cone")lathe(a,[[-h,1],[h,.06]]);
 else if(m==="ellipsoid"){let ax=order[0],q=d[ax]/2;lathe(ax,Array.from({length:9},(_,i)=>{let t=-Math.PI/2+i*Math.PI/8;return [Math.sin(t)*q,Math.cos(t)]}))}
 else if(m==="dome")lathe(a,Array.from({length:6},(_,i)=>{let t=i*Math.PI/10;return [-h+2*h*Math.sin(t),Math.max(.04,Math.cos(t))]})); // COORD(jaden): half-ball, flat side at -a, bulging toward +a (shortest axis); recog iteration 5 catalog domes
 else if(m==="lollipop"){let ax=order[0],q=d[ax]/2,r=Math.min(d[order[1]],d[order[2]])/2,off=[0,0,0];off[ax]=q-r;lathe(ax,Array.from({length:7},(_,i)=>{let t=-Math.PI/2+i*Math.PI/6;return [Math.sin(t)*r,Math.cos(t)]}),off);lathe(ax,[[-q,.16],[q-r,.16]])}
 else if(m==="gem")lathe(a,[[-h,.45],[-h*.15,.85],[h*.4,1],[h,.32]],undefined,8);
 else lathe(a,[[-h,.82],[-h*.68,1],[h*.68,1],[h,.82]],undefined,12,true);return result
}

// Procedural 3D mesh renderer; no intent metadata.
function shade(hex,k){const v=parseInt(hex.slice(1),16);return "#"+[v>>16&255,v>>8&255,v&255].map(x=>Math.round(cap(x*k,0,255)).toString(16).padStart(2,"0")).join("")}
function render(parts,azimuth,elevation=.43,size=256){
 const c=document.createElement("canvas");c.width=c.height=size;const ctx=c.getContext("2d");ctx.fillStyle="#f5f2ec";ctx.fillRect(0,0,size,size);
 const ca=Math.cos(azimuth),sa=Math.sin(azimuth),ce=Math.cos(elevation),se=Math.sin(elevation);const project=([x,y,z])=>[ca*x-sa*y,-se*(sa*x+ca*y)-ce*z,ce*(sa*x+ca*y)-se*z];
 const faceIds=[[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6],[0,1,3,2],[4,6,7,5]];
 const lights=[.76,.93,.66,.88,.58,1.12],faces=[],points=[];
 for(const part of parts){for(const f of partMesh(part)){const q=f.vertices.map(project);points.push(...q);faces.push({q,depth:q.reduce((s,p)=>s+p[2],0)/q.length,color:shade(part.item.color,f.light),part})}}
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);const scale=(size-34)/Math.max(1,xmax-xmin,ymax-ymin),ox=size/2-(xmax+xmin)/2*scale,oy=size/2-(ymax+ymin)/2*scale;
 faces.sort((a,b)=>b.depth-a.depth);
 for(const f of faces){ctx.beginPath();f.q.forEach((p,i)=>i?ctx.lineTo(ox+p[0]*scale,oy+p[1]*scale):ctx.moveTo(ox+p[0]*scale,oy+p[1]*scale));ctx.closePath();ctx.fillStyle=f.color;ctx.fill();ctx.strokeStyle="#28212a20";ctx.lineWidth=.35;ctx.stroke()}
 return c
}
function montage(parts){const c=document.createElement("canvas");c.width=512;c.height=256;const x=c.getContext("2d");x.drawImage(render(parts,.65),0,0);x.drawImage(render(parts,2.25),256,0);return c.toDataURL("image/png")}
function silhouette(parts){const out=[];for(const angle of [.65,2.25]){const c=render(parts,angle,.43,64),d=c.getContext("2d").getImageData(0,0,64,64).data;for(let y=0;y<16;y++)for(let x=0;x<16;x++){let count=0;for(let j=0;j<4;j++)for(let i=0;i<4;i++){const k=((y*4+j)*64+x*4+i)*4;if(Math.abs(d[k]-245)+Math.abs(d[k+1]-242)+Math.abs(d[k+2]-236)>25)count++}out.push(count>=4?1:0)}}return out}
let lib;
async function setupJudge(mode,device){if(mode==="preview"){backend="none";return}lib??=await import("https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.2");lib.env.allowLocalModels=false;let devices=device==="wasm"?["wasm"]:navigator.gpu?["webgpu","wasm"]:["wasm"];let last;
 for(const d of devices){try{if(clip&&backend!==d){await clip.dispose();clip=null;vlm=null}setStatus("Loading visual model ("+d+") — first use downloads weights.");clip??=await lib.pipeline("zero-shot-image-classification","Xenova/clip-vit-base-patch32",{device:d,dtype:d==="wasm"?"q8":"fp32",progress_callback:p=>{if(p.status==="progress")setStatus("Model download: "+p.file+" "+Math.round(p.progress||0)+"%")}});backend=d;
 if(mode==="vlm"&&!vlm){setStatus("Loading SmolVLM — experimental free-guess mode");const id="HuggingFaceTB/SmolVLM-256M-Instruct";const processor=await lib.AutoProcessor.from_pretrained(id);const model=await lib.AutoModelForVision2Seq.from_pretrained(id,{device:d,dtype:"q4"});vlm={processor,model}}return
 }catch(e){last=e;if(clip){await clip.dispose();clip=null}vlm=null}}
 throw Error("Visual model unavailable: "+last+" — choose geometry preview only if you want an explicitly unjudged run.")
}
const pairs=[["a recognizable object made of candy","an unrecognizable random pile of candy"],["a complete candy sculpture with all essential parts","an incomplete broken candy sculpture missing essential parts"],["a beautiful carefully composed candy sculpture","an ugly awkward cluttered candy sculpture"]];
const visualFeatures={"sailboat":["visible sail","visible hull","visible mast"],"boat":["visible hull"],"airplane":["visible wings","visible fuselage","visible tail"],"race car":["visible wheels","visible car body"],"car":["visible wheels","visible car body"],"locomotive":["visible wheels","visible locomotive body","visible smokestack"],"train":["visible wheels","visible train body"],"robot":["visible head","visible torso","visible arms","visible legs"],"butterfly":["visible wings","visible central body"],"bridge":["visible span","visible supports"],"satellite":["visible central body","visible solar panels"],"house":["visible roof","visible walls"],"dog":["visible head","visible body","visible legs"],"truck":["visible wheels","visible cab","visible cargo body"],"flower":["visible stem","visible flower head"],"chair":["visible seat","visible backrest","visible supports"]};
const labelFor=x=>"a candy sculpture of "+x;
async function blindJudge(image,mode){
 if(mode==="preview")return null;
 const labels=[...vocabulary.map(labelFor),...pairs.flat()];const raw=await lib.RawImage.read(image);const imageInputs=await clip.processor(raw);const textInputs=clip.tokenizer(labels,{padding:true,truncation:true});const modelOutput=await clip.model({...textInputs,...imageInputs});const logits=Array.from(modelOutput.logits_per_image.data);const maxLogit=Math.max(...logits),exp=logits.map(v=>Math.exp(v-maxLogit)),sum=exp.reduce((a,b)=>a+b,0);const scores=Object.fromEntries(labels.map((k,i)=>[k,exp[i]/sum]));
 const embedding=Array.from(modelOutput.image_embeds?.data||[]);if(embedding.length!==512||embedding.some(v=>!Number.isFinite(v)))throw Error("CLIP did not return a valid 512-dimensional image embedding");if(logits.length!==labels.length||logits.some(v=>!Number.isFinite(v)))throw Error("CLIP did not return valid label logits");const norm=Math.hypot(...embedding);if(!norm)throw Error("Zero image embedding");for(let i=0;i<embedding.length;i++)embedding[i]/=norm;const ranked=vocabulary.map(x=>({label:x,score:scores[labelFor(x)]||0})).sort((a,b)=>b.score-a.score);const p=([a,b])=>(scores[a]||0)/Math.max(1e-12,(scores[a]||0)+(scores[b]||0));
 let guess=ranked[0].label,freeGuess=null;
 if(mode==="vlm"){const {processor,model}=vlm;const messages=[{role:"user",content:[{type:"image"},{type:"text",text:"The image shows two views of a single candy sculpture. What object does it look like? Give only the object name, or unknown."}]}];const text=processor.apply_chat_template(messages,{add_generation_prompt:true});const inputs=await processor(text,[await lib.RawImage.read(image)],{do_image_splitting:false});const ids=await model.generate({...inputs,max_new_tokens:20,do_sample:false});const newIds=ids.slice(null,[inputs.input_ids.dims[1],null]);freeGuess=processor.batch_decode(newIds,{skip_special_tokens:true})[0].trim();guess=freeGuess||"unknown"}
 // Essential-part questions are derived only from the blind CLIP guess, never the target.
 const expected=visualFeatures[ranked[0].label]||[],featureScores={};
 if(expected.length){const prompts=expected.flatMap(k=>["a candy sculpture with "+k,"a candy sculpture lacking "+k.replace(/^visible /,"")]);const out=await clip(image,prompts,{hypothesis_template:"{}"});const vals=Object.fromEntries(out.map(x=>[x.label,x.score]));expected.forEach((k,i)=>{const a=vals[prompts[2*i]]||0,b=vals[prompts[2*i+1]]||0;featureScores[k]=a/Math.max(1e-12,a+b)})}
 const genericCompleteness=p(pairs[1]);const completeness=expected.length?Math.min(genericCompleteness,...Object.values(featureScores)):genericCompleteness;
 return {guess,freeGuess,embedding,clipGuess:ranked[0].label,top:ranked.slice(0,5),recognizability:p(pairs[0]),completeness,genericCompleteness,featureScores,aesthetics:p(pairs[2])}
}
const synonyms={"sailboat":["sailboat","sailing boat"],"race car":["race car","racing car"],"locomotive":["locomotive","train","steam engine"],"airplane":["airplane","aeroplane","plane"],"house":["house"],"robot":["robot"],"dog":["dog","puppy"],"truck":["truck","lorry"]};
function fidelity(guess,family){const g=guess.toLowerCase().replace(/[^a-z0-9 ]/g," ").trim();return (synonyms[family]||[family]).some(x=>g===x||(" "+g+" ").includes(" "+x+" "))?1:0}
function quality(v,weights){const keys=qualityKeys.filter(k=>weights[k]>0);return keys.reduce((s,k)=>s+weights[k]*v[k],0)/keys.reduce((s,k)=>s+weights[k],0)}
function recognitionRequired(E){return E.recognizability>0||E.fidelity>0}
function lockAuditRecognition(o){o.ME.fixedAudit.recognizability=o.E.recognizability;o.ME.fixedAudit.fidelity=o.E.fidelity;if(!qualityKeys.some(k=>o.ME.fixedAudit[k]>0))o.ME.fixedAudit=Object.fromEntries(qualityKeys.map(k=>[k,o.E[k]]));return o}

const canonical={"race car":"car","locomotive":"train","sailing boat":"sailboat","aeroplane":"airplane","plane":"airplane","puppy":"dog","lorry":"truck","unrecognizable object":"unknown","pile of candy":"unknown"};
const conceptGroups={car:"ground transport",truck:"ground transport",train:"ground transport",airplane:"air transport",helicopter:"air transport",rocket:"space",satellite:"space",sailboat:"water transport",boat:"water transport",ship:"water transport",tower:"architecture",building:"architecture",house:"architecture",bridge:"infrastructure",robot:"figure",person:"figure",chair:"furniture",butterfly:"animal",dog:"animal",cat:"animal",horse:"animal",bird:"animal",fish:"animal",animal:"animal",flower:"plant",tree:"plant","abstract sculpture":"abstract",unknown:"unknown"};
function semantic(a){let k=(a.visual?.clipGuess||"unknown").toLowerCase().trim();return canonical[k]||k}
function concept(a){return conceptGroups[semantic(a)]||"other"}
const dimsKeys=["semantic","visual","structural","material","construction","conceptual"];
function jaccard(A,B){let u=new Set([...A,...B]);return u.size?1-[...A].filter(v=>B.has(v)).length/u.size:0}
function maskDistance(a,b){if(!a||!b||a.length!==b.length)return 0;let u=0,d=0;for(let i=0;i<a.length;i++){u+=a[i]||b[i]?1:0;d+=a[i]!==b[i]?1:0}return u?d/u:0}
function cosineDistance(a,b){if(!a||!b||a.length!==b.length)return null;let dot=0;for(let i=0;i<a.length;i++)dot+=a[i]*b[i];return cap(1-dot)}
function descriptor(a){if(a.qdDescriptor)return a.qdDescriptor;const p=a.parts;const extent=[0,1,2].map(i=>Math.max(...p.map(v=>v.p[i]+v.d[i]/2))-Math.min(...p.map(v=>v.p[i]-v.d[i]/2)));const m=Math.max(...extent,1);const axes=Array(6).fill(0),degrees=Array(p.length).fill(0);for(let i=1;i<p.length;i++){const v=p[i];axes[v.axis*2+(v.sign>0?1:0)]++;degrees[v.parent]++;degrees[i]++}let denominator=Math.max(1,p.length-1);return a.qdDescriptor={extent:extent.map(v=>v/m),axes:axes.map(v=>v/denominator),branch:degrees.filter(v=>v>=3).length/Math.max(1,p.length),types:[...new Set(p.map(v=>v.item.type))],items:[...new Set(p.map(v=>v.item.id))]}}
function pairDistance(a,b){const A=descriptor(a),B=descriptor(b);const shape=maskDistance(a.silhouette,b.silhouette),embed=cosineDistance(a.visual?.embedding,b.visual?.embedding);const structural=cap(.45*shape+.35*A.extent.reduce((s,v,i)=>s+Math.abs(v-B.extent[i]),0)/3+.20*Math.min(1,Math.abs(a.parts.length-b.parts.length)/8));const construction=cap(.75*A.axes.reduce((s,v,i)=>s+Math.abs(v-B.axes[i]),0)/2+.25*Math.abs(A.branch-B.branch));return {semantic:Number(semantic(a)!==semantic(b)),visual:embed===null?shape:.65*cap(embed/.25)+.35*shape,structural,material:.65*jaccard(new Set(A.items),new Set(B.items))+.35*jaccard(new Set(A.types),new Set(B.types)),construction,conceptual:Number(concept(a)!==concept(b)),shape,embedding:embed}}
function weighted(d,E){let sum=0,w=0;for(const k of dimsKeys){sum+=d[k]*E.weights[k];w+=E.weights[k]}return sum/w}
function nearDuplicate(d,E){return d.shape<E.minShapeDistance||(d.embedding!==null&&d.embedding<E.minEmbeddingDistance)}
function histogram(xs,key){let h={};for(const a of xs){const k=key(a);h[k]=(h[k]||0)+1}return h}
function maxShare(h,n){return n?Math.max(0,...Object.values(h))/n:0}
function diversityReport(xs,E){const labels=histogram(xs,semantic),concepts=histogram(xs,concept),intent=histogram(xs,a=>a.family),totals=Object.fromEntries(dimsKeys.map(k=>[k,0]));let pairs=0,duplicates=0;
 for(let i=0;i<xs.length;i++)for(let j=0;j<i;j++){const d=pairDistance(xs[i],xs[j]);for(const k of dimsKeys)totals[k]+=d[k];pairs++;if(nearDuplicate(d,E))duplicates++}
 const means=Object.fromEntries(dimsKeys.map(k=>[k,pairs?totals[k]/pairs:0]));return {count:xs.length,semanticClasses:Object.keys(labels).length,conceptClasses:Object.keys(concepts).length,semanticHistogram:labels,conceptHistogram:concepts,intentHistogram:intent,maxSemanticShare:maxShare(labels,xs.length),maxConceptShare:maxShare(concepts,xs.length),maxIntentShare:maxShare(intent,xs.length),dimensions:means,diversity:weighted(means,E),nearDuplicateRate:pairs?duplicates/pairs:0,pairCount:pairs}}
function acrossReport(xs,archive,E){if(!archive.length)return {count:xs.length,referenceCount:0,meanNearestDistance:null,novelFraction:null};let sum=0,novel=0;for(const a of xs){let min=1,duplicate=false;for(const b of archive){const d=pairDistance(a,b);min=Math.min(min,weighted(d,E));if(nearDuplicate(d,E))duplicate=true}sum+=min;if(!duplicate)novel++}return {count:xs.length,referenceCount:archive.length,meanNearestDistance:xs.length?sum/xs.length:0,novelFraction:xs.length?novel/xs.length:0}}
function singleObject(batch){return batch.length>0&&batch.every(x=>x.family===batch[0].family)} // COORD(jaden): one intended object, e.g. a template family
function selectSurvivors(batch,n,E,archive=[]){const left=[...batch].sort((a,b)=>(b.score??0)-(a.score??0)||a.id.localeCompare(b.id)),out=[],labels={},concepts={};
 const one=singleObject(batch),semanticCap=one?Infinity:Math.max(1,Math.floor(n*E.maxSemanticShare)),conceptCap=one?Infinity:Math.max(1,Math.floor(n*E.maxConceptShare)); // COORD(jaden): label caps only when objects are mixed
 for(const a of batch){a.winner=false;a.selectionStatus="rejected"}
 const history=new Map();if(archive.length)for(const a of left){let min=1;for(const b of archive)min=Math.min(min,weighted(pairDistance(a,b),E));history.set(a,min)}
 while(left.length&&out.length<n){let best=-1,max=-Infinity;left.forEach((a,i)=>{if(a.score===null||a.score<E.minQuality||(recognitionRequired(E)&&semantic(a)==="unknown")||(labels[semantic(a)]||0)>=semanticCap||(concepts[concept(a)]||0)>=conceptCap)return;
 const ds=out.map(b=>pairDistance(a,b));if(ds.some(d=>nearDuplicate(d,E)))return;
 const novelty=ds.length?Math.min(...ds.map(d=>weighted(d,E))):0;const v=a.score+E.diversity*(.8*novelty+.2*(history.get(a)||0));if(v>max){best=i;max=v}});
 if(best<0)break;const a=left.splice(best,1)[0];a.winner=true;a.selectionStatus="survivor";out.push(a);labels[semantic(a)]=(labels[semantic(a)]||0)+1;concepts[concept(a)]=(concepts[concept(a)]||0)+1;
 }return out}
function signature(a){return a.parts.map(p=>p.item.id+":"+p.p.map(x=>x.toFixed(2)).join(",")+":"+p.d.join(",")).join("|")}
function evaluateCollection(batch,winners,target,E,archive){const population=diversityReport(batch,E),survivors=diversityReport(winners,E),across=acrossReport(winners,archive,E),populationAcross=acrossReport(batch,archive,E),failures=[];
 const one=singleObject(batch); // COORD(jaden): label quotas only when objects are mixed (a one-object run is 100% one label by design; failing it cut T.inherit to 0 by generation 5)
 if(!one&&batch.length>1&&population.maxSemanticShare>E.maxPopulationShare)failures.push("Population semantic concentration");
 if(!one&&Object.values(survivors.semanticHistogram).some(n=>n>Math.max(1,Math.floor(target*E.maxSemanticShare))))failures.push("Survivor semantic quota exceeded");
 if(!one&&Object.values(survivors.conceptHistogram).some(n=>n>Math.max(1,Math.floor(target*E.maxConceptShare))))failures.push("Survivor conceptual quota exceeded");
 if(population.diversity<E.minPopulationDiversity&&batch.length>1)failures.push("Population diversity below threshold");
 if(winners.length<target)failures.push("Survivor shortfall: "+winners.length+"/"+target);
 if(survivors.diversity<E.minSurvivorDiversity&&target>1)failures.push("Survivor diversity below threshold");
 if(survivors.nearDuplicateRate>0)failures.push("Near-duplicate survivors");
 if(across.novelFraction!==null&&across.novelFraction<E.minAcrossNovelty)failures.push("Across-iteration novelty below threshold");
 return {population,survivors,across,populationAcross,pass:!failures.length,failures,target}}
function auditValue(winners,report,ME,E){const q=winners.length?winners.reduce((s,x)=>s+quality(x.visual,ME.fixedAudit),0)/winners.length:0;
 const excess=(h,share)=>Object.values(h).reduce((s,n)=>s+Math.max(0,n-Math.max(1,Math.floor(report.target*share))),0)/Math.max(1,report.target);
 const deficit=(report.population.count>1?Math.max(0,report.population.maxSemanticShare-E.maxPopulationShare):0)+excess(report.survivors.semanticHistogram,E.maxSemanticShare)+excess(report.survivors.conceptHistogram,E.maxConceptShare)+Math.max(0,E.minPopulationDiversity-report.population.diversity)+Math.max(0,E.minSurvivorDiversity-report.survivors.diversity)+(1-winners.length/Math.max(1,report.target))+report.survivors.nearDuplicateRate+(report.across.novelFraction===null?0:Math.max(0,E.minAcrossNovelty-report.across.novelFraction));
 return {quality:q,penalty:ME.diversityPenalty*deficit,score:q-ME.diversityPenalty*deficit}}
function adapt(o,batch,winners,g,target,archive,prior){
 const before=clone(o),changes=[],report=evaluateCollection(batch,winners,target,o.E,archive),fixed=clone(defaults.E);fixed.recognizability=o.E.recognizability;fixed.fidelity=o.E.fidelity;const fixedReport=evaluateCollection(batch,winners,target,fixed,archive),base=auditValue(winners,fixedReport,o.ME,fixed);
 if(!o.MR.enabled)return {generation:g,before,after:clone(o),changes:["Meta adaptation disabled."],diversity:report,audit:{baseline:base}};
 const rate=o.MT.adaptRate,avg=k=>winners.length?winners.reduce((s,x)=>s+x.visual[k],0)/winners.length:0;
 if(prior?.audit?.baseline&&prior.before&&base.score<prior.audit.baseline.score-o.ME.regressionTolerance&&(!fixedReport.pass||fixedReport.survivors.diversity<(prior.fixedDiversity?.survivors.diversity??0)-o.ME.regressionTolerance)){
  o.R=clone(prior.before.R);o.T=clone(prior.before.T);o.E=clone(prior.before.E);changes.push("Rolled back previous R/T/E changes after observed cross-iteration audit and diversity regression. Not a controlled causal comparison.");
 }else{
 if(!report.pass&&singleObject(batch))changes.push("Diversity failure in a one-object run: inheritance kept (survivors of one template are alike by design; cutting inheritance stopped evolution by generation 5). "+report.failures.join("; ")); // COORD(jaden)
 else if(!report.pass){o.T.inherit=Math.max(0,o.T.inherit-rate*2);o.T.mutation=cap(o.T.mutation+rate);changes.push("Diversity failure: reduced survivor inheritance and increased mutation to favor exploration. "+report.failures.join("; "))}
 if(o.E.completeness>0&&winners.length&&avg("completeness")<.60&&o.R.maxParts<o.MR.maxPartsLimit){o.R.maxParts++;o.T.detail=cap(o.T.detail+rate);changes.push("R maxParts and T detail increased because completeness was weak.")}
 if(o.E.recognizability>0&&winners.length&&avg("recognizability")<.55){o.T.mutation=cap(o.T.mutation+rate);changes.push("T mutation increased because recognition was weak.")}
 const proposal=clone(o.E);if(proposal.completeness>0)proposal.completeness=cap(proposal.completeness+rate);if(!report.pass)proposal.diversity=cap(proposal.diversity+rate);
 const temp=batch.map(x=>({...x,score:quality(x.visual,proposal),winner:false}));const trial=selectSurvivors(temp,target,proposal,archive);const trialReport=evaluateCollection(temp,trial,target,fixed,archive),val=auditValue(trial,trialReport,o.ME,fixed);
 const noCollapse=trial.length>=winners.length&&trialReport.survivors.diversity>=fixedReport.survivors.diversity-o.ME.regressionTolerance&&trialReport.survivors.nearDuplicateRate<=fixedReport.survivors.nearDuplicateRate&&(!fixedReport.pass||trialReport.pass);
 if(noCollapse&&val.score>base.score+1e-6){o.E=proposal;changes.push("E proposal accepted by fixed quality-diversity audit (same batch).")}else changes.push("E proposal rejected: no audit improvement or diversity regression.");
 return {generation:g,before,after:clone(o),changes,diversity:report,fixedDiversity:fixedReport,audit:{baseline:base,trial:val}}
 }
 return {generation:g,before,after:clone(o),changes,diversity:report,fixedDiversity:fixedReport,audit:{baseline:base}}
}
function chooseFamily(families,parents,counts,N,T,E,MT){const max=Math.max(1,Math.ceil(N*E.maxPopulationShare));const available=families.filter(f=>(counts[f]||0)<max);const allowed=available.length?available:families;const min=Math.min(...allowed.map(f=>counts[f]||0));const under=allowed.filter(f=>(counts[f]||0)<=min+1);const eligible=parents.filter(p=>allowed.includes(p.family)&&(counts[p.family]||0)<=min+2);const parent=eligible.length&&rand()<Math.min(T.inherit,1-MT.explorationFloor)?pick(eligible):null;return {parent,family:parent?parent.family:pick(under)}}
function displayDiversity(){const el=$("diversityReport");if(!el)return;const entries=audit.filter(x=>x.diversity);if(!entries.length){el.innerHTML='<p class="muted">Diversity is measured after each judged iteration.</p>';return}el.innerHTML=entries.map(x=>{const d=x.diversity,fmt=v=>v===null?"—":(100*v).toFixed(1)+"%";return '<article class="qdrow"><h3>Iteration '+x.generation+' · <span class="'+(d.pass?"qdpass":"qdfail")+'">'+(d.pass?"PASS":"DIVERSITY FAILURE")+'</span></h3><p>'+d.survivors.count+'/'+d.target+' survivors · '+d.survivors.semanticClasses+' recognized classes · '+d.survivors.conceptClasses+' concept groups</p><div class="qdmetrics">'+[["Population diversity",d.population.diversity],["Survivor diversity",d.survivors.diversity],["Population dominant class",d.population.maxSemanticShare],["Survivor duplicate pairs",d.survivors.nearDuplicateRate],["Survivor novelty vs earlier survivors",d.across.novelFraction],["Population novelty vs earlier survivors",d.populationAcross.novelFraction]].map(([k,v])=>'<div><small>'+k+'</small><b>'+fmt(v)+'</b></div>').join("")+'</div><table class="qdtable"><thead><tr><th>Dimension</th><th>Population</th><th>Survivors</th></tr></thead><tbody>'+dimsKeys.map(k=>'<tr><td>'+k+'</td><td>'+fmt(d.population.dimensions[k])+'</td><td>'+fmt(d.survivors.dimensions[k])+'</td></tr>').join("")+'</tbody></table><p class="muted">Survivor classes: '+esc(Object.entries(d.survivors.semanticHistogram).map(([k,v])=>k+' × '+v).join(", ")||"none")+'</p>'+(d.failures.length?'<p class="qdfail">'+esc(d.failures.join("; "))+'</p>':'')+'</article>'}).join("")}
function guide(text){let q=text.toLowerCase();const alias={"race car":/\b(car|vehicle|cars|vehicles)\b/,"airplane":/\b(plane|planes|aircraft|aviation)\b/,"sailboat":/\b(boat|boats|sailing|ship|ships)\b/,"locomotive":/\b(train|trains|railroad)\b/,"dog":/\b(animal|animals|pet|pets)\b/};const found=categories.filter(k=>q.includes(k)||alias[k]?.test(q));return found.length?found:categories}
function gallery(reset=false){if(reset)page=60;let a=results.filter(x=>($("generation").value==="all"||String(x.generation)===$("generation").value)&&($("filter").value==="all"||($("filter").value==="winners"?x.winner:x.selectionStatus==="rejected"))).sort((a,b)=>(b.score??-1)-(a.score??-1)||a.id.localeCompare(b.id));$("count").textContent=results.length;$("wins").textContent=results.filter(x=>x.winner).length;const judged=results.filter(x=>x.score!==null);$("best").textContent=judged.length?Math.max(...judged.map(x=>x.score*100)).toFixed(1):"—";$("summary").textContent=a.length+" displayed matches · showing "+Math.min(a.length,page)+" · individual quality order";$("gallery").innerHTML=a.slice(0,page).map(x=>'<article class="candidate '+(x.winner?"winner":"")+'"><img loading="lazy" src="'+x.image+'" alt="Two views of sculpture '+x.id+'"><div class="info"><span class="tag">'+(x.winner?"SURVIVOR":x.score===null?"UNJUDGED":x.selectionStatus==="pending"?"PENDING SELECTION":"REJECTED")+'</span><div class="score">'+(x.score===null?"—":(100*x.score).toFixed(1))+'</div><h3>'+esc(x.visual?.guess||"Unjudged")+'</h3><small>Intent: '+esc(x.family)+' · '+x.id+' · $'+x.cost.toFixed(2)+'</small><p><button class="secondary" data-detail="'+x.id+'">Details / assembly</button></p></div></article>').join("");$("more").hidden=page>=a.length}
$("generation").onchange=$("filter").onchange=()=>gallery(true);$("more").onclick=()=>{page+=60;gallery()};$("close").onclick=()=>$("detail").close();$("gallery").onclick=e=>{const x=results.find(x=>x.id===e.target.dataset.detail);if(!x)return;let counts={};x.parts.forEach(p=>counts[p.item.name]=(counts[p.item.name]||0)+1);$("detailBody").innerHTML='<h2>'+esc(x.id+" · "+x.family)+'</h2><img src="'+x.image+'"><p>Blind guess: '+esc(x.visual?.guess||"Unjudged")+'</p><p>Individual score: '+(x.score===null?"not evaluated":(x.score*100).toFixed(1))+' · Cost $'+x.cost.toFixed(2)+' · Time '+x.minutes.toFixed(1)+' min · '+(x.parts.length-1)+' joints · '+(x.parts.length<=5?"easy":x.parts.length<=8?"moderate":"challenging")+' (estimated)</p><pre>'+esc(JSON.stringify(x.visual,null,2))+'</pre><h3>Ingredients</h3><ul>'+Object.entries(counts).map(([k,v])=>'<li>'+v+' × '+esc(k)+'</li>').join("")+'</ul><h3>Assembly (approximate)</h3><ol>'+x.parts.map((p,i)=>'<li>'+esc(i===0?"Start with "+p.item.name+" at origin.":"Hot-glue "+p.item.name+" to piece "+(p.parent+1)+" on its "+["X","Y","Z"][p.axis]+(p.sign>0?"+":"−")+" face. Center in mm: "+p.p.map(n=>n.toFixed(1)).join(", ")+". Hold until set.")+'</li>').join("")+'</ol><p class="notice">Assembly and support are not physically validated. Do not eat glued candy.</p>';$("detail").showModal()};
$("stop").onclick=()=>{stop=true;setStatus("Stopping after current candidate…")};
$("export").onclick=()=>{const blob=new Blob([JSON.stringify({results,audit},null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="candy-run.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
$("start").onclick=async()=>{if(active)return;active=true;stop=false;$("start").disabled=true;$("stop").disabled=false;for(const id of [...qualityKeys.map(k=>"weight-"+k),"qualityLow","qualityOff","qualityOpen","rules","resetRules"])$(id).disabled=true;try{
 const RTE=lockAuditRecognition(rules()),N=+$("population").value,S=+$("survivors").value,G=+$("iterations").value,B=+$("budget").value,mode=$("judge").value,pool=inventory.filter(x=>selected.has(x.id)),families=guide($("prompt").value);
 if(!Number.isInteger(N)||N<1||N>1000||!Number.isInteger(S)||S<1||S>N||!Number.isInteger(G)||G<1||G>30||!Number.isFinite(B)||B<=0||!pool.length)throw Error("Check population, survivors, iterations, budget and inventory.");
 if(mode!=="preview")await setupJudge(mode,$("device").value);
 await humanLink.connect(); // COORD(jaden): look for a human rating server once per run

 results=[];audit=[];page=60;$("generation").innerHTML='<option value="all">All iterations</option>';$("filter").value="all";$("audit").textContent="";$("export").disabled=false;rand=rng(+$("seed").value);let parents=[],archive=[];gallery(true);displayDiversity();$("progress").max=N*G;$("progress").value=0;
 for(let g=1;g<=G&&!stop;g++){const batch=[],seen=new Set(),familyCounts={},materialUse=materialContext(pool);let attempts=0;$("generation").insertAdjacentHTML("beforeend",'<option value="'+g+'">Iteration '+g+'</option>');
 while(batch.length<N&&!stop&&attempts++<N*250){const {parent,family}=chooseFamily(families,parents,familyCounts,N,RTE.T,RTE.E,RTE.MT);const x=generate(family,pool,RTE.R,RTE.T,B,parent,materialUse);if(!x)continue;const sig=signature(x);if(seen.has(sig))continue;seen.add(sig);recordMaterials(x.parts,materialUse);familyCounts[family]=(familyCounts[family]||0)+1;x.id="G"+g+"-"+String(batch.length+1).padStart(3,"0");x.generation=g;x.image=x.template?templateEngine.montage(x.parts):montage(x.parts);x.silhouette=silhouette(x.parts);setStatus("Iteration "+g+"/"+G+" · evaluating "+(batch.length+1)+"/"+N+" ("+mode+")");
 x.visual=await blindJudge(x.image,mode);if(x.visual)x.visual.fidelity=fidelity(x.visual.guess,x.family);x.score=x.visual?quality(x.visual,RTE.E):null;
 await humanLink.submit(x,RTE.E); // COORD(jaden): live link to the human rating server; does nothing unless one is running (see human-link.js)
 x.winner=false;x.selectionStatus=mode==="preview"?"unjudged":"pending";batch.push(x);results.push(x);$("progress").value=results.length;if(batch.length%10===0)gallery();await new Promise(resolve=>setTimeout(resolve,0))}
 if(mode==="preview"){audit.push({generation:g,changes:["Preview only; no scores, survivors, or evolution."],admitted:batch.length,attempts})}else{parents=selectSurvivors(batch,S,RTE.E,archive);audit.push({...adapt(RTE,batch,parents,g,S,archive,audit.at(-1)),admitted:batch.length,attempts,materials:{uniqueCandyIDs:Object.keys(materialUse.ids).length,uniqueGeometryBins:Object.keys(materialUse.usage).length,morphologyCounts:materialUse.morphUsage},selected:parents.map(x=>x.id)});archive.push(...parents);}
 $("audit").textContent=JSON.stringify(audit,null,2);displayDiversity();gallery();if(batch.length<N&&!stop){setStatus("Insufficient distinct feasible candidates: "+batch.length+"/"+N);break}
 }
 if(stop)setStatus("Stopped · "+results.length+" retained");else if(results.length===N*G)setStatus("Complete · "+results.length+" rendered candidates · "+audit.filter(x=>x.diversity&&!x.diversity.pass).length+" diversity-failed iterations.");$("rules").value=JSON.stringify(RTE,null,2);refreshQualityControls()
 }catch(e){setStatus("Run error: "+e.message);gallery()}finally{active=false;$("start").disabled=false;$("stop").disabled=true;for(const id of [...qualityKeys.map(k=>"weight-"+k),"qualityLow","qualityOff","qualityOpen","rules","resetRules"])$(id).disabled=false}
};
fetch("assets/candy/catalog.json?v="+encodeURIComponent(ASSET_VERSION),{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Catalog HTTP "+r.status);return r.json()}).then(x=>{if(x.version!==ASSET_VERSION||!x.items.every(i=>i.geometry_version===2&&i.morphology?.kind&&i.morphology?.mesh))throw Error("Outdated candy catalog. Reload the latest deployment.");inventory=x.items;selected=new Set(inventory.map(x=>x.id));showMorphologies();showInventory();$("start").disabled=false;setStatus(inventory.length+" modeled candy assets ready · "+new Set(inventory.map(i=>i.morphology.kind)).size+" forms · renderer v4.")}).catch(e=>setStatus(e.message));
window.candyLab={get results(){return results},render,partMesh,morphology,oriented,collision,cost,defaults,get inventory(){return inventory}}; // COORD(jaden): opt-in (?recog) read-only handle for headless renders by recog/render.py; see AGENTS.md
