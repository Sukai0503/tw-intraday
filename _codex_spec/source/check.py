
import json,sys,re
sys.dont_write_bytecode=True
sys.path.insert(0,'/workspace/intraday')
import themes
p='/workspace/intraday-groups-preview/_source/raw/names.json'
d=json.load(open(p)); names=d['names']
for fn in ['/workspace/intraday-groups-preview/_source/raw/tpex_open.json','/workspace/market-signals/tmp/tpex_open.json']:
 b=open(fn,'rb').read().decode('utf8',errors='ignore')
 for m in re.finditer(r'\{[^{}]*\}',b):
  try: r=json.loads(m.group())
  except: continue
  if 'SecuritiesCompanyCode' in r:
   c=r['SecuritiesCompanyCode']; names.setdefault(c,r['CompanyName']); d['market'].setdefault(c,'otc')
for c in ['6690','2314','4979','3081','6451','5347','3711','3231','6669']:
 print(c,names.get(c),d['market'].get(c))
json.dump(d,open(p,'w'),ensure_ascii=False,indent=0)
h=json.load(open('/workspace/intraday/site-data/data.json'))['heat']
formal=set('2345 6414 2451 6285 3227 2474 2603 2618'.split())
ts=set(t for c in formal for t in themes.themes_of(c))
for s in h['stocks']:
 t=h['groups'][s[2]]
 if t in ts and s[0] not in themes.T[t].split(): print('heat extra',s[0],s[1],t)
