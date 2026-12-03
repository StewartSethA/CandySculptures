import numpy as np, random, itertools, math, json, os, copy, html, collections
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
ROOT=Path(__file__).parent
# dimensions mm, package price, pieces, mass g, color, shape, source
CAT={
'life':('Life Savers roll',(78,22,22),1.19,1,32,'#e9b943','cyl','https://www.walmart.com/ip/48320768'),
'mint':('Starlight peppermint',(8,23,23),1.58,55,5,'#f7efdf','mint','https://www.walmart.com/ip/21778144'),
'hershey':('Hershey snack-size bar',(66,29,7),2.92,10,13,'#75412f','box','https://www.walmart.com/tp/minatures-candy'),
'kitkat':('Kit Kat snack-size',(48,30,12),2.92,10,14,'#db332d','box','https://www.walmart.com/tp/minatures-candy'),
'smart':('Smarties roll',(43,13,13),9,120,7,'#afcbe4','cyl','https://www.walmart.com/c/kp/rolling-candy'),
'air':('Airheads bar',(105,29,5),1.97,6,16,'#237ac5','box','https://www.walmart.com/ip/38323275'),
'nerds':('Nerds theater box',(145,75,20),1,1,142,'#8b50c4','box','https://www.walmart.com/c/kp/boxes-candy'),
'milk':('Milk Duds theater box',(145,75,22),1,1,142,'#e5a52c','box','https://www.walmart.com/c/kp/boxes-candy')}
FAMS=['locomotive','airplane','robot','tower','race car','sailboat','butterfly','gift sculpture','bridge','satellite']
PERM={'x':(0,1,2),'y':(1,0,2),'z':(1,2,0),'flat':(1,2,0)}
# cylinder local long axis x; for boxes x=flat, y=turned flat, z=upright.
class Build:
 def __init__(self,fam): self.fam=fam; self.p=[];self.j=[]; self.misses=0
 def root(self,k,o='x'):
  self.p=[dict(k=k,o=o,c=[0.,0.,0.],d=[CAT[k][1][i] for i in PERM[o]],parent=-1,axis=2,sign=1)];return 0
 def add(self,p,k,axis,sign,o='x',offset=(0,0,0)):
  if p is None:return None
  a=self.p[p];d=np.array([CAT[k][1][i] for i in PERM[o]],float);c=np.array(a['c'],float)+np.array(offset,float);c[axis]=a['c'][axis]+sign*(a['d'][axis]+d[axis])/2
  # parent must overlap on both transverse dimensions; exact face contact and no AABB overlap elsewhere
  overlap=np.minimum(np.array(a['c'])+np.array(a['d'])/2,c+d/2)-np.maximum(np.array(a['c'])-np.array(a['d'])/2,c-d/2)
  if any(overlap[i]<3 for i in range(3) if i!=axis):self.misses+=1;return None
  for b in self.p:
   if np.all((np.array(b['d'])+d)/2-np.abs(np.array(b['c'])-c)>0.001): self.misses+=1;return None
  self.p.append(dict(k=k,o=o,c=c.tolist(),d=d.tolist(),parent=p,axis=axis,sign=sign));self.j.append(float(np.prod([overlap[i] for i in range(3) if i!=axis])));return len(self.p)-1

