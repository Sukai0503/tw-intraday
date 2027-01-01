import json,sys,shutil,os,html,collections
from pathlib import Path
sys.dont_write_bytecode=True
B=Path('/workspace/intraday-groups-preview/_source')
O=B.parent
S=Path('/workspace/intraday/site')
D=json.load(open(B/'calculated.json'))
stocks=D['stocks']
e=lambda x:html.escape(str(x),quote=True)
tiers=['第一組','第二組','第三組']
status={'break':'帶量突破','edge':'來到區間上緣','fall':'跌回起漲點'}

def pct(d):
 if not d['ok']:return '<span class="missing">資料缺</span>'
 p=d['pct'];cl='r' if p>0 else 'g' if p<0 else 'mut'
 return '<span class="%s pct">%+.2f%%</span>'%(cl,p)
def tags(d,include_obs=False):
 out=[]
 if include_obs and d['obs']:
  out.append('<span class="tag observed">'+('正式觀察' if d['obs']=='正式' else '稍微觀察')+'</span>')
 if d.get('limit'):out.append('<span class="tag limit">已漲停</span>')
 if d.get('disp'):out.append('<span class="tag warn" title="'+e(d['disp'])+'">處置中・滾水區提醒</span>')
 if d.get('excluded'):out.append('<span class="tag excluded">不列入下單計畫</span>')
 return ''.join(out)
def days_text(d):
 n=d['days']
 if d.get('all'):return '超過近 %d 日高'%n
 if n==0:return '未超過前日高'
 return '超過近 %d 日高'%n
def ma_text(d):
 return '季線 資料缺' if d['ma60'] is None else ('季線上' if d['above'] else '季線下' if d['below'] else '等於季線')

def chip(card,c):
 d=stocks[c];rel=card['rel'][c]
 types=list(dict.fromkeys(r['type'] for r in rel))
 rt=''.join('<span class="rel rel-%s">%s</span>'%({'同族群':'theme','上下游':'chain','同集團':'group'}[t],t) for t in types)
 cls='chip'+(' obs' if d['obs'] else '')
 start='<button type="button" class="%s" data-card="%s" data-code="%s"><span class="top"><b>%s</b><span class="code">%s</span></span>'%(cls,card['code'],c,e(d['name']),c)
 if not d['ok']:
  return start+'<span class="bottom">'+rt+'</span><span class="missing">資料缺</span></button>'
 vr='%.2f×'%d['vr'] if d['vr'] is not None else '資料缺'
 st='<span class="status %s">%s</span>'%(d['status'],status[d['status']]) if d['status'] else ''
 tg=tags(d,True)
 return start+'<span class="metrics">'+pct(d)+'<span class="vol">量 '+vr+'</span></span><span class="bottom">'+rt+st+'</span><span class="extra"><span>'+ma_text(d)+'</span><span>'+days_text(d)+'</span></span>'+('<span class="tags">'+tg+'</span>' if tg else '')+'</button>'

