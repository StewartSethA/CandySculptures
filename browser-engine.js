
const $=id=>document.getElementById(id);
const defaults={R:{minParts:3,maxParts:12,minContactMM:3,glueCost:.025},T:{inherit:.65,detail:.35,mutation:.25},E:{fidelity:.30,recognizability:.25,completeness:.25,aesthetics:.20,diversity:.25},MR:{enabled:true,maxPartsLimit:18},MT:{adaptRate:.08},ME:{fixedAudit:{fidelity:.30,recognizability:.25,completeness:.25,aesthetics:.20}}};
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
const categories=Object.keys(grammars);
const vocabulary=[...categories,"boat","car","train","bird","fish","cat","horse","helicopter","rocket","ship","tree","person","animal","building","pile of candy","unrecognizable object"];
let inventory=[], selected=new Set(), results=[], audit=[], active=false, stop=false, page=60, rand=Math.random, clip=null, vlm=null, backend="";
const pick=a=>a[Math.floor(rand()*a.length)];
function rng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
function setStatus(s){$("status").textContent=s}
function filtered(){let q=$("search").value.toLowerCase();return inventory.filter(x=>(x.name+" "+x.type).toLowerCase().includes(q))}
function showInventory(){ $("selected").textContent=selected.size+" / "+inventory.length; $("inventory").innerHTML=filtered().map(x=>'<label class="item"><img loading="lazy" src="'+esc(x.image)+'" alt=""><input type="checkbox" data-id="'+x.id+'" '+(selected.has(x.id)?"checked":"")+'><span>'+esc(x.name)+'</span><small>'+esc(x.type)+' · $'+x.unit_cost_usd.toFixed(2)+'</small></label>').join("")}
$("inventory").onchange=e=>{if(e.target.dataset.id){e.target.checked?selected.add(e.target.dataset.id):selected.delete(e.target.dataset.id);$("selected").textContent=selected.size+" / "+inventory.length}};
$("search").oninput=showInventory;$("all").onclick=()=>{selected=new Set(inventory.map(x=>x.id));showInventory()};$("none").onclick=()=>{selected.clear();showInventory()};$("filtered").onclick=()=>{filtered().forEach(x=>selected.add(x.id));showInventory()};
$("rules").value=JSON.stringify(defaults,null,2);$("resetRules").onclick=()=>{$("rules").value=JSON.stringify(defaults,null,2)};
function rules(){let o=JSON.parse($("rules").value);for(let k of Object.keys(defaults))if(!o[k])throw Error("Missing rule "+k);for(const k of ["minParts","maxParts","minContactMM","glueCost"])if(!Number.isFinite(o.R[k])||o.R[k]<0)throw Error("Invalid R."+k);if(o.R.minParts<1||o.R.maxParts<o.R.minParts||o.R.maxParts>40||!Number.isInteger(o.R.minParts)||!Number.isInteger(o.R.maxParts))throw Error("Invalid part limits");for(const k of ["inherit","detail","mutation"])if(!Number.isFinite(o.T[k])||o.T[k]<0||o.T[k]>1)throw Error("Invalid T."+k);for(const k of ["fidelity","recognizability","completeness","aesthetics","diversity"])if(!Number.isFinite(o.E[k])||o.E[k]<0||o.E[k]>1)throw Error("Invalid E."+k);if(!["fidelity","recognizability","completeness","aesthetics"].some(k=>o.E[k]>0))throw Error("Positive individual E weight required");if(!Number.isFinite(o.MT.adaptRate)||o.MT.adaptRate<0||o.MT.adaptRate>1||!Number.isFinite(o.MR.maxPartsLimit))throw Error("Invalid meta rule");for(const k of ["fidelity","recognizability","completeness","aesthetics"])if(!Number.isFinite(o.ME.fixedAudit[k])||o.ME.fixedAudit[k]<0)throw Error("Invalid audit weights");if(!Object.values(o.ME.fixedAudit).some(x=>x>0))throw Error("Positive audit weight required");return o}
function oriented(item,role){const d=[...item.dimensions_mm].sort((a,b)=>b-a);switch(role){case"tall":return[d[1],d[2],d[0]];case"longY":return[d[1],d[0],d[2]];case"wheel":return[d[0],d[2],d[1]];default:return d}}
function choose(pool,role){let group=pool.filter(x=>role==="wheel"?["cup","hard","roll"].includes(x.type):role==="small"?Math.max(...x.dimensions_mm)<50:role==="flat"?["bar","box","pouch"].includes(x.type):role==="tall"?["bar","roll","box"].includes(x.type):Math.max(...x.dimensions_mm)>40);return pick(group.length?group:pool)}
function collision(a,b){return a.p.every((x,i)=>Math.abs(x-b.p[i])<(a.d[i]+b.d[i])/2-1e-6)}
function cost(parts,R){return parts.reduce((s,p)=>s+p.item.unit_cost_usd,0)+Math.max(0,parts.length-1)*R.glueCost}
function generate(family,pool,R,T,budget,parent){
 const parts=[], map=new Map(), template=grammars[family].map(x=>[...x]);let failed=0;
 if(rand()<T.detail)template.push([0,2,1,rand()*1.6-.8,"small"]);
 if(rand()<T.detail)template.push([0,0,-1,0,"small"]);
 if(parent&&rand()<T.mutation)template.push([0,pick([0,1,2]),pick([-1,1]),rand()*1.8-.9,"small"]);
 for(let i=0;i<Math.min(template.length,R.maxParts);i++){
  let [orig,axis,sign,offset,role]=template[i];if(i>0&&!map.has(orig)){failed++;continue}if(i>0)orig=map.get(orig);
  let prior=parent?.parts[i]?.item;let item=prior&&rand()>T.mutation&&pool.some(x=>x.id===prior.id)?prior:choose(pool,role);let d=oriented(item,role),p=[0,0,0],contact=null;
  if(i>0){let a=parts[orig];p=[...a.p];p[axis]+=sign*(a.d[axis]+d[axis])/2;let transverse=axis===0?1:0;p[transverse]+=offset*(a.d[transverse]+d[transverse])/2*.75;
   contact=[0,1,2].filter(k=>k!==axis).map(k=>Math.min(a.p[k]+a.d[k]/2,p[k]+d[k]/2)-Math.max(a.p[k]-a.d[k]/2,p[k]-d[k]/2));
   if(contact.some(x=>x<R.minContactMM)){failed++;continue}
  }
  let part={item,d,p,parent:i===0?-1:orig,axis,sign,contact};
  if(parts.some(a=>collision(a,part))||cost([...parts,part],R)>budget+1e-8){failed++;continue}
  map.set(i,parts.length);parts.push(part)
 }
 if(parts.length<R.minParts)return null;
 return {family,parts,failed,cost:cost(parts,R),minutes:2+1.25*(parts.length-1)+.35*parts.filter(p=>p.axis===2&&p.sign<0).length}
}
// Orthographic 3D cuboid mesh renderer, no metadata or captions in judge images.
function shade(hex,k){const v=parseInt(hex.slice(1),16);return "#"+[v>>16&255,v>>8&255,v&255].map(x=>Math.round(cap(x*k,0,255)).toString(16).padStart(2,"0")).join("")}
function render(parts,azimuth,elevation=.43,size=256){
 const c=document.createElement("canvas");c.width=c.height=size;const ctx=c.getContext("2d");ctx.fillStyle="#f5f2ec";ctx.fillRect(0,0,size,size);
 const ca=Math.cos(azimuth),sa=Math.sin(azimuth),ce=Math.cos(elevation),se=Math.sin(elevation);const project=([x,y,z])=>[ca*x-sa*y,-se*(sa*x+ca*y)-ce*z,ce*(sa*x+ca*y)-se*z];
 const faceIds=[[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6],[0,1,3,2],[4,6,7,5]];
 const lights=[.76,.93,.66,.88,.58,1.12],faces=[],points=[];
 for(const part of parts){const v=Array.from({length:8},(_,i)=>project(part.p.map((x,k)=>x+((i>>k&1)?1:-1)*part.d[k]/2)));points.push(...v);faceIds.forEach((idx,i)=>{const q=idx.map(k=>v[k]);faces.push({q,depth:q.reduce((s,p)=>s+p[2],0)/4,color:shade(part.item.color,lights[i]),part,face:i})})}
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);const scale=(size-34)/Math.max(1,xmax-xmin,ymax-ymin),ox=size/2-(xmax+xmin)/2*scale,oy=size/2-(ymax+ymin)/2*scale;
 faces.sort((a,b)=>a.depth-b.depth);
 for(const f of faces){ctx.beginPath();f.q.forEach((p,i)=>i?ctx.lineTo(ox+p[0]*scale,oy+p[1]*scale):ctx.moveTo(ox+p[0]*scale,oy+p[1]*scale));ctx.closePath();ctx.fillStyle=f.color;ctx.fill();ctx.strokeStyle="#28212a45";ctx.lineWidth=.7;ctx.stroke()}
 return c
}
function montage(parts){const c=document.createElement("canvas");c.width=512;c.height=256;const x=c.getContext("2d");x.drawImage(render(parts,.65),0,0);x.drawImage(render(parts,2.25),256,0);return c.toDataURL("image/png")}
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
 const labels=[...vocabulary.map(labelFor),...pairs.flat()];const output=await clip(image,labels,{hypothesis_template:"{}"});const scores=Object.fromEntries(output.map(x=>[x.label,x.score]));const ranked=vocabulary.map(x=>({label:x,score:scores[labelFor(x)]||0})).sort((a,b)=>b.score-a.score);const p=([a,b])=>(scores[a]||0)/Math.max(1e-12,(scores[a]||0)+(scores[b]||0));
 let guess=ranked[0].label,freeGuess=null;
 if(mode==="vlm"){const {processor,model}=vlm;const messages=[{role:"user",content:[{type:"image"},{type:"text",text:"The image shows two views of a single candy sculpture. What object does it look like? Give only the object name, or unknown."}]}];const text=processor.apply_chat_template(messages,{add_generation_prompt:true});const inputs=await processor(text,[await lib.RawImage.read(image)],{do_image_splitting:false});const ids=await model.generate({...inputs,max_new_tokens:20,do_sample:false});const newIds=ids.slice(null,[inputs.input_ids.dims[1],null]);freeGuess=processor.batch_decode(newIds,{skip_special_tokens:true})[0].trim();guess=freeGuess||"unknown"}
 // Essential-part questions are derived only from the blind CLIP guess, never the target.
 const expected=visualFeatures[ranked[0].label]||[],featureScores={};
 if(expected.length){const prompts=expected.flatMap(k=>["a candy sculpture with "+k,"a candy sculpture lacking "+k.replace(/^visible /,"")]);const out=await clip(image,prompts,{hypothesis_template:"{}"});const vals=Object.fromEntries(out.map(x=>[x.label,x.score]));expected.forEach((k,i)=>{const a=vals[prompts[2*i]]||0,b=vals[prompts[2*i+1]]||0;featureScores[k]=a/Math.max(1e-12,a+b)})}
 const genericCompleteness=p(pairs[1]);const completeness=expected.length?Math.min(genericCompleteness,...Object.values(featureScores)):genericCompleteness;
 return {guess,freeGuess,clipGuess:ranked[0].label,top:ranked.slice(0,5),recognizability:p(pairs[0]),completeness,genericCompleteness,featureScores,aesthetics:p(pairs[2])}
}
const synonyms={"sailboat":["sailboat","sailing boat"],"race car":["race car","racing car"],"locomotive":["locomotive","train","steam engine"],"airplane":["airplane","aeroplane","plane"],"house":["house"],"robot":["robot"],"dog":["dog","puppy"],"truck":["truck","lorry"]};
function fidelity(guess,family){const g=guess.toLowerCase().replace(/[^a-z0-9 ]/g," ").trim();return (synonyms[family]||[family]).some(x=>g===x||(" "+g+" ").includes(" "+x+" "))?1:0}
function quality(v,weights){let keys=["fidelity","recognizability","completeness","aesthetics"];return keys.reduce((s,k)=>s+(weights[k]||0)*v[k],0)/keys.reduce((s,k)=>s+(weights[k]||0),0)}
function distance(a,b){const la=a.visual?.clipGuess||a.family,lb=b.visual?.clipGuess||b.family;const A=new Set(a.parts.map(p=>p.item.type)),B=new Set(b.parts.map(p=>p.item.type));const union=new Set([...A,...B]);const j=1-[...A].filter(x=>B.has(x)).length/union.size;return .65*Number(la!==lb)+.25*j+.1*Math.min(1,Math.abs(a.parts.length-b.parts.length)/8)}
function selectSurvivors(batch,n,E){const left=[...batch].sort((a,b)=>(b.score??0)-(a.score??0));const out=[];while(left.length&&out.length<n){let best=0,max=-Infinity;left.forEach((a,i)=>{const novelty=out.length?Math.min(...out.map(b=>distance(a,b))):0;const v=(a.score??0)+E.diversity*novelty;if(v>max){best=i;max=v}});const a=left.splice(best,1)[0];a.winner=true;out.push(a)}return out}
function signature(a){return a.parts.map(p=>p.item.id+":"+p.p.map(x=>x.toFixed(2)).join(",")+":"+p.d.join(",")).join("|")}
function adapt(o,batch,winners,g){const before=clone(o),changes=[];if(!o.MR.enabled||!winners.length||!winners[0].visual)return {generation:g,before,after:clone(o),changes:["No meta adaptation (disabled or unjudged)."]};
 const avg=k=>winners.reduce((s,x)=>s+x.visual[k],0)/winners.length;const rate=o.MT.adaptRate;
 if(avg("completeness")<.60&&o.R.maxParts<o.MR.maxPartsLimit){o.R.maxParts++;o.T.detail=cap(o.T.detail+rate);changes.push("R maxParts and T detail increased because survivor visual completeness was below 0.60.")}
 if(avg("recognizability")<.55){o.T.mutation=cap(o.T.mutation+rate);changes.push("T mutation increased because recognition was weak.")}
 // Counterfactual E selection on the same batch, compared using fixed audit. Not held-out validation.
 const base=winners.reduce((s,x)=>s+quality(x.visual,o.ME.fixedAudit),0)/winners.length;
 const proposal=clone(o.E);proposal.completeness=cap(proposal.completeness+rate);const temp=batch.map(x=>({...x,score:quality(x.visual,proposal),winner:false}));const trial=selectSurvivors(temp,winners.length,proposal);const val=trial.reduce((s,x)=>s+quality(x.visual,o.ME.fixedAudit),0)/trial.length;
 if(val>base+1e-6){o.E=proposal;changes.push("E completeness weight increased: same-batch fixed audit "+base.toFixed(4)+" → "+val.toFixed(4));}else changes.push("E proposal rejected: fixed audit "+base.toFixed(4)+" vs "+val.toFixed(4));
 return {generation:g,before,after:clone(o),changes,audit:{baseline:base,trial:val}}
}
function guide(text){let q=text.toLowerCase();const alias={"race car":/\b(car|vehicle|cars|vehicles)\b/,"airplane":/\b(plane|planes|aircraft|aviation)\b/,"sailboat":/\b(boat|boats|sailing|ship|ships)\b/,"locomotive":/\b(train|trains|railroad)\b/,"dog":/\b(animal|animals|pet|pets)\b/};const found=categories.filter(k=>q.includes(k)||alias[k]?.test(q));return found.length?found:categories}
function gallery(reset=false){if(reset)page=60;let a=results.filter(x=>($("generation").value==="all"||String(x.generation)===$("generation").value)&&($("filter").value==="all"||($("filter").value==="winners"?x.winner:!x.winner))).sort((a,b)=>(b.score??-1)-(a.score??-1)||a.id.localeCompare(b.id));$("count").textContent=results.length;$("wins").textContent=results.filter(x=>x.winner).length;const judged=results.filter(x=>x.score!==null);$("best").textContent=judged.length?Math.max(...judged.map(x=>x.score*100)).toFixed(1):"—";$("summary").textContent=a.length+" displayed matches · showing "+Math.min(a.length,page)+" · individual quality order";$("gallery").innerHTML=a.slice(0,page).map(x=>'<article class="candidate '+(x.winner?"winner":"")+'"><img loading="lazy" src="'+x.image+'" alt="Two views of sculpture '+x.id+'"><div class="info"><span class="tag">'+(x.winner?"SURVIVOR":x.score===null?"UNJUDGED":"REJECTED")+'</span><div class="score">'+(x.score===null?"—":(100*x.score).toFixed(1))+'</div><h3>'+esc(x.visual?.guess||"Unjudged")+'</h3><small>Intent: '+esc(x.family)+' · '+x.id+' · $'+x.cost.toFixed(2)+'</small><p><button class="secondary" data-detail="'+x.id+'">Details / assembly</button></p></div></article>').join("");$("more").hidden=page>=a.length}
$("generation").onchange=$("filter").onchange=()=>gallery(true);$("more").onclick=()=>{page+=60;gallery()};$("close").onclick=()=>$("detail").close();$("gallery").onclick=e=>{const x=results.find(x=>x.id===e.target.dataset.detail);if(!x)return;let counts={};x.parts.forEach(p=>counts[p.item.name]=(counts[p.item.name]||0)+1);$("detailBody").innerHTML='<h2>'+esc(x.id+" · "+x.family)+'</h2><img src="'+x.image+'"><p>Blind guess: '+esc(x.visual?.guess||"Unjudged")+'</p><p>Individual score: '+(x.score===null?"not evaluated":(x.score*100).toFixed(1))+' · Cost $'+x.cost.toFixed(2)+' · Time '+x.minutes.toFixed(1)+' min · '+(x.parts.length-1)+' joints · '+(x.parts.length<=5?"easy":x.parts.length<=8?"moderate":"challenging")+' (estimated)</p><pre>'+esc(JSON.stringify(x.visual,null,2))+'</pre><h3>Ingredients</h3><ul>'+Object.entries(counts).map(([k,v])=>'<li>'+v+' × '+esc(k)+'</li>').join("")+'</ul><h3>Assembly (approximate)</h3><ol>'+x.parts.map((p,i)=>'<li>'+esc(i===0?"Start with "+p.item.name+" at origin.":"Hot-glue "+p.item.name+" to piece "+(p.parent+1)+" on its "+["X","Y","Z"][p.axis]+(p.sign>0?"+":"−")+" face. Center in mm: "+p.p.map(n=>n.toFixed(1)).join(", ")+". Hold until set.")+'</li>').join("")+'</ol><p class="notice">Assembly and support are not physically validated. Do not eat glued candy.</p>';$("detail").showModal()};
$("stop").onclick=()=>{stop=true;setStatus("Stopping after current candidate…")};
$("export").onclick=()=>{const blob=new Blob([JSON.stringify({results,audit},null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="candy-run.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
$("start").onclick=async()=>{if(active)return;active=true;stop=false;$("start").disabled=true;$("stop").disabled=false;try{
 const RTE=rules(),N=+$("population").value,S=+$("survivors").value,G=+$("iterations").value,B=+$("budget").value,mode=$("judge").value,pool=inventory.filter(x=>selected.has(x.id)),families=guide($("prompt").value);
 if(!Number.isInteger(N)||N<1||N>1000||!Number.isInteger(S)||S<1||S>N||!Number.isInteger(G)||G<1||G>30||!Number.isFinite(B)||B<=0||!pool.length)throw Error("Check population, survivors, iterations, budget and inventory.");
 if(mode!=="preview")await setupJudge(mode,$("device").value);
 results=[];audit=[];page=60;$("generation").innerHTML='<option value="all">All iterations</option>';$("filter").value="all";$("audit").textContent="";$("export").disabled=false;rand=rng(+$("seed").value);let parents=[];gallery(true);$("progress").max=N*G;$("progress").value=0;
 for(let g=1;g<=G&&!stop;g++){const batch=[],seen=new Set();let attempts=0;$("generation").insertAdjacentHTML("beforeend",'<option value="'+g+'">Iteration '+g+'</option>');
 while(batch.length<N&&!stop&&attempts++<N*250){const parent=parents.length&&rand()<RTE.T.inherit?pick(parents):null;const family=parent&&families.includes(parent.family)?parent.family:pick(families);const x=generate(family,pool,RTE.R,RTE.T,B,parent);if(!x)continue;const sig=signature(x);if(seen.has(sig))continue;seen.add(sig);x.id="G"+g+"-"+String(batch.length+1).padStart(3,"0");x.generation=g;x.image=montage(x.parts);setStatus("Iteration "+g+"/"+G+" · evaluating "+(batch.length+1)+"/"+N+" ("+mode+")");
 x.visual=await blindJudge(x.image,mode);if(x.visual)x.visual.fidelity=fidelity(x.visual.guess,x.family);x.score=x.visual?quality(x.visual,RTE.E):null;x.winner=false;batch.push(x);results.push(x);$("progress").value=results.length;if(batch.length%10===0)gallery();await new Promise(resolve=>setTimeout(resolve,0))}
 if(mode==="preview"){audit.push({generation:g,changes:["Preview only; no scores, survivors, or evolution."],admitted:batch.length,attempts})}else{parents=selectSurvivors(batch,Math.min(S,batch.length),RTE.E);audit.push({...adapt(RTE,batch,parents,g),admitted:batch.length,attempts,selected:parents.map(x=>x.id)})}
 $("audit").textContent=JSON.stringify(audit,null,2);gallery();if(batch.length<N&&!stop){setStatus("Insufficient distinct feasible candidates: "+batch.length+"/"+N);break}
 }
 if(stop)setStatus("Stopped · "+results.length+" retained");else if(results.length===N*G)setStatus("Complete · "+results.length+" rendered candidates.");$("rules").value=JSON.stringify(RTE,null,2)
 }catch(e){setStatus("Run error: "+e.message);gallery()}finally{active=false;$("start").disabled=false;$("stop").disabled=true}
};
fetch("assets/candy/catalog.json").then(r=>{if(!r.ok)throw Error("Catalog HTTP "+r.status);return r.json()}).then(x=>{inventory=x.items;selected=new Set(inventory.map(x=>x.id));showInventory();$("start").disabled=false;setStatus(inventory.length+" modeled candy assets ready. Choose a judge and run.")}).catch(e=>setStatus(e.message));