def make(fam,rng,T):
 b=Build(fam); base=rng.choice(['hershey','kitkat','nerds','milk']); long=rng.choice(['life','smart']); plate=rng.choice(['hershey','kitkat','air']); small=rng.choice(['smart','mint']); detail=rng.random()<T['detail']; n=rng.choice([1,2]);
 if fam in ['locomotive','race car']:
  b.root(base); body=b.add(0,long if fam=='locomotive' else plate,2,1,'x',(-8,0,0));
  if fam=='locomotive': cab=b.add(0,'kitkat',2,1,'z',(b.p[0]['d'][0]/2-13,0,0)); b.add(body,'smart',2,1,'z',(-10,0,0)) if detail else None
  for s in [-1,1]:
   for x in [-b.p[0]['d'][0]*.30,b.p[0]['d'][0]*.30]: b.add(0,'mint',1,s,'y',(x,0,-b.p[0]['d'][2]/2+4))
  if fam=='race car' and detail:b.add(0,'air',2,1,'y',(b.p[0]['d'][0]/2-8,0,0))
 elif fam=='airplane':
  b.root(long); wing=b.add(0,plate,2,-1,'y'); b.add(0,'kitkat',2,1,'z',(b.p[0]['d'][0]/2-8,0,0));
  for s in [-1,1]:b.add(wing,'smart',1,s,'y') if detail else None
  b.add(0,'mint',0,-1,'x')
 elif fam=='robot':
  b.root(rng.choice(['kitkat','nerds','milk']),'z'); head=b.add(0,'kitkat',2,1,'x');
  for s in [-1,1]:
   b.add(0,'smart',0,s,'z',(0,0,7));leg=b.add(0,'smart',2,-1,'z',(s*b.p[0]['d'][0]*.26,0,0)); b.add(leg,'kitkat',2,-1) if detail else None
  b.add(head,'mint',1,-1,'y') if detail else None
 elif fam=='tower':
  b.root(base); p=0
  for i in range(n+1):p=b.add(p,rng.choice(['life','smart','kitkat']),2,1,'z')
  b.add(p,'mint',2,1,'z');
  if detail:b.add(0,'kitkat',0,-1);b.add(0,'kitkat',0,1)
 elif fam=='sailboat':
  b.root(base); mast=b.add(0,'life',2,1,'z');b.add(mast,'air',0,1,'z',(0,0,-10));
  if detail:b.add(0,'kitkat',0,-1);b.add(0,'kitkat',0,1)
 elif fam=='butterfly':
  b.root('smart','x');
  for s in [-1,1]:
   b.add(0,plate,1,s,'y',(-10,0,0));b.add(0,'kitkat',1,s,'y',(14,0,0));
  b.add(0,'mint',0,-1,'x');
  if detail:b.add(0,'mint',0,1,'x')
 elif fam=='gift sculpture':
  b.root(base);top=b.add(0,'kitkat',2,1,'y');b.add(top,'mint',2,1,'z');
  for s in [-1,1]:b.add(top,'smart',0,s,'x') if detail else None
 elif fam=='bridge':
  b.root(rng.choice(['nerds','milk','hershey']));
  for s in [-1,1]:
   p=b.add(0,'kitkat',2,-1,'z',(s*b.p[0]['d'][0]*.36,0,0));b.add(p,'hershey',2,-1,'y') if detail else None
  if detail:b.add(0,'smart',1,1,'x');b.add(0,'smart',1,-1,'x')
 else:
  b.root('kitkat','z');
  for s in [-1,1]:b.add(0,'air',0,s,'y');
  p=b.add(0,'smart',2,1,'z');b.add(p,'mint',2,1,'z');
  if detail:b.add(0,'mint',1,-1,'y')
 return b

