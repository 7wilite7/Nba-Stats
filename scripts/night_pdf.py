"""Build the nightly HitRateHub NBA props PDF: python scripts/night_pdf.py <US date> <out dir> <previous US date>."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
D=sys.argv[1]; OUT=sys.argv[2]; PREV=sys.argv[3]
g,logs,names,h2,rt,inj,sched=build.load()
LAD={'PTS':range(5,61,5),'REB':[3,5,7,10,13,15],'AST':[3,5,7,10,13],'3PM':range(1,9),'PRA':range(10,71,5),'PR':range(10,61,5),'PA':range(10,61,5),'RA':range(5,31,5)}
SN={'PTS':'points','REB':'rebounds','AST':'assists','3PM':'threes','PRA':'PRA','PR':'points + rebounds','PA':'points + assists','RA':'rebounds + assists'}
st_=lambda v:(v.get('official') or v.get('status') or '')
out={k for k,v in inj.items() if st_(v)=='Out'}
q={k for k,v in inj.items() if st_(v) in('Questionable','Doubtful','Day-To-Day')}
games=[x for x in sched if x['us_date']==D]
prev={x['home'] for x in sched if x['us_date']==PREV}|{x['away'] for x in sched if x['us_date']==PREV}
def title(n):
  t=' '.join(w.capitalize() for w in n.split())
  for a,b in [('Mccain','McCain'),('Gilgeous Alexander','Gilgeous-Alexander'),('Oneale',"O'Neale"),('Mcbride','McBride'),('Mccollum','McCollum'),('Lebron','LeBron'),('Demar','DeMar'),('Mcdaniels','McDaniels'),('Karl Anthony','Karl-Anthony'),('Og ','OG '),('Murray Boyles','Murray-Boyles'),('Lavine','LaVine'),('Mccullar','McCullar'),('Vj ','VJ '),('Alexander Walker','Alexander-Walker'),('Vanvleet','VanVleet'),('Deanthony','DeAnthony')]: t=t.replace(a,b)
  return t
def avgmin(k): r=logs.get(k,[]); return sum(x['min'] for x in r[-10:])/max(1,len(r[-10:]))
def notable(tm,S): return [title(k).split()[-1] for k,v in inj.items() if v.get('team')==tm and k in S and avgmin(k)>=18]
safe=[];risky=[];files=[]
for gm in games:
  rows=[];teamrow=[]
  for tm in (gm['away'],gm['home']):
    ps=[(k,r) for k,r in logs.items() if r and r[-1]['team']==tm and len(r)>=6 and k not in out and r[-1]['date']>='2026-11-15']
    ps=sorted(ps,key=lambda kr:-sum(x['min'] for x in kr[1][-5:]))[:6]
    for k,r in ps:
      cells=[]
      for st,L in LAD.items():
        s=[build.val(x['s'],st) for x in r]; best='–'; bt=None
        for t in L:
          h=sum(v>=t for v in s); l5=sum(v>=t for v in s[-5:]); l10=sum(v>=t for v in s[-10:])
          if h/len(s)>=0.8: best=f'{t}+\n{h}/{len(s)} ({l5}/5)'; bt=(t,h,len(s),l5)
          elif 0.5<=h/len(s)<0.8 and l5>=4 and l10>=7 and min(s[-5:])>=0.6*t and avgmin(k)>=24:
            risky.append(dict(k=k,tm=tm,g=f"{gm['away']} @ {gm['home']}",st=st,t=t,h=h,n=len(s),l5=l5,l10=l10,last=s[-5:]))
        cells.append(best)
        if bt and bt[1]>=bt[2]-1 and bt[3]==5 and k not in q: safe.append((bt[1]/bt[2],bt[2],bt[0]/ (sum(s)/len(s)),k,tm,st,bt[0],bt[1]))
      if all(c=='–' for c in cells): continue
      rows.append([title(k)+(' (Q)' if k in q else '')+f'\n{tm}']+cells); teamrow.append(tm)
  hdr=['Player','Points','Rebounds','Assists','Threes','PRA','Pts+Reb','Pts+Ast','Reb+Ast']
  fig,ax=plt.subplots(figsize=(14,0.55*len(rows)+0.9),dpi=150); ax.axis('off'); fig.patch.set_facecolor('#0f1720')
  t=ax.table(cellText=rows,colLabels=hdr,bbox=[0,0,1,1],cellLoc='center',colWidths=[0.17]+[0.104]*8)
  t.auto_set_font_size(False); t.set_fontsize(9.5)
  for (i,j),c in t.get_celld().items():
    c.set_edgecolor('#2a3644')
    if i==0: c.set_facecolor('#1e6fd9'); c.get_text().set_color('white'); c.get_text().set_weight('bold'); continue
    txt=c.get_text().get_text(); c.set_facecolor('#16202b' if teamrow[i-1]==gm['away'] else '#1b2733'); c.get_text().set_color('#e6edf3')
    if j==0: c.get_text().set_weight('bold')
    elif txt!='–':
      a,b=txt.split('\n')[1].split(' ')[0].split('/')
      if a==b and '(5/5)' in txt: c.set_facecolor('#14532d')
      elif '(5/5)' in txt: c.set_facecolor('#1f3d2b')
      elif '(3/5)' in txt: c.set_facecolor('#4a2f12')
  hh=gm['utc'][11:16]
  ax.set_title(f"{gm['away']} @ {gm['home']}  ·  {hh} UK",color='white',fontsize=15,weight='bold',pad=12,loc='left')
  nt=[]
  for tm in (gm['away'],gm['home']):
    o=notable(tm,out); qq=notable(tm,q)
    s=f"{tm} out: {', '.join(o) or 'none of note'}"+(f" · Q: {', '.join(qq)}" if qq else '')+(' · back-to-back' if tm in prev else '')
    nt.append(s)
  ax.text(0,-0.03,'   |   '.join(nt)+'\nHighest bet365 line hit 80%+ this season · season hits (last 5) · dark green = 100% & 5/5 · amber = only 3/5 recently · (Q) = questionable',color='#9fb0c0',fontsize=8.5,transform=ax.transAxes,va='top')
  f=f"{OUT}/{gm['away']}_at_{gm['home']}.png"; plt.savefig(f,bbox_inches='tight',facecolor=fig.get_facecolor()); plt.close(); files.append((gm,f))
# top 10 safest: one per player, longest sample, line closest to avg (meaningful)
safe.sort(key=lambda z:(-z[0],-z[1],-z[2])); top=[];seen=set()
for rate,n,ratio,k,tm,st,t,h in safe:
  if k in seen or ratio<0.6: continue
  seen.add(k); top.append(f"{title(k)} ({tm}) {SN[st]} {t}+  ({h}/{n}, 5/5)")
  if len(top)==10: break
# risky: highest line per player-stat, rank
best={}
for z in risky:
  key=(z['k'],z['st'])
  if key not in best or z['t']>best[key]['t']: best[key]=z
R=sorted(best.values(),key=lambda z:-(z['l10']/10+z['l5']/10+0.3*z['h']/z['n']+0.15*(z['st'] in('PTS','PRA','PR','PA'))))
cnt={};RR=[]
for z in R:
  if cnt.get(z['k'],0)>=2: continue
  cnt[z['k']]=cnt.get(z['k'],0)+1; RR.append(z)
  if len(RR)==20: break
rows=[]
for z in RR:
  o=notable(z['tm'],out); why=(f"{', '.join(o[:3])} out" if o else '')+(' · back-to-back' if z['tm'] in prev else '')+(' · questionable' if z['k'] in q else '')
  rows.append([title(z['k']),z['g'],f"{SN[z['st']].capitalize() if z['st'] not in('PRA',) else 'PRA'} {z['t']}+",f"{z['h']}/{z['n']}",f"{z['l10']}/10",f"{z['l5']}/5",', '.join(map(str,z['last'])),f"{z['n']/z['h']:.2f} / {10/z['l10']:.2f}",why.strip(' ·')])
hdr=["Player","Game","Line","Season","Last 10","Last 5","Last 5 values","Fair odds\nseason / form","Team context"]
fig,ax=plt.subplots(figsize=(17,0.5*len(rows)+1.2),dpi=150); ax.axis('off'); fig.patch.set_facecolor('#0f1720')
t=ax.table(cellText=rows,colLabels=hdr,bbox=[0,0,1,1],cellLoc='center',colWidths=[.12,.08,.12,.055,.055,.05,.12,.08,.2])
t.auto_set_font_size(False); t.set_fontsize(9.5)
for (i,j),c in t.get_celld().items():
  c.set_edgecolor('#2a3644')
  if i==0: c.set_facecolor('#b45309'); c.get_text().set_color('white'); c.get_text().set_weight('bold'); continue
  c.set_facecolor('#16202b' if i%2 else '#1b2733'); c.get_text().set_color('#e6edf3')
  if j in(0,2): c.get_text().set_weight('bold')
  if j==5 and rows[i-1][5]=='5/5': c.set_facecolor('#14532d')
  if j==8: c.get_text().set_color('#9fb0c0')
ax.set_title("Riskier picks  ·  lines hit 50-79% this season but in strong current form",color='white',fontsize=15,weight='bold',pad=12,loc='left')
ax.text(0,-0.03,"Fair odds: season rate / last-10 rate. Only back these if bet365 pays more than the season figure. Bigger price, bigger miss risk - smaller stakes.",color='#9fb0c0',fontsize=9,transform=ax.transAxes,va='top')
rf=f'{OUT}/Riskier_picks.png'; plt.savefig(rf,bbox_inches='tight',facecolor=fig.get_facecolor()); plt.close()
qn=[title(k) for k in q if inj[k].get('team') in {x['home'] for x in games}|{x['away'] for x in games} and avgmin(k)>=20]
import datetime as _dt
pdfp=f"{OUT}/{_dt.date.fromisoformat(D).strftime('%d %b %Y').lstrip('0')} HitRateHub NBA.pdf"
with PdfPages(pdfp) as pdf:
  fig=plt.figure(figsize=(11.69,8.27)); fig.patch.set_facecolor('#0f1720')
  fig.text(0.06,0.9,f'NBA props - {len(games)} games tonight',color='white',fontsize=24,weight='bold')
  fig.text(0.06,0.85,'  ·  '.join(f"{x['away']} @ {x['home']}" for x in games),color='#9fb0c0',fontsize=10.5)
  fig.text(0.06,0.77,'Top 10 safest',color='#4ade80',fontsize=16,weight='bold')
  for i,l in enumerate(top): fig.text(0.06,0.72-i*0.038,f"{i+1}. {l}",color='#e6edf3',fontsize=12)
  from matplotlib.patches import FancyBboxPatch
  box=FancyBboxPatch((0.06,0.045),0.88,0.245,boxstyle='round,pad=0.005,rounding_size=0.015',transform=fig.transFigure,facecolor='#1e6fd9',edgecolor='none'); fig.patches.append(box)
  fig.text(0.5,0.225,'Want every player, every line, updated daily?',ha='center',va='center',color='white',fontsize=20,weight='bold')
  fig.text(0.5,0.15,'Full hit rates for every player, every night, at',ha='center',va='center',color='#dbeafe',fontsize=15,weight='bold')
  fig.text(0.5,0.085,'hitratehub.co.uk',ha='center',va='center',color='white',fontsize=30,weight='bold')
  import textwrap
  fig.text(0.06,0.335,'\n'.join(textwrap.wrap('Check before betting (questionable): '+', '.join(qn),150)),color='#fbbf24',fontsize=10,va='top',linespacing=1.4)
  pdf.savefig(fig,facecolor=fig.get_facecolor()); plt.close(fig)
  for _,f in files+[(None,rf)]:
    fig=plt.figure(figsize=(11.69,8.27)); fig.patch.set_facecolor('#0f1720')
    ax=fig.add_axes([0.03,0.03,0.94,0.94]); ax.imshow(mpimg.imread(f)); ax.axis('off')
    pdf.savefig(fig,facecolor=fig.get_facecolor()); plt.close(fig)
print('PDF:',pdfp); print('\n'.join(top)); print('---'); print('\n'.join(' | '.join(r[:7]) for r in rows[:8])); print('Q:',qn)
