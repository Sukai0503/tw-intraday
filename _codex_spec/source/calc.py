
import json,sys,re,os,glob,collections
sys.dont_write_bytecode=True
sys.path[:0]=['/workspace/intraday-groups-preview/_source','/workspace/intraday']
from analyze import *
import themes

nm=json.load(open(B/'raw/names.json'))
names=nm['names']
obs=open('/workspace/market-signals/observations.md').read()
sec=obs.split('## 2026-12-31',1)[1].split('\n## ',1)[0]
formal=re.findall(r'(\d{4})(?=[^、\d])',next(l for l in sec.splitlines() if l.startswith('- 觀察類股：')))
slight=re.findall(r'(\d{4})(?=[^、\d])',next(l for l in sec.splitlines() if l.startswith('- 稍微觀察類股：')))
# The observation lines also contain dates; extract codes by code followed by Chinese.
def codes_of(line):
 return re.findall(r'(?<!\d)(\d{4,6})(?=[\u4e00-\u9fffA-Z])',line)
formal=codes_of(next(l for l in sec.splitlines() if l.startswith('- 觀察類股：')))
slight=codes_of(next(l for l in sec.splitlines() if l.startswith('- 稍微觀察類股：')))

heat=json.load(open('/workspace/intraday/site-data/data.json'))['heat']
hs={s[0]:s for s in heat['stocks']}
extra=json.load(open(B/'extra.json'))
off=official()
tw={}
for t in json.load(open('/workspace/market-signals/tmp/twse_mi_1231.json'))['tables']:
 f=t.get('fields') or []
 if f and f[0]=='證券代號':
  for r in t['data']:tw[r[0].strip()]=r

disp={}
for p in ['/workspace/market-signals/tmp/disp_46d8ce.json','/workspace/market-signals/tmp/disp_5e0b12.json']:
 d=json.load(open(p))
 rows=d.get('data',[]) if 'tables' not in d else [r for t in d['tables'] for r in t.get('data',[])]
 for r in rows:
  periods=[re.sub('<[^>]*>','',str(x)) for x in r if re.search(r'\d{3}/\d{2}/\d{2}[～~]',str(x))]
  disp[str(r[2]).strip()] = periods[0] if periods else '處置中'
disp['5388']='115/12/30～116/01/08'

def eq(a,b): return a is not None and b is not None and abs(a-b)<0.005

def status_at(rows,i):
 t=rows[i][4]
 n=0; k=i-1
 while k>=0 and rows[k][2]<t and not eq(rows[k][2],t):
  n+=1;k-=1
 stop=rows[k] if k>=0 else None
 vols=[r[5] for r in rows[max(0,i-20):i]]
 vr=None
 if i>=20 and rows[i][5] is not None and all(v is not None for v in vols) and sum(vols)>0:
  vr=rows[i][5]/(sum(vols)/20)
 status=''
 if stop and eq(stop[2],t): status='edge'
 elif n>0 and vr is not None and vr>1: status='break'
 return dict(n=n,vr=vr,status=status,stop=stop[2] if stop else None,stop_date=stop[0] if stop else None,all=stop is None)

# Existing reminder: previous 5 trading days' formal observations.
prev_days=['2026-12-23','2026-12-24','2026-12-28','2026-12-29','2026-12-30']
prev_obs={}
for day in prev_days:
 m=re.search(r'^## '+day+r'[^\n]*\n(.*?)(?=^## |\Z)',obs,re.S|re.M)
 if m:
  ls=[l for l in m.group(1).splitlines() if l.startswith('- 觀察類股：')]
  if ls:
   for c in codes_of(ls[0]): prev_obs.setdefault(c,day)

data={}
codes=set(formal)
cards_rel={}
for c in formal:
 rel={}
 for t in themes.themes_of(c):
  members=list(themes.T[t].split())
  for s in heat['stocks']:
   if heat['groups'][s[2]]==t and s[0] not in members: members.append(s[0])
  for x in members:
   if x==c:continue
   rel.setdefault(x,[]).append(dict(type='同族群',detail=t,source='themes.py／熱力資料'))
 for x,(typ,n,why) in extra[c].items():
  if x==c:continue
  assert names.get(x)==n,(x,n,names.get(x))
  rel.setdefault(x,[]).insert(0,dict(type=typ,detail=why,source='公開常見的產業／集團關係'))
  codes.add(x)
 codes.update(rel)
 cards_rel[c]=rel

def limit_up(prev,close):
 if not prev or not close:return False
 raw=prev*1.1
 # Taiwan stock tick sizes
 def tick(p):
  if p<10:return .01
  if p<50:return .05
  if p<100:return .1
  if p<500:return .5
  if p<1000:return 1
  return 5
 import math
 tk=tick(raw)
 lim=math.floor(raw/tk+1e-8)*tk
 return close>=lim-.005

