
import json,glob,datetime as dt,os,collections
from pathlib import Path
B=Path('/workspace/intraday-groups-preview/_source')
tz=dt.timezone(dt.timedelta(hours=8))
def load(c):
 p=B/'raw'/f'y_{c}.json'
 j=json.load(open(p))['chart']['result'][0]
 q=j['indicators']['quote'][0]
 rows=[]
 for i,t in enumerate(j['timestamp']):
  day=dt.datetime.fromtimestamp(t,tz).strftime('%Y-%m-%d')
  vals=[q[k][i] for k in ['open','high','low','close','volume']]
  if day>'2026-12-31': continue
  if any(v is None for v in vals[:4]): continue
  rows.append([day]+[round(float(v),2) for v in vals[:4]]+[vals[4]])
 return j['meta']['symbol'],rows,j.get('events',{})

def official():
 out={}
 for day in ['2026-12-30','2026-12-31']:
  d=json.load(open(f'/workspace/market-signals/cache/daily_ohlc/{day}.json'))
  for m in ['twse','tpex']:
   for c,v in d[m].items():
    if v.get('c') is not None: out.setdefault(c,{})[day]=v
 return out

def num(s):
 try:return float(str(s).replace(',','').strip())
 except:return None

if __name__=='__main__':
 off=official()
 tw={}
 for t in json.load(open('/workspace/market-signals/tmp/twse_mi_1231.json'))['tables']:
  f=t.get('fields') or []
  if f and f[0]=='證券代號':
   for r in t['data']:tw[r[0].strip()]=r
 pat=json.load(open('/workspace/market-signals/tmp/pattern_1231.json'))
 last=collections.Counter(); counts=[]
 for p in sorted(B.glob('raw/y_*.json')):
  c=p.stem[2:]
  sym,rows,ev=load(c)
  last[rows[-1][0] if rows else None]+=1
  counts.append(len(rows))
  if not rows: print('empty',c);continue
  o=off.get(c,{}).get('2026-12-31')
  if not o: print('no official',c,sym,rows[-1]);continue
  if rows[-1][0]!='2026-12-31' or abs(rows[-1][4]-o['c'])>.011 or abs(rows[-1][2]-o['h'])>.011:
   print('mismatch',c,sym,rows[-1],o)
  if c in tw:
   v=num(tw[c][2])
   if v and rows[-1][5] is not None and abs(rows[-1][5]/v-1)>.03:
    print('volume',c,rows[-1][5],v,round(rows[-1][5]/v,3))
  elif c not in tw:
   pass
 print('last',last,'counts',min(counts),max(counts))
 for c in ['2345','6414','2451','2603','2474','3227','2314']:
  if (B/'raw'/f'y_{c}.json').exists():
   sym,rows,ev=load(c)
   print(c,sym,rows[0],rows[-3:], 'events',str(ev)[:300])
   if c in pat:print('official hist',pat[c]['rows'][-3:])