cards=[]
for i,card in enumerate(D['cards']):
 c=card['code'];d=stocks[c]
 counts=[sum(stocks[x].get('status')=='break' for x in t) for t in card['tiers']]
 obs=sum(bool(stocks[x]['obs']) for t in card['tiers']+[card['missing']] for x in t)
 total=sum(map(len,card['tiers']))+len(card['missing'])
 body=[]
 for j,t in enumerate(card['tiers']):
  cnt=collections.Counter(stocks[x]['status'] for x in t)
  sums=['<span class="sum %s">%s %d</span>'%(k,status[k],cnt[k]) for k in ['break','edge','fall'] if cnt[k]]
  if not sums:sums=['<span class="sum none">無上述狀態</span>']
  body.append('<section class="tier"><div class="tierhead"><h3>'+tiers[j]+'<small>%d 檔</small></h3><div class="sums">'%len(t)+''.join(sums)+'</div></div><div class="chips">'+''.join(chip(card,x) for x in t)+'</div></section>')
 if card['missing']:
  body.append('<section class="tier"><div class="tierhead"><h3>資料缺<small>未列入分組</small></h3></div><div class="chips">'+''.join(chip(card,x) for x in card['missing'])+'</div></section>')
 main='資料缺'
 if d['ok']:
  vr='%.2f×'%d['vr'] if d['vr'] is not None else '資料缺'
  main='收 %g　量 %s　%s　%s'%(d['close'],vr,ma_text(d),days_text(d))
  if d['status']:main+=' <span class="status %s">%s</span>'%(d['status'],status[d['status']])
 cs=' ／ '.join(map(str,counts))
 cards.append('<details class="stock" id="s'+c+'"'+(' open' if i==0 else '')+'><summary><span class="summarymain"><span class="titleline"><span class="code">'+c+'</span><b>'+e(d['name'])+'</b><span class="tags">'+tags(d)+'</span></span><span class="meta">'+e('、'.join(card['themes']))+' · 相關 %d 檔 · 同日觀察 %d 檔</span><span class="meta mobile-summary">各組帶量突破：'%(total,obs)+cs+'</span></span><span class="summaryright">'+pct(d)+'<span class="desktop-summary">各組帶量突破 '+cs+'</span></span><span class="chev" aria-hidden="true"></span></summary><div class="content"><div class="maininfo">'+main+'</div><div class="tiers">'+''.join(body)+'</div></div></details>')

extra=json.load(open(B/'extra.json'))
relrows=[]
for c,ex in extra.items():
 for x,(typ,n,why) in ex.items():
  relrows.append('<tr><td>%s</td><td>%s %s</td><td>%s</td><td>%s</td></tr>'%(e(stocks[c]['name']),x,e(n),typ,e(why)))

(B/'parts.json').write_text(json.dumps({'cards':''.join(cards),'relrows':''.join(relrows)},ensure_ascii=False))
template=(B/'template.html').read_text()
page=template.replace('<!--CARDS-->',''.join(cards)).replace('<!--RELROWS-->',''.join(relrows)).replace('/*DATA*/',json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
(O/'groups').mkdir(parents=True,exist_ok=True)
(O/'groups/index.html').write_text(page)

def copy(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if not dst.exists():shutil.copy2(src,dst)

for p in S.iterdir():
 if p.is_file() and not p.name.startswith('.'):copy(p,O/p.name)
for folder in ['hist','vendor']:
 if not (O/folder).exists():shutil.copytree(S/folder,O/folder)
for p in Path('/workspace/intraday/site-data').iterdir():
 if p.is_file():copy(p,O/p.name)
copy(S/'signals/index.html',O/'signals/index.html')
copy(S/'signals/data.json',O/'signals/data.json')
copy(S/'lr/index.html',O/'lr/index.html')

for rel,href,prefix in [('index.html','groups/',''),('signals/index.html','../groups/','../'),('lr/index.html','../groups/','../')]:
 dst=O/rel;s=dst.read_text()
 link='<a href="%s">相關個股</a>'%href
 if link not in s:
  anchor='<a href="%s#asset"'%prefix if prefix else '<a id="nv-asset"'
  if anchor not in s:
   print('anchor missing',rel);continue
  s=s.replace(anchor,link+anchor,1)
  navcss='<style id="groups-preview-nav">.nav{display:grid!important;grid-template-columns:repeat(8,minmax(0,1fr))!important;gap:5px!important}.nav a{text-align:center;min-width:0;white-space:nowrap}@media(max-width:699px){.nav{grid-template-columns:repeat(4,minmax(0,1fr))!important}.nav a{font-size:12px!important;padding:6px 1px!important}}</style>'
  s=s.replace('</head>',navcss+'</head>',1)
  dst.write_text(s)
 print('linked',rel)
print('built',O/'groups/index.html')