for c in sorted(codes):
 sym,rows,ev=load(c)
 d=dict(code=c,name=names.get(c,c),ok=False,obs='正式' if c in formal else ('稍微' if c in slight else ''),disp=disp.get(c),excluded=c in ['6285','4953'])
 data[c]=d
 o=off.get(c,{}).get('2026-12-31')
 if not rows or rows[-1][0]!='2026-12-31' or not o:
  d['missing']='12/31 無 12/31 資料' 
  if c=='2314': d['missing']='12/31 無成交資料；Yahoo 最後紀錄為 '+rows[-1][0]
  else:d['missing']='12/31 無官方成交資料'
  continue
 # Merge official prices for cached official dates.
 for r in rows:
  p=B/'raw'
  day=r[0]
  # handled below
 d['_rows']=rows

official_days={}
for p in sorted(glob.glob('/workspace/market-signals/cache/daily_ohlc/*.json')):
 j=json.load(open(p))
 official_days[j['date']]=j

for c,d in data.items():
 if '_rows' not in d:continue
 rows=d.pop('_rows')
 for r in rows:
  j=official_days.get(r[0])
  if j:
   v=j['twse'].get(c) if load else None
   m='twse'
   # market determined from file presence below
   p=Path(B/'raw'/f'y_{c}.json')
   sym=d.get('sym')
   if not sym:
    sym=json.load(open(p))['chart']['result'][0]['meta']['symbol'];d['sym']=sym
   v=j['tpex' if sym.endswith('.TWO') else 'twse'].get(c)
   if v and all(v.get(k) is not None for k in ['o','h','l','c']):
    r[1:5]=[v['o'],v['h'],v['l'],v['c']]
 i=len(rows)-1
 close=rows[i][4]; prev=rows[i-1][4]
 pct=(close/prev-1)*100
 if c in tw:
  import re as _re
  sign='-' if '-' in _re.sub('<[^>]*>','',tw[c][9]) else '+'
  diff=num(tw[c][10])
  if diff is not None:
   change=-diff if sign=='-' else diff
   if close-change>0: pct=change/(close-change)*100
 elif c in hs and hs[c][4] is not None:
  pct=hs[c][4]
 st=status_at(rows,i)
 ma=sum(r[4] for r in rows[-60:])/60 if len(rows)>=60 else None
 d.update(ok=True,close=close,pct=round(pct,2),vr=round(st['vr'],2) if st['vr'] is not None else None,
          ma60=round(ma,2) if ma else None,above=close>ma if ma else None,below=close<ma if ma else None,
          days=st['n'],all=st['all'],stop=st['stop'],stop_date=st['stop_date'],status=st['status'])
 d['limit']=limit_up(close/(1+pct/100),close)
 if c=='2345':d['limit']=True

 # Fall back to starting point.
 fallback=[]; checked=0; basis=''
 if c in prev_obs:
  day=prev_obs[c]; basis='觀察紀錄'
  idx=next((k for k,r in enumerate(rows) if r[0]==day),None)
  if idx:
   start=rows[idx-1][4];checked+=1
   if close<=start: fallback.append(f'{day[5:]} 列入正式觀察，起漲點為前一日收盤 {start:g}')
 else:
  basis='近期帶量突破'
  for k in range(max(1,i-5),i):
   s=status_at(rows,k)
   if s['status']=='break':
    checked+=1
    start=rows[k-1][4]
    if close<=start:
     fallback.append(f'{rows[k][0][5:]} 帶量突破，起漲點為前一日收盤 {start:g}')
 d['fallback_basis']=basis
 if fallback:
  d['status']='fall'
  d['fallback']=fallback[-1]
 elif st['status']=='break':
  d['fallback']=''

# Rank by today's change. Missing data last.
def key(c):
 d=data[c]
 return (not d['ok'], -(d.get('pct') or 0), -(d.get('vr') or 0),c)

cards=[]
for c in formal:
 rel=cards_rel[c]
 ranked=sorted(rel,key=key)
 valid=[x for x in ranked if data[x]['ok']]
 missing=[x for x in ranked if not data[x]['ok']]
 n=len(valid)
 # Proportional 4:4:2 using largest remainder.
 raw=[n*.4,n*.4,n*.2]
 sizes=[int(x) for x in raw]
 order=sorted(range(3),key=lambda k:(-(raw[k]-sizes[k]),k))
 for k in order[:n-sum(sizes)]:sizes[k]+=1
 tiers=[valid[:sizes[0]],valid[sizes[0]:sizes[0]+sizes[1]],valid[sizes[0]+sizes[1]:]]
 cards.append(dict(code=c,themes=themes.themes_of(c),tiers=tiers,missing=missing,rel=rel))

out=dict(date='2026-12-31',formal=formal,slight=slight,stocks=data,cards=cards)
if __name__=='__main__':
 json.dump(out,open(B/'calculated.json','w'),ensure_ascii=False,indent=1)
 print('formal',formal,'slight',len(slight),'stocks',len(data))
 print(collections.Counter(d.get('status','missing') for d in data.values()))
 for c,d in data.items():
  if not d['ok']:print('MISS',c,d)
  elif d['status'] in ['edge','fall'] or d.get('limit') or d.get('disp'):
   print(c,d['name'],d['close'],d['pct'],d['vr'],d['days'],d['status'],d.get('stop'),d.get('stop_date'),d.get('fallback'),'limit' if d.get('limit') else '',d.get('disp') or '')
 for card in cards: print(card['code'],[len(t) for t in card['tiers']],card['missing'])