def metrics(b):
 p=b.p; n=len(p); c=np.array([v['c'] for v in p]); d=np.array([v['d'] for v in p]); lo=(c-d/2).min(0);hi=(c+d/2).max(0); mass=np.array([CAT[v['k']][4] for v in p]);com=(c*mass[:,None]).sum(0)/mass.sum(); ground=np.where(c[:,2]-d[:,2]/2<=lo[2]+1)[0]; low=(c[ground]-d[ground]/2).min(0);high=(c[ground]+d[ground]/2).max(0); margin=min(np.min(com[:2]-low[:2]),np.min(high[:2]-com[:2])); balance=float(np.clip(.5+margin/35,0,1)); contact=float(np.mean(np.minimum(1,np.array(b.j)/180))) if b.j else 0; cost=sum(CAT[v['k']][2]/CAT[v['k']][3] for v in p)+.025*(n-1); time=round(2+1.25*(n-1)+.35*sum(v['axis']!=2 or v['sign']==-1 for v in p[1:]),1); feasibility=.55*balance+.45*contact; # projected AABB contact proxy, not measured bond strength
 kinds=len(set(v['k'] for v in p)); symmetry=1-min(1,abs(sum(c[:,1]))/(max(1,np.abs(c[:,1]).sum()))); completeness=min(1,n/({'locomotive':7,'airplane':4,'robot':6,'tower':4,'race car':6,'sailboat':3,'butterfly':5,'gift sculpture':3,'bridge':3,'satellite':4}[b.fam])); quality=[.55*completeness+.25*symmetry+.2*min(1,kinds/4),completeness,.55*min(1,kinds/4)+.45*min(1,n/7),feasibility,max(0,1-cost/5)]; feat=np.array([*(hi-lo)/160,n/12,kinds/6,balance]);tech=np.array([sum(v['axis']==i for v in p[1:])/max(1,n-1) for i in range(3)]+[sum(v['sign']==-1 for v in p[1:])/max(1,n-1)]);return dict(family=b.fam,pieces=p,joints=b.j,failed_ops=b.misses,cost=round(cost,2),minutes=time,complexity=n-1,difficulty='Easy' if n<=5 and balance>=.65 else ('Moderate' if n<=8 and balance>=.35 else 'Challenging'),quality=list(map(float,quality)),feat=feat.tolist(),tech=tech.tolist(),balance=balance,contact=contact,dimensions=(hi-lo).tolist(),com=com.tolist())

R={'max_parts':6,'max_cost':3.,'min_balance':.15};T={'families':FAMS[:5],'detail':.30,'inherit':.65};E=[.15,.15,.15,.10,.05,.20,.10,.10];AUDIT=[.12,.14,.10,.20,.06,.20,.10,.08]
COMB=np.array(list(itertools.combinations(range(40),5)),dtype=np.int16); pairs=list(itertools.combinations(range(5),2))
def sig(a):return (a['family'],tuple((p['k'],p['o'],tuple(p['c'])) for p in a['pieces']))
def batch(R,T,parents,seed):
 rng=random.Random(seed); out=[];seen=set(); tries=0
 while len(out)<40 and tries<10000:
  tries+=1; fam=rng.choice(parents)['family'] if parents and rng.random()<T['inherit'] else rng.choice(T['families']);
  if fam not in T['families']:fam=rng.choice(T['families'])
  a=metrics(make(fam,rng,T)); key=sig(a)
  if len(a['pieces'])<=R['max_parts'] and len(a['pieces'])>=3 and a['cost']<=R['max_cost'] and a['balance']>=R['min_balance'] and key not in seen:out.append(a);seen.add(key)
 if len(out)!=40:raise RuntimeError(('batch insufficient',len(out),R,T))
 return out

def evaluate_batch(b,E):
 q=np.array([a['quality'] for a in b],np.float32); f=np.array([a['feat'] for a in b]);t=np.array([a['tech'] for a in b]); fam=np.array([a['family'] for a in b]); d=np.stack([fam[:,None]!=fam[None,:],np.minimum(1,np.abs(f[:,None,:]-f[None,:,:]).mean(2)*2),np.abs(t[:,None,:]-t[None,:,:]).mean(2)*2],axis=2).astype(np.float32); individual=q@np.array(E[:5],np.float32); pair=d@np.array(E[5:],np.float32); scores=individual[COMB].mean(1);
 for i,j in pairs:scores+=pair[COMB[:,i],COMB[:,j]]/10
 k=int(np.argmax(scores));ix=COMB[k].tolist(); return ix,float(scores[k]),q,d

def collection_score(ix,q,d,w):return float(np.mean(q[ix],axis=0)@w[:5]+np.mean([d[ix[i],ix[j]] for i,j in pairs],axis=0)@w[5:])
def trial(R,T,E,parents,seed):
 b=batch(R,T,parents,seed); ix,score,q,d=evaluate_batch(b,E);return b,ix,score,collection_score(ix,q,d,AUDIT)

