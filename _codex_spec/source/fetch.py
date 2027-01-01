
import json,sys,os,subprocess,datetime as dt,concurrent.futures,time
sys.dont_write_bytecode=True
sys.path[:0]=['/workspace/intraday','/workspace/intraday-groups-preview/_source']
import themes
import relations
from pathlib import Path
B=Path('/workspace/intraday-groups-preview/_source')

# Remove less certain or overly broad additional links.
for c in ['2353','6690','6811','4979','3081']:
 relations.EXTRA['2345'].pop(c,None)
relations.EXTRA['6414'].pop('2354',None)
relations.EXTRA['2474'].clear()

if __name__=='__main__':
 d=json.load(open(B/'raw/names.json'))
 d['names']['2314']='台揚'
 d['market'].setdefault('2314','tse')
 json.dump(d,open(B/'raw/names.json','w'),ensure_ascii=False)
 json.dump(relations.EXTRA,open(B/'extra.json','w'),ensure_ascii=False,indent=1)
 codes=set(relations.EXTRA)
 for c,ex in relations.EXTRA.items():
  codes.update(ex)
  for t in themes.themes_of(c): codes.update(themes.T[t].split())
 tz=dt.timezone(dt.timedelta(hours=8))
 p1=int(dt.datetime(2025,12,31,tzinfo=tz).timestamp())
 p2=int(dt.datetime(2027,1,1,tzinfo=tz).timestamp())
 def fetch(c):
  out=B/'raw'/f'y_{c}.json'
  if out.exists() and out.stat().st_size>100: return c,'cached'
  suffixes=['.TW','.TWO'] if d['market'].get(c)!='otc' else ['.TWO','.TW']
  for suf in suffixes:
   for host in ['query1.finance.yahoo.com','query2.finance.yahoo.com']:
    u=f'https://{host}/v8/finance/chart/{c}{suf}?period1={p1}&period2={p2}&interval=1d&events=div%2Csplits'
    p=subprocess.run(['curl','-s','-m','20','-A','Mozilla/5.0',u],capture_output=True)
    try:
     j=json.loads(p.stdout)
     if j['chart']['result'][0].get('timestamp'):
      out.write_bytes(p.stdout); return c,'ok'
     break
    except Exception: pass
  return c,'fail'
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
  res=list(ex.map(fetch,sorted(codes)))
 print('total',len(res),'failed',[c for c,s in res if s=='fail'])