# Render all actual pieces using orthographic projection of oriented mesh faces, flat shaded.
from PIL import ImageColor
FONT=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
BOLD=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
LABEL={'life':'LIFE SAVERS','mint':'','hershey':'HERSHEY’S','kitkat':'KIT KAT','smart':'SMARTIES','air':'AIRHEADS','nerds':'NERDS','milk':'MILK DUDS'}
def mesh(v):
 k=v['k'];a=CAT[k]
 # catalog tuple: name,d,price,count,mass,color,shape,url
 shape=a[6]; dims=np.array(a[1]); col=ImageColor.getrgb(a[5]); faces=[]
 if shape=='box':
  h=dims/2; verts=np.array(list(itertools.product(*[[-x,x] for x in h]))); ids=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]];faces=[(verts[i],col) for i in ids]
 else:
  h=dims/2; N=24; ang=np.arange(N)*2*np.pi/N; ring=np.stack([np.zeros(N),h[1]*np.cos(ang),h[2]*np.sin(ang)],1); l=ring.copy();r=ring.copy();l[:,0]=-h[0];r[:,0]=h[0];
  for i in range(N):
   j=(i+1)%N; color=col if shape!='mint' else ((214,55,48) if i%4<2 else col);faces.append((np.array([l[i],l[j],r[j],r[i]]),color))
  for side in [l,r]:
   for i in range(N):
    j=(i+1)%N; color=(214,55,48) if shape=='mint' and i%4<2 else col;faces.append((np.array([side.mean(0),side[i],side[j]]),color))
 perm=PERM[v['o']];return [(pts[:,perm]+v['c'],co) for pts,co in faces]
def render(a,path,view=(1,-1.6,1.15),size=(420,300)):
 W,H=size; im=Image.new('RGB',size,'#f6f3ed'); draw=ImageDraw.Draw(im); cam=np.array(view,float);cam/=np.linalg.norm(cam);right=np.cross([0,0,1],cam);right/=np.linalg.norm(right);up=np.cross(cam,right); allfaces=[(pts,col,v) for v in a['pieces'] for pts,col in mesh(v)]; allpts=np.concatenate([p for p,_,_ in allfaces]); proj=np.stack([allpts@right,-allpts@up],1);mn=proj.min(0);mx=proj.max(0);sc=min((W-48)/max(1,mx[0]-mn[0]),(H-65)/max(1,mx[1]-mn[1]));origin=np.array([W/2,(H-18)/2])-(mn+mx)/2*sc
 def xy(p):return tuple((np.array([p@right,-p@up])*sc+origin).tolist())
 # face visibility via outward normal determined relative to piece center
 visible=[]
 for p,col,v in allfaces:
  norm=np.cross(p[1]-p[0],p[2]-p[0]);norm=norm/(np.linalg.norm(norm) or 1);center=p.mean(0);norm*=1 if np.dot(norm,center-v['c'])>=0 else -1
  if norm@cam<.025:continue
  lighting=.64+.36*max(0,norm@np.array([-.25,-.45,.86])); color=tuple(int(x*lighting) for x in col);visible.append((center@cam,p,color,v,norm))
 for _,p,col,v,norm in sorted(visible,key=lambda x:x[0]):
  draw.polygon([xy(x) for x in p],fill=col)
  if len(p)==4 and CAT[v['k']][6]=='box':
   draw.line([xy(x) for x in list(p)+[p[0]]],fill=tuple(int(x*.76) for x in col),width=1)
   if abs(norm[2])>.8 or abs(norm[1])>.8:
    pp=[xy(x) for x in p];ww=max(x[0] for x in pp)-min(x[0] for x in pp);hh=max(x[1] for x in pp)-min(x[1] for x in pp)
    if ww>60 and hh>18:draw.text(xy(p.mean(0)),LABEL[v['k']],font=FONT,anchor='mm',fill='#fff5dc',stroke_width=0)
 draw.text((12,H-25),a['family'].upper(),font=BOLD,fill='#34404a');draw.text((W-12,H-25),f"{len(a['pieces'])} pcs | ${a['cost']:.2f}",font=FONT,anchor='ra',fill='#34404a');im.save(path)

def instructions(a):
 names=collections.Counter(v['k'] for v in a['pieces']);p=a['pieces']; dirs=['lengthwise (long dimension left-right)','crosswise (long dimension front-back)','upright (long dimension vertical)','upright']; out=[f"1. Label the first piece 1: {CAT[p[0]['k']][0]}, {dirs[list(PERM).index(p[0]['o'])]}. Hold it in the orientation shown; use a removable work surface or your hands, not a permanent support."]
 axisnames=[('left','right'),('front','back'),('bottom','top')]
 for i,v in enumerate(p[1:],2):
  par=p[v['parent']]; delta=np.array(v['c'])-par['c']; offsets=', '.join(f'{abs(delta[j]):.0f} mm toward {axisnames[j][int(delta[j]>0)]}' for j in range(3) if j!=v['axis'] and abs(delta[j])>.1); orient=dirs[list(PERM).index(v['o'])];out.append(f"{i}. Hot-glue piece {i}, {CAT[v['k']][0]} ({orient}), to the {axisnames[v['axis']][int(v['sign']>0)]} face of piece {v['parent']+1}"+(f", offset {offsets}" if offsets else ', centered')+'. Hold until set; turn the work as needed.')
 out.append('Let all joints cool. Check balance and bond strength before lifting. Do not eat glued items.');return '\n'.join(out)

def main():
 (ROOT/'renders').mkdir(exist_ok=True)
 R0=copy.deepcopy(R);T0=copy.deepcopy(T);E0=E.copy(); parents=[]; histories=[]; alltrials=[]
 for g in range(4):
  seed=2701+g*101; old=copy.deepcopy((R0,T0,E0)); b,ix,s,audit=trial(R0,T0,E0,parents,seed); changes=[]
  if g>0:
   # sequential counterfactuals on the same seeded generation; fixed independent audit selects each rule update
   for which,opts in [('R',[dict(R0,max_parts=10),dict(R0,max_cost=5),dict(R0,min_balance=.35)]),('T',[dict(T0,families=FAMS),dict(T0,detail=.75),dict(T0,inherit=.20)]),('E',[[.12,.12,.12,.18,.06,.20,.10,.10],[.12,.12,.12,.10,.04,.30,.10,.10],[.18,.18,.14,.12,.08,.12,.09,.09]])]:
    best=(audit,None,None)
    for opt in opts:
     rr,tt,ee=(opt,T0,E0) if which=='R' else ((R0,opt,E0) if which=='T' else (R0,T0,opt))
     try:res=trial(rr,tt,ee,parents,seed)
     except RuntimeError:continue
     alltrials.append(dict(generation=g,rule=which,proposal=opt,audit=res[3],baseline=audit))
     if res[3]>best[0]+1e-6:best=(res[3],opt,res)
    if best[1] is not None:
     if which=='R':R0=best[1]
     elif which=='T':T0=best[1]
     else:E0=best[1]
     b,ix,s,audit=best[2];changes.append(which)
  parents=[b[i] for i in ix];
  for i,x in enumerate(b):
   x['id']=f'G{g+1}-{i+1:02}';x['selected']=i in ix;x['instructions']=instructions(x);render(x,ROOT/'renders'/f"{x['id']}.png")
   if x['selected']:render(x,ROOT/'renders'/f"{x['id']}-back.png",view=(-1,1.6,.8))
  histories.append(dict(generation=g+1,R=copy.deepcopy(R0),T=copy.deepcopy(T0),E=E0.copy(),changed=changes,audit=audit,score=s,selected=ix,batch=b));print(g+1,changes,round(audit,4),[(p['family'],p['cost']) for p in parents],flush=True)
 data={'catalog':CAT,'audit_weights':AUDIT,'generations':histories,'meta_trials':alltrials,'seed':2701};(ROOT/'results.json').write_text(json.dumps(data,indent=2));
 # HTML report
 h=['<!doctype html><meta charset=utf-8><title>Candy creativity laboratory</title><style>body{font:16px system-ui;background:#f4f1ea;color:#27313b;margin:0 auto;max-width:1300px;padding:24px}h1{font-size:40px}h2{margin-top:48px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:16px}article{background:white;border:1px solid #ddd6c9;border-radius:10px;padding:12px;break-inside:avoid}article.win{border:3px solid #31805d}img{width:100%;border-radius:5px}pre{white-space:pre-wrap;font:14px system-ui}summary{cursor:pointer}small{color:#57616b}table{border-collapse:collapse;width:100%}td,th{padding:8px;text-align:left;border-bottom:1px solid #ddd}code{overflow-wrap:anywhere}a{color:#275c91}</style><h1>Candy Creativity Laboratory</h1><p>4 generations × 40 distinct candidates, exact five-member subset selection, procedural 3D meshes. Green borders mark survivors. Every bond is hot glue on intact wrappers. No physical tests; geometry, prices, difficulty, aesthetics and recognition are estimates/proxies.</p>']
 h.append('<h2>Catalog</h2><table><tr><th>Product</th><th>Estimated dimensions (mm)</th><th>Package price / count</th><th>Source</th></tr>')
 for k,v in CAT.items():h.append(f'<tr><td>{v[0]}</td><td>{v[1]}</td><td>${v[2]:.2f} / {v[3]}</td><td><a href="{v[7]}">Walmart</a></td></tr>')
 h.append('</table><p>Mint count estimated; other package counts as listed. Glue allowance $0.025/joint; no shipping/tax/tools.</p>')
 for gen in histories:
  h.append(f'<h2>Generation {gen["generation"]} | audit {gen["audit"]:.3f}</h2><p>Adopted changes: {", ".join(gen["changed"]) or "none"}. <code>R={html.escape(str(gen["R"]))}; T={html.escape(str(gen["T"]))}; E={gen["E"]}</code></p><div class=grid>')
  for x in sorted(gen['batch'],key=lambda a:not a['selected']):
   counts=collections.Counter(v['k'] for v in x['pieces']); ingredients=', '.join(f'{n} × {CAT[k][0]}' for k,n in counts.items());h.append(f'<article class={"win" if x["selected"] else "candidate"}><img loading=lazy src="renders/{x["id"]}.png"><h3>{x["id"]} · {x["family"]} {"★" if x["selected"] else ""}</h3><p>${x["cost"]:.2f} · {x["minutes"]} min · {x["difficulty"]} · {x["complexity"]} glue joints</p><p>{ingredients}; hot glue.</p><small>Balance proxy {x["balance"]:.2f} · contact proxy {x["contact"]:.2f} · size {" × ".join(str(round(v)) for v in x["dimensions"])} mm</small><details><summary>Assembly instructions & scores</summary><pre>{html.escape(x["instructions"])}</pre><p>Quality proxies: {", ".join(f"{v:.2f}" for v in x["quality"])}</p>'+ (f'<img loading=lazy src="renders/{x["id"]}-back.png">' if x['selected'] else '')+'</details></article>')
  h.append('</div>')
 h.append('<h2>Meta-level trial log</h2><table><tr><th>Generation</th><th>Rule</th><th>Proposal</th><th>Baseline</th><th>Trial audit</th></tr>');
 for t in alltrials:h.append(f'<tr><td>{t["generation"]+1}</td><td>{t["rule"]}</td><td>{html.escape(str(t["proposal"]))}</td><td>{t["baseline"]:.4f}</td><td>{t["audit"]:.4f}</td></tr>')
 h.append('</table>');(ROOT/'index.html').write_text(''.join(h))
 # final contact sheet
 im=Image.new('RGB',(840,900),'#f6f3ed');
 for j,x in enumerate([histories[-1]['batch'][i] for i in histories[-1]['selected']]):im.paste(Image.open(ROOT/'renders'/f"{x['id']}.png"),((j%2)*420,(j//2)*300))
 im.save(ROOT/'candy_finalists.png')
if __name__=='__main__':main()
